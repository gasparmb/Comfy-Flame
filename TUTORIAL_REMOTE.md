# Tutorial — Remote Setup (Mac + Linux via NAS)

This guide covers the full installation for the most common studio configuration:
- **Mac** running Autodesk Flame
- **Linux workstation** running ComfyUI
- **NAS** (network-attached storage) shared between both machines

Both machines read and write files through the NAS — no SSH, no file copy, no extra tooling required.

---

## Architecture overview

```
┌─────────────────────┐          ┌─────────────────────┐
│   Mac (Flame)       │          │  Linux (ComfyUI)    │
│                     │          │                     │
│  Exports frames ────┼──► NAS ◄─┼── Reads frames      │
│  Reads results  ◄───┼─── NAS ──┼─► Writes results    │
│                     │          │                     │
│  /Volumes/NAS/...   │          │  /mnt/NAS/...       │
└─────────────────────┘          └─────────────────────┘
         │                                │
         └──────── same files ────────────┘
                  different paths
```

Flame writes frames to the NAS via its Mac mount point. ComfyUI reads them from the same NAS via its Linux mount point. Results go back the same way.

---

## Step 1 — NAS folders

On the NAS, create the following folders (adapt the project path to your structure):

```
/NAS/
└── Comfy/
    ├── ComfyIN/       ← Flame exports frames here
    ├── ComfyOUT/      ← ComfyUI writes results here
    └── Workflows/     ← your ComfyUI workflow .json files
```

From the Mac, these appear as:
```
/Volumes/NAS/Comfy/ComfyIN/
/Volumes/NAS/Comfy/ComfyOUT/
/Volumes/NAS/Comfy/Workflows/
```

From the Linux machine, these appear as:
```
/mnt/NAS/Comfy/ComfyIN/
/mnt/NAS/Comfy/ComfyOUT/
/mnt/NAS/Comfy/Workflows/
```

> Adapt these paths to your actual NAS mount points. The important thing is that both machines access the **same physical folders**.

---

## Step 2 — Mac (Flame side)

### 2.1 Clone the repo

```bash
git clone https://github.com/gasparmb/Comfy-Flame.git
cd Comfy-Flame
```

### 2.2 Run the install script

```bash
bash deploy.sh
```

