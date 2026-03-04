# ComfyUI × Flame Integration — V2.2

A bidirectional workflow bridge between **Autodesk Flame** and **ComfyUI**, enabling AI-powered image processing directly from Flame's media panel with automatic result import.

Works on **macOS** (Flame side) and **Linux / Rocky Linux** (ComfyUI side, or both on the same machine).

---

## Overview

This hook adds a **ComfyUI** submenu to Flame's right-click context menu. Select a clip, choose a workflow, and Flame exports the frames to ComfyUI — which processes them and automatically imports the results back into the Batch Schematic reel **"ComfyUI Results"**.

Works in three configurations:
- **Local** — Flame and ComfyUI on the same machine
- **Network Share (NAS)** — Flame on Mac, ComfyUI on a remote Linux workstation, both accessing the same NAS mount point (recommended for NAS-based studios)
- **Remote SSH** — Flame on Mac, ComfyUI on a remote Linux workstation via SSH/SCP

---

## Features

- One-click export from Flame media panel to ComfyUI
- Favorite workflows pinned at the top of the context menu
- Auto-import — a background watcher detects rendered frames and imports them back into the Batch Schematic automatically via `flame.schedule_idle_event()` (crash-safe)
- Workflow manager — browse, preview and launch ComfyUI workflows from within Flame
- Settings dialog — configure URLs, paths and preferences without touching any files; changes take effect immediately without restarting Flame
- Safari (macOS) integration — automatically loads the workflow in the browser
- Custom ComfyUI nodes — `LoadFromFlame` and `SendToFlame` nodes for seamless round-trip
- Multiple export formats — PNG 8/16-bit, EXR 16/32-bit float, JPEG 8-bit
- NAS/remote path support — separate path configuration for local (Mac) and remote (Linux) machines
- Pipeline token system — Flame-style tokens (`<project>`, `<date>`, `<batch name>`…) in export/result paths

---

## Requirements

- Autodesk Flame 2026+
- ComfyUI (manual install on Linux recommended)
- macOS (Flame side) + Linux / Rocky Linux (ComfyUI side)
- Python 3.10+ (bundled with Flame)
- macOS: Safari with **Develop > Allow JavaScript from Apple Events** enabled
- ComfyUI side: `numpy`, `Pillow`, `torch` (standard ComfyUI deps). `opencv-python` recommended for EXR support.

---

## Installation

### Method 1 — Automated (recommended)

```bash
bash deploy.sh
```

The script detects your OS, sets the correct default paths (`~/Documents/ComfyUI` on macOS, `~/ComfyUI` on Linux), copies the Flame hook and the ComfyUI custom node, and creates the work directories.

### Method 2 — Manual

**1. Copy the Flame hook (Mac)**

```bash
sudo mkdir -p /opt/Autodesk/shared/python/comfy_integration/
sudo cp comfy_integration/comfy_integration.py /opt/Autodesk/shared/python/comfy_integration/
sudo cp comfy_integration/comfy_watcher.py     /opt/Autodesk/shared/python/comfy_integration/
sudo cp -r comfy_integration/export_presets    /opt/Autodesk/shared/python/comfy_integration/
```

**2. Install the ComfyUI custom node (Linux)**

```bash
cp -r flame_integration/ ~/ComfyUI/custom_nodes/
```

**3. Create exchange folders**

```bash
# Mac (local paths, or NAS mount point)
mkdir -p ~/Documents/ComfyUI/input/Flame_outputs
mkdir -p ~/Documents/ComfyUI/output/flame_returns
mkdir -p ~/Documents/ComfyUI/flame_comfy_workflows

# Linux (local paths, or NAS mount point)
mkdir -p ~/ComfyUI/input/Flame_outputs
mkdir -p ~/ComfyUI/output/flame_returns
mkdir -p ~/ComfyUI/flame_comfy_workflows
```

**4. Enable JavaScript in Safari (macOS only)**

```
Safari > Settings > Advanced > Show Develop menu
Develop > Allow JavaScript from Apple Events  ✓
```

**5. Restart Flame**

The config file (`~/.flame_comfy_config.json`) is created automatically on first launch.

---

## NAS / Network Share Setup

If Flame (Mac) and ComfyUI (Linux) share files via a NAS, both machines see the same folders under different mount points. Configure this in **Settings → Paths**:

| Field | Mac example | Linux example |
|---|---|---|
| ComfyUI Input | `/Volumes/SERVER/PROJECT/COMFYIN` | *(ignored)* |
| ComfyUI Output | `/Volumes/SERVER/PROJECT/COMFYOUT` | *(ignored)* |
| ComfyUI Input (remote) | *(Mac path to NAS)* | `/mnt/NAS/PROJECT/COMFYIN` |
| ComfyUI Output (remote) | *(Mac path to NAS)* | `/mnt/NAS/PROJECT/COMFYOUT` |

The **remote** fields are the paths **as seen from the Linux ComfyUI machine**. Flame injects them directly into the `LoadFromFlame` and `SendToFlame` nodes when launching a workflow.

On the Linux ComfyUI machine, you can also create `~/.comfy_flame_paths.json` to set the paths independently:

