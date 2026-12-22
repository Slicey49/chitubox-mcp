"""Local SLA pipeline. No printer connection, raw CLI inputs or postprocessing scripts."""
import manifold3d as md
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
from typing import Literal
import uuid
import zipfile

from pydantic import BaseModel, ConfigDict, Field


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    width_mm: float = Field(gt=0, le=1000)
    depth_mm: float = Field(gt=0, le=1000)
    height_mm: float = Field(gt=0, le=1000)
    pixels_x: int = Field(ge=64, le=32768)
    pixels_y: int = Field(ge=64, le=32768)
    mirror_x: bool
    mirror_y: bool
    layer_mm: float = Field(ge=.01, le=.3)
    exposure_s: float = Field(gt=0, le=120)
    bottom_exposure_s: float = Field(gt=0, le=300)


class Motion(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    version: Literal[3, 4]
    bottom_layers: int = Field(ge=1, le=255)
    lift_mm: float = Field(gt=0, le=100)
    bottom_lift_mm: float = Field(gt=0, le=100)
    lift_mm_min: float = Field(gt=0, le=3000)
    bottom_lift_mm_min: float = Field(gt=0, le=3000)
    retract_mm_min: float = Field(gt=0, le=3000)


def engines():
    root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "chitubox-mcp" / "tools"
    def locate(key, folder, name):
        path = Path(os.getenv(key) or root / folder / name)
        return str(path) if path.is_absolute() and path.is_file() else None
    return dict(prusa=locate("PRUSASLICER_EXE", "prusa", "prusa-slicer-console.exe"),
                uv=locate("UVTOOLS_EXE", "uv", "UVtoolsCmd.exe"))


def run(folder, *args):
    proc = subprocess.run(args, cwd=folder, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="replace", timeout=900)
    if proc.returncode:
        raise RuntimeError(f"{Path(args[0]).name} failed: {proc.stdout[-900:]}")
    return proc.stdout


def raster(folder, exe, p):
    w, d = p.width_mm, p.depth_mm
    settings = dict(printer_technology="SLA", bed_shape=f"0x0,{w}x0,{w}x{d},0x{d}",
                    display_width=w, display_height=d, max_print_height=p.height_mm,
                    display_pixels_x=p.pixels_x, display_pixels_y=p.pixels_y,
                    display_orientation="landscape", display_mirror_x=int(p.mirror_x),
                    display_mirror_y=int(p.mirror_y), layer_height=p.layer_mm,
                    initial_layer_height=p.layer_mm, exposure_time=p.exposure_s,
                    initial_exposure_time=p.bottom_exposure_s, supports_enable=0,
                    pad_enable=0, hollowing_enable=0)
    (folder/"job.ini").write_text("".join(f"{k} = {v}\n" for k,v in settings.items()),
                                  encoding="ascii")
    run(folder, exe, "--datadir", str(folder/"data"), "--load", "job.ini",
        "--export-sla", "--center", f"{w/2},{d/2}", "--output", "job.sl1", "part.stl")
    with zipfile.ZipFile(folder/"job.sl1") as z:
        cfg = dict(row.split(" = ", 1) for row in z.read("config.ini").decode().splitlines()
                   if " = " in row)
        layers = [f for f in z.namelist() if f.endswith(".png") and "/" not in f]
        if not layers or len(layers) != int(cfg["numFast"])+int(cfg["numSlow"]) or z.testzip():
            raise ValueError("Invalid layer archive")
        for f in layers:
            with z.open(f) as stream:
                if struct.unpack(">II", stream.read(24)[16:24]) != (p.pixels_x,p.pixels_y):
                    raise ValueError("Unexpected raster dimensions")
        for key,val in (("expTime",p.exposure_s), ("expTimeFirst",p.bottom_exposure_s),
                        ("layerHeight",p.layer_mm)):
            if not math.isclose(float(cfg[key]), val, abs_tol=.00001):
                raise ValueError(f"Profile value changed: {key}")
        return len(layers), int(cfg["numFade"])


def convert(folder, exe, p, motion, count):
    if motion.bottom_layers >= count:
        raise ValueError("Bottom layers must be fewer than total layers")
    run(folder, exe, "convert", "job.sl1", "Chitubox", "job.ctb", "-v", str(motion.version))
    props = dict(BottomLayerCount=motion.bottom_layers, LiftHeight=motion.lift_mm,
                 BottomLiftHeight=motion.bottom_lift_mm, LiftSpeed=motion.lift_mm_min,
                 BottomLiftSpeed=motion.bottom_lift_mm_min, RetractSpeed=motion.retract_mm_min)
    run(folder, exe, "set-properties", "job.ctb", *(f"{k}={v}" for k,v in props.items()))
    lines = run(folder, exe, "print-properties", "job.ctb").splitlines()
    actual = dict(line.split(": ",1) for line in lines if ": " in line)
    props.update(Version=motion.version, ResolutionX=p.pixels_x, ResolutionY=p.pixels_y,
                 LayerCount=count, LayerHeight=p.layer_mm, ExposureTime=p.exposure_s,
                 BottomExposureTime=p.bottom_exposure_s)
    for k,v in props.items():
        if not math.isclose(float(actual.get(k,"nan").replace(",",".")), v, abs_tol=.0001):
            raise ValueError(f"CTB verification failed: {k}")
    return props


def slice_file(src, mesh, p, motion):
    tools = engines()
    if not tools["prusa"] or (motion and not tools["uv"]):
        raise RuntimeError("Install the engines using install.ps1 -WithSlicing")
    if not mesh.is_volume or len(md.Manifold(md.Mesh64(mesh.vertices.copy(), mesh.faces.astype('uint64'))).decompose()) != 1:
        raise ValueError("Supply one closed, connected mesh with supports already attached")
    if any(size > limit for size, limit in zip(mesh.extents,(p.width_mm,p.depth_mm,p.height_mm))):
        raise ValueError("Part exceeds build volume. Rotate or resize before slicing")
    if p.pixels_x*p.pixels_y > 160_000_000 or mesh.extents[2]/p.layer_mm > 20000:
        raise ValueError("Job exceeds resolution or layer limit")
    with tempfile.TemporaryDirectory(prefix="chitubox_") as tmp:
        folder = Path(tmp)
        mesh.apply_translation([0,0,-mesh.bounds[0,2]])
        mesh.export(folder/"part.stl")
        count, fade = raster(folder, tools["prusa"], p)
        if abs(count*p.layer_mm - mesh.extents[2]) > p.layer_mm*1.1:
            raise ValueError("Unexpected sliced height")
        checks = convert(folder, tools["uv"], p, motion, count) if motion else {}
        suffix = ".ctb" if motion else ".sl1"
        dest = src.with_name(f"{src.stem}_{uuid.uuid4().hex[:8]}{suffix}")
        with (folder/("job"+suffix)).open("rb") as source, dest.open("xb") as target:
            shutil.copyfileobj(source, target)
    return dict(path=str(dest), layers=count, layer_mm=p.layer_mm, ctb_verified=checks,
                sl1_fade_layers=None if motion else fade,
                warning="Check printer compatibility, mirror, motion, exposure and islands before printing.")
