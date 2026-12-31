# CHITUBOX MCP

[English](README.md) · [Français](README.fr.md)

[![CHITUBOX MCP on Glama](https://glama.ai/mcp/servers/Slicey49/chitubox-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Slicey49/chitubox-mcp)

**Ask your AI assistant to prepare a resin print.** This independent MCP server for Windows checks a local STL, tilts it, adds supports and a raft, then can open the result in CHITUBOX or slice it to SL1 or CTB. Files stay on your PC.

![A chess rook STL before and after prepare_resin: tilted, with 33 supports, braces and a raft](docs/before-after.png)

*Actual output of `prepare_resin` on a small rook: 33 contacts, 22 braces, closed mesh. Rendered, not printed.*

> **Experimental** — Supports are fused into a new STL. Review every layer before printing. Optional slicing requires an explicit profile. No printer control.

## Installation

You need Windows x64, [Python 3.13 x64](https://www.python.org/downloads/windows/), [CHITUBOX](https://www.chitubox.com/) and [Codex CLI](https://developers.openai.com/codex/cli/), or [another MCP client](#other-mcp-clients).

1. Download and extract the [ZIP](https://github.com/Slicey49/chitubox-mcp/archive/refs/heads/main.zip).
2. Open PowerShell in the folder containing `install.ps1`.
3. Run these commands

```powershell
python --version
codex --version
.\install.ps1 -WithSlicing
codex mcp get chitubox
```

Restart Codex and ask it to call `chitubox.status`. Expect `installed: true`.

For custom paths, replace both examples below.

```powershell
.\install.ps1 -WithSlicing -Python 'C:\Python313\python.exe' -Chitubox 'D:\CHITUBOX\CHITUBOX.exe'
```

If Windows blocks a downloaded script, review its contents before running `Unblock-File .\install.ps1`. The installer registers a user-level stdio server and replaces any Codex entry named `chitubox`.

### Other MCP clients

The server uses standard MCP over stdio, so Codex is not required. Skip its registration with `-NoCodex`.

```powershell
.\install.ps1 -WithSlicing -NoCodex
```

The installer ends by printing an `mcpServers` block. Merge it into your client's configuration, for example `%APPDATA%\Claude\claude_desktop_config.json` for Claude Desktop, then restart the client. Only Codex has been used in practice so far. If you try another client, [tell us how it went](https://github.com/Slicey49/chitubox-mcp/issues).

## Try it

> Inspect C:\Models\mini.stl. Prepare it with supports from the build plate only. Tilt X by −18° and Y by 8°, rotate Z by 90°, use 0.45 mm tips and 3.5 mm spacing. Check against a 140 × 80 × 160 mm build volume and open the result in CHITUBOX.

Use your actual build dimensions. The source stays intact. The new file appears next to it as `mini_supported_<id>.stl`.

## Tools

| MCP | Action |
|---|---|
| `slice_resin` | Slice a prepared STL to SL1 or CTB v3/v4 |
| `status` | Check the executable path |
| `inspect_stl` | Measure dimensions, winding, closed edges and geometric volume |
| `prepare_resin` | Rotate, lift, add supports and check the exported mesh |
| `open_stl` | Request import without confirming the window contents |

Example arguments for `prepare_resin`

```json
{
  "path": "C:/Models/mini.stl",
  "tilt_x": -18,
  "tilt_y": 8,
  "yaw": 90,
  "spacing_mm": 3.5,
  "tip_mm": 0.45,
  "lift_mm": 6,
  "plate_only": true,
  "build_mm": [
    140,
    80,
    160
  ],
  "launch": true
}
```

Use trusted local STL files in mm, up to 250 MB and 400 mm per rotated axis. Angles are degrees in X, Y, Z order. Spacing accepts 2–10 mm, tip diameter 0.25–1 mm and lift 4–20 mm. By default yaw is 0°, launch is false and no build volume is checked.

## Automatic slicing

The `-WithSlicing` switch downloads official Windows x64 archives of [PrusaSlicer 2.9.8](https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.8) and [UVtools 7.2.3](https://github.com/sn4k3/UVtools/releases/tag/v7.2.3) and verifies SHA-256 before extraction. Omit the switch for a lightweight installation. Restart Codex and check both engine paths in `status`. Slicing runs locally outside the CHITUBOX user interface.

1. Use the output of `prepare_resin` or a connected STL with supports already attached. The slicer adds no extra supports or raft.
2. Copy [demo.json](demo.json) and replace all values with validated printer and resin settings. **Never print the fictional demo profile.** Use landscape XY coordinates, dimensions in mm, resolution in pixels, exposure in seconds and speeds in mm/min. Set both mirror flags for your LCD.
3. Pass the absolute STL path as `path` and the JSON objects as arguments to `slice_resin`. With only `profile`, PrusaSlicer generates SL1 with its own fade settings. Add `ctb` to convert with UVtools, selecting version 3 or 4 explicitly. A unique file is written next to the input.

> Prepare my STL and call slice_resin on the supported output using profile and ctb from my validated JSON. Report layer count and verified settings. Do not send anything to a printer.

The server checks archive integrity, raster dimensions and layer count. CTB readback checks version, pixel resolution, layer height, exposures, bottom count and specified lift and retract settings. Delays and multi-stage motion are not configured. If your printer requires those settings or a different format, do not print the output. Inspect the result in UVtools. No physical print has been validated.

## Before slicing

Contacts are sampled at local minima and downward faces. Some islands can be missed. The skipped count refers to rejected candidates. Setting plate_only to false allows contacts on the model, including internal surfaces. Inspect support access, holes, drainage, suction, margins and the selected resin profile. Avoid adding automatic supports twice. If validation fails, repair the original or change angles and spacing.

## Test and maintenance

Run the local cube test without launching CHITUBOX.

Omit `--slice` if you did not install the engines.

```powershell
& "$env:LOCALAPPDATA\chitubox-mcp\runtime\Scripts\python.exe" .\test_stdio.py --slice
```

To update, rerun the installer from a fresh download. To unregister, run `codex mcp remove chitubox`. Local files remain in `%LOCALAPPDATA%\chitubox-mcp`.

Independent project using the [CHITUBOX CLI](https://docs.chitubox.com/en-US/chitubox/latest/developer-reference).

## Glama listing

Browse the server and check its ratings on the [CHITUBOX MCP page on Glama](https://glama.ai/mcp/servers/Slicey49/chitubox-mcp). The server needs Windows and your local files, so it runs on your PC rather than online.

## Feedback

Your printer, your resin and your failed supports are useful information. Open an [issue](https://github.com/Slicey49/chitubox-mcp/issues) with the settings you used. If the project helps you, a star makes it easier for others to find.

## License

The original CHITUBOX MCP code in this repository is licensed under the [MIT License](LICENSE). CHITUBOX, PrusaSlicer, UVtools and the Python dependencies are separate third-party software and remain subject to their own licenses and terms. This repository does not relicense those products.
