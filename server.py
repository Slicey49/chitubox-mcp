"""Independent local STL preparation for CHITUBOX."""
import os
from pathlib import Path
import subprocess
# Load native modules before the stdio reader starts on Windows.
import numpy as np
import manifold3d as md
import trimesh
from mcp.server.fastmcp import FastMCP

from resin_slice import Profile, Motion, engines, slice_file

app = FastMCP("chitubox")


def executable():
    return Path(os.getenv("CHITUBOX_EXE", r"C:\Program Files\CHITUBOX\CHITUBOX.exe"))


def stl(path):
    p = Path(path).expanduser().resolve()
    if p.suffix.lower() != ".stl" or not p.is_file() or p.stat().st_size > 250_000_000:
        raise ValueError("Expected a local STL up to 250 MB")
    return p


@app.tool()
def status() -> dict:
    """Check slicer installation and describe the integration limits."""
    return dict(executable=str(executable()), installed=executable().is_file(),
                supports="STL geometry only", slicing=bool(engines()["prusa"]), engines=engines(), printer_control=False)


@app.tool()
def open_stl(path: str) -> dict:
    """Ask CHITUBOX to open a local STL. This does not confirm import or print."""
    p = stl(path)
    exe = executable().resolve(strict=True)
    proc = subprocess.Popen([str(exe), str(p)], cwd=exe.parent,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    return dict(requested=str(p), pid=proc.pid)


def load(path):
    return trimesh.load_mesh(stl(path), file_type="stl", process=True)


def report(m):
    return dict(size_mm=m.extents.round(3).tolist(), triangles=len(m.faces),
                closed=bool(m.is_watertight), consistent=bool(m.is_winding_consistent),
                volume_ml=round(float(m.volume)/1000, 3) if m.is_volume else None)


@app.tool()
def inspect_stl(path: str) -> dict:
    """Check dimensions in mm, closed edges, winding and geometric volume."""
    return report(load(path))


@app.tool()
def prepare_resin(path: str, tilt_x: float = -18, tilt_y: float = 8,
                  yaw: float = 0, spacing_mm: float = 3.5, tip_mm: float = 0.45,
                  lift_mm: float = 6, build_mm: list[float] | None = None,
                  plate_only: bool = True, launch: bool = False) -> dict:
    """Rotate a closed STL in degrees (X,Y,Z), lift, add breakaway supports and raft.
    tip_mm is diameter. Optional build_mm is XYZ in mm. Writes a new sibling STL.
    Experimental. Inspect islands, contacts, clearances and suction before slicing.
    """
    from uuid import uuid4

    if not (2 <= spacing_mm <= 10 and .25 <= tip_mm <= 1 and 4 <= lift_mm <= 20
            and np.isfinite([tilt_x, tilt_y, yaw]).all()):
        raise ValueError("Check angles, spacing 2–10, diameter 0.25–1 and lift 4–20 mm")
    m = load(path)
    if not m.is_volume:
        raise ValueError("Repair STL first: expected a closed, consistently wound solid")
    m.apply_translation(-m.bounds.mean(axis=0))
    m.apply_transform(trimesh.transformations.euler_matrix(*np.radians([tilt_x, tilt_y, yaw])))
    m.apply_translation([0, 0, lift_mm-m.bounds[0, 2]])
    if max(m.extents) > 400:
        raise ValueError("Check scale: maximum 400 mm per axis")
    M = md.Manifold
    body = M(md.Mesh64(m.vertices.copy(), m.faces.astype('uint64')))
    if body.is_empty():
        raise ValueError(str(body.status()))
    # Seed local minima first, then sample downward faces by projected grid.
    v = m.vertices
    z = v[:, 2]
    low = np.full(len(v), np.inf)
    a, b = m.edges.T
    np.minimum.at(low, a, z[b])
    seeds = v[z <= low]
    points = []
    skipped = 0

    def add(p, gap):
        nonlocal skipped
        if any(np.linalg.norm(p-q) < gap for q, _ in points):
            return
        x, y, top = p
        hits = body.ray_cast((x, y, top-.015), (x, y, 0))
        bottom = hits[0].position[2] if hits else 0
        if (plate_only and hits) or top-bottom < 3.4:
            skipped += 1
            return
        # Reject columns grazing another wall.
        for dx, dy in ((.8, 0), (-.8, 0), (0, .8), (0, -.8)):
            if body.ray_cast((x+dx, y+dy, top-1.45), (x+dx, y+dy, bottom+1.45)):
                skipped += 1
                return
        points.append((p, bottom))
        if len(points) > 1500:
            raise ValueError("Too many supports. Increase spacing or split the part")

    for p in seeds[seeds[:, 2].argsort()]:
        add(p, 1.4)
    for x in np.arange(*m.bounds[:, 0], spacing_mm*.55):
        for y in np.arange(*m.bounds[:, 1], spacing_mm*.55):
            for hit in body.ray_cast((x, y, 0), (x, y, m.bounds[1, 2]+1)):
                if hit.normal[2] < -.66:
                    add(np.array(hit.position), spacing_mm)
    feet = [p[:2] for p, h in points if not h]
    if not feet:
        raise ValueError("No accessible base contacts")
    raft = md.CrossSection.hull_points([p+[x,y] for p in feet
                                        for x in (-2.4,2.4) for y in (-2.4,2.4)]).extrude(.8)
    parts = [raft]

    def rod(a, b, r, end=None):
        axis = np.subtract(b, a)
        mat = trimesh.geometry.align_vectors([0,0,1], axis/np.linalg.norm(axis))
        mat[:3, 3] = a
        parts.append(M.cylinder(float(np.linalg.norm(axis)), r, end or r, 16).transform(mat[:3]))

    for (x,y,t), h in points:
        r = .72 if h == 0 else .56
        rod([x,y,h-.2 if h else .35], [x,y,h+1.4], tip_mm/2 if h else 1.55, r)
        rod([x,y,h+1.4], [x,y,t-1.4], r)
        rod([x,y,t-1.4], [x,y,t+.2], r, tip_mm*.44)
    # Brace neighboring towers with diagonals clear of the part.
    braces = 0
    xy = np.array([p[:2] for p,h in points])
    distances = np.sum((xy[:,None]-xy[None,:])**2,axis=2)
    pairs = {tuple(sorted((i,int(j)))) for i,row in enumerate(distances)
             for j in np.argsort(row)[1:3] if row[j] <= 64}
    for i,j in sorted(pairs):
        p,h = points[i]
        q,g = points[j]
        d = np.linalg.norm(xy[i]-xy[j])
        if d < 2 or min(p[2],q[2])-max(h,g) < 22:
            continue
        for level in np.arange(max(h,g)+3+(i*17+j*31)%23*.081, min(p[2],q[2])-d-4, 17):
            start, end = np.r_[xy[i],level], np.r_[xy[j],level+d]
            if not any(body.ray_cast(start+off, end+off) for off in
                       ([0,0,0],[0,0,.65],[0,0,-.65],[.5,0,0],[-.5,0,0])):
                rod(start,end,.36)
                braces += 1
    union = M.batch_boolean([body,*parts], md.OpType.Add)
    raw = union.to_mesh()
    out = trimesh.Trimesh(raw.vert_properties[:,:3], raw.tri_verts, process=False)
    if build_mm is not None and (len(build_mm)!=3 or not np.all(out.extents <= build_mm)):
        raise ValueError(f"Outside build volume: {out.extents} mm")
    data = out.export(file_type="stl")
    import io
    check = trimesh.load_mesh(io.BytesIO(data), file_type="stl")
    if not check.is_volume or len(union.decompose()) != 1:
        raise ValueError("Output failed mesh checks. Change angles or spacing")
    src = stl(path)
    dest = src.with_name(f"{src.stem}_supported_{uuid4().hex[:8]}.stl")
    with dest.open("xb") as f:
        f.write(data)
    result = dict(path=str(dest), contacts=len(points), braces=braces, skipped=skipped,
                  output=report(check), build_checked=build_mm is not None,
                  warning="Review unsupported islands, internal contacts, drainage and printer profile.")
    if launch:
        try:
            result["launch"] = open_stl(str(dest))
        except OSError as exc:
            result["launch_error"] = str(exc)
    return result


@app.tool()
def slice_resin(path: str, profile: Profile, ctb: Motion | None = None) -> dict:
    """Slice one prepared STL using an explicit landscape printer/resin profile.
    Omit ctb for SL1. Provide ctb motion and version for CTB. Do not guess settings.
    No extra supports, automatic printing or uploads. Speeds are mm/min.
    """
    src = stl(path)
    return slice_file(src, load(src), profile, ctb)


if __name__ == "__main__":
    app.run(transport="stdio")