```json
{
    "export_dir": "/mnt/NAS/PROJECT/COMFYIN",
    "return_dir": "/mnt/NAS/PROJECT/COMFYOUT"
}
```

---

## Usage

1. Right-click a clip in Flame → **ComfyUI** → select a workflow
2. Flame exports the clip frames to the configured input folder
3. The workflow loads automatically in Safari with the correct folder path injected
4. Run the queue in ComfyUI
5. Results are imported automatically into the Batch Schematic reel **"ComfyUI Results"**

> **Note:** The reel "ComfyUI Results" is created in the currently open Batch. If no Batch is open when ComfyUI finishes, the watcher will retry every 3 seconds until one is opened.

---

## Project Structure

```
/opt/Autodesk/shared/python/comfy_integration/
├── comfy_integration.py       # Main Flame hook (context menu, settings, export)
├── comfy_watcher.py           # Background watcher (auto-import via idle loop)
└── export_presets/            # Flame export preset XMLs
    ├── EXPORT_PNG_COMFYUI.xml
    ├── EXPORT_PNG16_COMFYUI.xml
    ├── EXPORT_EXR_COMFYUI.xml
    ├── EXPORT_EXR32_COMFYUI.xml
    └── EXPORT_JPEG_COMFYUI.xml

~/.flame_comfy_config.json          # User config (Mac / Flame side, auto-generated)
~/.comfy_flame_paths.json           # Optional config (Linux / ComfyUI side)

~/Documents/ComfyUI/                # macOS default  (~/ComfyUI on Linux)
├── custom_nodes/flame_integration/ # ComfyUI custom nodes (LoadFromFlame, SendToFlame)
├── input/Flame_outputs/            # Export staging area
├── output/flame_returns/           # Import staging area
└── flame_comfy_workflows/          # Your workflow .json files
    └── temp/                       # Temporary workflows (auto-cleaned)
```

---

## Configuration

All settings are accessible from **right-click → ComfyUI → Settings...**

| Setting | macOS default | Linux default | Description |
|---|---|---|---|
| URL | `http://127.0.0.1` | `http://127.0.0.1` | ComfyUI server address |
| Port | `8000` | `8188` | ComfyUI server port |
| ComfyUI Input | `~/Documents/ComfyUI/input/Flame_outputs` | `~/ComfyUI/input/Flame_outputs` | Export folder (local path) |
| ComfyUI Output | `~/Documents/ComfyUI/output/flame_returns` | `~/ComfyUI/output/flame_returns` | Results folder (local path) |
| ComfyUI Input (remote) | *(empty)* | *(empty)* | Same folder as seen from ComfyUI machine |
| ComfyUI Output (remote) | *(empty)* | *(empty)* | Same folder as seen from ComfyUI machine |
| Workflows dir | `~/Documents/ComfyUI/flame_comfy_workflows` | `~/ComfyUI/flame_comfy_workflows` | Workflow .json files |
| Export format | `PNG 8-bit` | `PNG 8-bit` | PNG 8/16-bit, EXR 16/32-bit, JPEG |
| Auto-import | ON | ON | Auto-import results into Flame |
| Timeout | 300s | 300s | Max wait time for ComfyUI |
| Pipeline export path | *(empty)* | *(empty)* | Token-based path for network export |
| Pipeline result path | *(empty)* | *(empty)* | Token-based path for network results |

### Pipeline / Token system

The pipeline path fields support **Flame-style tokens** for dynamic path resolution:

`<project>`, `<user>`, `<workstation>`, `<batch name>`, `<date>`, `<YYYY>`, `<MM>`, `<DD>`, etc.

An **"Add Token ▾"** button in Settings inserts tokens at the cursor position.

---

## ComfyUI Custom Nodes

### LoadFromFlame
Loads image sequences exported by Flame. Supports PNG, JPG, TIFF, and EXR.

- **EXR support:** fallback chain OpenCV → OpenImageIO → OpenEXR+Imath. `OPENCV_IO_ENABLE_OPENEXR` is set automatically at startup.
- **Bit depths:** 8-bit, 16-bit, 32-bit float — all normalized to [0,1] float32 tensors.
- **Preview:** first frame always shown as a thumbnail in the ComfyUI interface.
- **Folder injection:** the export folder path is injected automatically by Flame — no need to type it manually.
- The `folder` input is a **free text field** (not a dropdown) so the injected value is always accepted.

### SendToFlame
Saves processed images back to the Flame return folder and writes a `notification.json` for the watcher.

- **File types:** EXR, PNG, TIFF, JPEG
- **Bit depths:** 8-bit, 16-bit, 16-bit float, 32-bit float (valid combinations enforced per format)
- **EXR save:** via OpenEXR or OpenImageIO; falls back to PNG 16-bit if no EXR library available
- **PNG 16-bit:** saved via cv2 (proper uint16 RGB); falls back to 8-bit if cv2 unavailable
- **EXR compression:** zip, zips, none, rle, pxr24, dwaa
- **Color spaces:** linear, sRGB, ACEScg
- **Pipeline copy:** optional second output path for dual-output (local + NAS/pipeline share)

---

## Credits

- **Gaspar Matheron** — original design & development
- **[wilton_matos](https://github.com/wiltonflame)** — Linux support, UI improvements, multi-format export, pipeline tokens

## License

MIT
