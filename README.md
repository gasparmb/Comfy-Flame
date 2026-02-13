# ComfyUI × Flame Integration

A bidirectional workflow bridge between **Autodesk Flame** and **ComfyUI**, enabling AI-powered image processing directly from Flame's media panel with automatic result import.

---

## Overview

This hook adds a **ComfyUI** submenu to Flame's right-click context menu. Select a clip, choose a workflow, and Flame exports the frames to ComfyUI — which processes them and automatically imports the results back into your Flame library.

Works in two configurations:
- **Local** — Flame and ComfyUI on the same Mac
- **Network** — Flame on Mac, ComfyUI on a remote Linux workstation (via Tailscale / SSHFS)

---

## Features

- 🎬 **One-click export** from Flame media panel to ComfyUI
- ⚡ **Favorite workflows** pinned at the top of the context menu
- 🔄 **Auto-import** — a background watcher detects rendered frames and imports them back into Flame automatically
- 🗂 **Workflow manager** — browse, preview and launch ComfyUI workflows from within Flame
- ⚙️ **Settings dialog** — configure URLs, paths and preferences without touching any files
- 🌐 **Safari integration** — automatically loads the workflow in the browser and triggers execution
- 🔌 **Custom ComfyUI nodes** — `LoadFromFlame` and `SendToFlame` nodes for seamless round-trip

---

## Requirements

- Autodesk Flame 2026+
- ComfyUI (Desktop app or manual install)
- macOS (Flame side)
- Python 3.10+ (bundled with Flame)
- Safari with **Develop > Allow JavaScript from Apple Events** enabled

---

## Installation

### 1. Copy the Flame hook

```bash
sudo cp comfy_integration.py /opt/Autodesk/shared/python/comfy_integration/
sudo cp comfy_watcher.py /opt/Autodesk/shared/python/comfy_integration/
sudo cp EXPORT_PNG_COMFYUI.xml /opt/Autodesk/shared/python/comfy_integration/
```

### 2. Install the ComfyUI custom node

```bash
cp -r flame_integration/ ~/Documents/ComfyUI/custom_nodes/
```

### 3. Create exchange folders

```bash
mkdir -p ~/Documents/ComfyUI/input/Flame_outputs
mkdir -p ~/Documents/ComfyUI/output/flame_returns
mkdir -p ~/Documents/ComfyUI/flame_comfy_workflows
```

### 4. Enable JavaScript in Safari

```
Safari > Settings > Advanced > Show Develop menu
Develop > Allow JavaScript from Apple Events  ✓
```

### 5. Restart Flame

The config file (`comfy_config.json`) is created automatically on first launch with paths based on the current user.

---

## Usage

1. Right-click a clip in Flame → **ComfyUI** → select a workflow
2. Flame exports the clip frames to `input/Flame_outputs/`
3. The workflow loads automatically in Safari / ComfyUI
4. Run the queue in ComfyUI
5. Results are imported back into Flame automatically in a timestamped library folder

---

## Project Structure

```
/opt/Autodesk/shared/python/comfy_integration/
├── comfy_integration.py       # Main Flame hook (context menu, settings, export)
├── comfy_watcher.py           # Background watcher (auto-import)
├── comfy_config.json          # Configuration (auto-generated)
└── EXPORT_PNG_COMFYUI.xml     # Flame export preset

~/Documents/ComfyUI/
├── custom_nodes/flame_integration/   # ComfyUI custom nodes
├── input/Flame_outputs/              # Export staging area
├── output/flame_returns/             # Import staging area
└── flame_comfy_workflows/            # Your workflow .json files
    └── temp/                         # Temporary workflows (auto-cleaned)
```

---

## Configuration

All settings are accessible from **right-click → ComfyUI → Settings...**

| Setting | Default |
|---|---|
| URL | `http://127.0.0.1` |
| Port | `8000` |
| Auto-import | ON |
| Timeout | 300s |

For network setup, configure the remote host under the **Network** tab and mount the remote ComfyUI input/output directories via SSHFS.

---

## License

MIT