The script will ask for your ComfyUI install path — since ComfyUI is on Linux, **press Enter to use the default** (the hook only needs to know the NAS paths, which you'll configure in Settings next).

The script installs the Flame hook to:
```
/opt/Autodesk/shared/python/comfy_integration/
```

### 2.3 Enable JavaScript in Safari

```
Safari > Settings > Advanced > Show Develop menu  ✓
Develop > Allow JavaScript from Apple Events       ✓
```

### 2.4 Restart Flame

After restarting, you should see **ComfyUI** in the right-click context menu on any clip.

---

## Step 3 — Linux (ComfyUI side)

### 3.1 Install ComfyUI (if not already done)

```bash
cd ~
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
pip install -r requirements.txt
```

### 3.2 Install the Flame custom nodes

```bash
# On the Linux machine — clone the repo or copy the flame_integration folder
git clone https://github.com/gasparmb/Comfy-Flame.git
cp -r Comfy-Flame/flame_integration ~/ComfyUI/custom_nodes/
```

### 3.3 Install recommended dependencies

```bash
pip install opencv-python   # EXR support (strongly recommended)
pip install tifffile         # 16/32-bit TIFF support
```

### 3.4 Start ComfyUI

ComfyUI must listen on all interfaces so the Mac can reach it:

```bash
cd ~/ComfyUI
python main.py --listen 0.0.0.0 --port 8188
```

> Find the Linux machine's IP address:
> ```bash
> ip addr show | grep "inet " | grep -v 127.0.0.1
> ```
> Example result: `192.168.1.42`

### 3.5 Optional — config file on Linux

You can create `~/.comfy_flame_paths.json` on the Linux machine to set the NAS paths independently of Flame:

```json
{
    "export_dir": "/mnt/NAS/Comfy/ComfyIN",
    "return_dir": "/mnt/NAS/Comfy/ComfyOUT"
}
```

This is optional — Flame will inject the paths directly into each workflow when submitting. But this file is useful if you want the ComfyUI nodes to show the correct folders when opening a workflow manually.

---

## Step 4 — Configure Flame Settings

In Flame, right-click any clip → **ComfyUI → Settings...**

Fill in the fields as follows:

| Field | Value |
|---|---|
| **URL** | `http://192.168.1.42` *(Linux machine IP)* |
| **Port** | `8188` |
| **ComfyUI Input** | `/Volumes/NAS/Comfy/ComfyIN` *(Mac path)* |
| **ComfyUI Output** | `/Volumes/NAS/Comfy/ComfyOUT` *(Mac path)* |
| **ComfyUI Input (remote)** | `/mnt/NAS/Comfy/ComfyIN` *(Linux path)* |
| **ComfyUI Output (remote)** | `/mnt/NAS/Comfy/ComfyOUT` *(Linux path)* |
| **Workflows dir** | `/Volumes/NAS/Comfy/Workflows` *(Mac path to NAS)* |
| **Export format** | `PNG 8-bit` *(or EXR if your workflow handles it)* |
| **Auto-import** | ON |

Click **Save**.

> The **remote** path fields are what Flame injects into the ComfyUI workflow nodes. This is how the Linux machine knows where to read the frames and write the results — even if it sees a completely different path than the Mac.

---

## Step 5 — Add a workflow

Copy a ComfyUI workflow `.json` (API format) to your workflows folder on the NAS:

```
/Volumes/NAS/Comfy/Workflows/my_workflow.json
```

It will appear in Flame's context menu automatically (no restart needed).

> **API format vs Normal format:** Export your workflow from ComfyUI via **Save (API format)** in the settings menu (enable dev mode first: Settings > Enable Dev Mode). The API format is required for Auto mode (immediate execution). Normal format opens the workflow in Safari for manual review.

---

## Step 6 — First run

1. In Flame, right-click a clip → **ComfyUI → my_workflow**
2. A frame range dialog appears — choose All frames, Current frame, or a custom range
3. Flame exports the frames to `/Volumes/NAS/Comfy/ComfyIN/clip_name/`
4. The workflow opens automatically in Safari with the correct folder already injected in the `LoadFromFlame` node
5. ComfyUI starts processing
6. When done, `SendToFlame` writes the results to `/mnt/NAS/Comfy/ComfyOUT/` and creates a `notification.json`
7. The Flame watcher detects the notification and auto-imports the result into the **ComfyUI Results** reel in the current Batch

---

## Troubleshooting

**ComfyUI not reachable from Flame**
- Check that ComfyUI was started with `--listen 0.0.0.0`
- Check the IP and port in Settings
- Check that no firewall is blocking port 8188 on the Linux machine:
  ```bash
  sudo ufw allow 8188
  ```

**Frames not found by ComfyUI (`LoadFromFlame` error)**
- Check that the NAS is mounted on the Linux machine
- Check that the **remote** path fields in Flame Settings are correct (Linux paths)
- Check that the exported folder exists: `/mnt/NAS/Comfy/ComfyIN/clip_name/`

**Result not auto-imported into Flame**
- Make sure a Batch is open in Flame (the watcher retries every 3s if no Batch is open)
- Check the Flame console for `[Watcher]` messages
- Check `/tmp/comfy_flame.log` on the Mac for detailed logs

**EXR not loading on Linux**
- Install opencv-python: `pip install opencv-python`
- Or install OpenImageIO for more complete EXR support

---

## Log files

- **Mac (Flame hook):** `/tmp/comfy_flame.log`
- **Linux (ComfyUI):** terminal output where you started ComfyUI
