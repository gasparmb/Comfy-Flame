# ComfyUI × Flame Integration — V2.1

A bidirectional workflow bridge between **Autodesk Flame** and **ComfyUI**, enabling AI-powered image processing directly from Flame's media panel with automatic result import.

Works on **macOS** (Flame side) and **Linux / Rocky Linux** (ComfyUI side, or both on the same machine).

---

## Overview

This hook adds a **ComfyUI** submenu to Flame's right-click context menu. Select a clip, choose a workflow, and Flame exports the frames to ComfyUI — which processes them and automatically imports the results back into the Batch Schematic reel **"ComfyUI Results"**.

Works in two configurations:
- **Local** — Flame and ComfyUI on the same machine
- **Network** — Flame on Mac, ComfyUI on a remote Linux workstation (via Tailscale / SSHFS / pipeline paths)

---

## Features

- One-click export from Flame media panel to ComfyUI
- Favorite workflows pinned at the top of the context menu
- Auto-import — a background watcher detects rendered frames and imports them back into the Batch Schematic automatically via `flame.schedule_idle_event()` (crash-safe)
- Workflow manager — browse, preview and launch ComfyUI workflows from within Flame
- Settings dialog — configure URLs, paths and preferences without touching any files
- Safari (macOS) / Chrome (Linux) integration — automatically loads the workflow in the browser
- Custom ComfyUI nodes — `LoadFromFlame` and `SendToFlame` nodes for seamless round-trip
- Multiple export formats — PNG 8/16-bit, EXR 16/32-bit float, JPEG 8-bit
- Pipeline token system — Flame-style tokens (`<project>`, `<date>`, `<batch name>`…) in export/result paths

---

## Requirements

- Autodesk Flame 2026+
- ComfyUI (Desktop app or manual install)
- macOS (Flame side) or Linux / Rocky Linux
- Python 3.10+ (bundled with Flame)
- macOS: Safari with **Develop > Allow JavaScript from Apple Events** enabled
- Linux: Google Chrome installed

---

## Installation

### Method 1 — Automated (recommended)

```bash
bash deploy.sh
```

The script detects your OS, sets the correct default paths (`~/Documents/ComfyUI` on macOS, `~/ComfyUI` on Linux), and prompts if ComfyUI is in a non-standard location. It requires `sudo` to write into `/opt/Autodesk/`.

### Method 2 — Manual

**1. Copy the Flame hook**

```bash
sudo mkdir -p /opt/Autodesk/shared/python/comfy_integration/
sudo cp comfy_integration/comfy_integration.py /opt/Autodesk/shared/python/comfy_integration/
sudo cp comfy_integration/comfy_watcher.py     /opt/Autodesk/shared/python/comfy_integration/
sudo cp -r comfy_integration/export_presets    /opt/Autodesk/shared/python/comfy_integration/
```

**2. Install the ComfyUI custom node**

```bash
# macOS
cp -r flame_integration/ ~/Documents/ComfyUI/custom_nodes/

# Linux
cp -r flame_integration/ ~/ComfyUI/custom_nodes/
```

**3. Create exchange folders**

```bash
# macOS
mkdir -p ~/Documents/ComfyUI/input/Flame_outputs
mkdir -p ~/Documents/ComfyUI/output/flame_returns
mkdir -p ~/Documents/ComfyUI/flame_comfy_workflows

# Linux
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

## Usage

1. Right-click a clip in Flame → **ComfyUI** → select a workflow
2. Flame exports the clip frames to `input/Flame_outputs/`
3. The workflow loads automatically in Safari (macOS) or Chrome (Linux)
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

~/.flame_comfy_config.json     # User configuration (auto-generated)

~/Documents/ComfyUI/           # macOS default  (~/ComfyUI on Linux)
├── custom_nodes/flame_integration/   # ComfyUI custom nodes (LoadFromFlame, SendToFlame)
├── input/Flame_outputs/              # Export staging area
├── output/flame_returns/             # Import staging area
└── flame_comfy_workflows/            # Your workflow .json files
    └── temp/                         # Temporary workflows (auto-cleaned)
```

---

## Configuration

All settings are accessible from **right-click → ComfyUI → Settings...**

| Setting | macOS default | Linux default | Description |
|---|---|---|---|
| URL | `http://127.0.0.1` | `http://127.0.0.1` | ComfyUI server address |
| Port | `8000` | `8188` | ComfyUI server port |
| ComfyUI input dir | `~/Documents/ComfyUI/input/Flame_outputs` | `~/ComfyUI/input/Flame_outputs` | Export staging folder |
| ComfyUI output dir | `~/Documents/ComfyUI/output/flame_returns` | `~/ComfyUI/output/flame_returns` | Import staging folder |
| Workflows dir | `~/Documents/ComfyUI/flame_comfy_workflows` | `~/ComfyUI/flame_comfy_workflows` | Workflow .json files |
| Export format | `PNG 8-bit` | `PNG 8-bit` | PNG 8/16-bit, EXR 16/32-bit, JPEG |
| Auto-import | ON | ON | Auto-import results into Flame |
| Timeout | 300s | 300s | Max wait time for ComfyUI |
| Pipeline export path | _(empty)_ | _(empty)_ | Token-based path for network export |
| Pipeline result path | _(empty)_ | _(empty)_ | Token-based path for network results |

### Pipeline / Token system

The pipeline path fields support **Flame-style tokens** for dynamic path resolution:

`<project>`, `<user>`, `<workstation>`, `<batch name>`, `<date>`, `<YYYY>`, `<MM>`, `<DD>`, etc.

An **"Add Token ▾"** button in Settings inserts tokens at the cursor position.

---

## ComfyUI Custom Nodes

### LoadFromFlame
Loads images exported by Flame. Supports PNG, JPG, TIFF, and EXR (with fallback chain: OpenCV → OpenImageIO → OpenEXR+Imath). Handles 8-bit, 16-bit, and 32-bit float images.

### SendToFlame
Saves processed images back to the Flame return folder and writes a notification for the watcher. Supports:
- **File types:** EXR, PNG, TIFF, JPEG
- **Bit depths:** 8-bit, 16-bit, 16-bit float, 32-bit float (valid combinations enforced per format)
- **EXR compression:** zip, zips, none, rle, pxr24, dwaa
- **Color spaces:** linear, sRGB, ACEScg
- **Pipeline copy:** optional network path for dual-output (local + pipeline share)

---

## Credits

- **Gaspar Matheron** — original design & development
- **[wilton_matos](https://github.com/wiltonflame)** — Linux support, UI improvements, multi-format export, pipeline tokens

## License

MIT
