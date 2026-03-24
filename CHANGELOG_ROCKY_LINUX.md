# Changelog

---

## V2.2 — NAS / remote paths + bug fixes (2026-03-04)

### New features

**NAS / remote path support**
- Two new config keys: `comfy_input_dir_remote` and `comfy_output_dir_remote`
- Allow defining paths **as seen from the Linux machine** when Flame (Mac) and ComfyUI (Linux) access the same NAS under different mount points
- Automatically injected into `LoadFromFlame` (via `export_dir`) and `SendToFlame` (via `return_dir`) when launching a workflow
- Priority: `comfy_input_dir_remote` takes precedence over `comfy_input_dir` for all injection

**Linux-side config file (`~/.comfy_flame_paths.json`)**
- New optional config file on the ComfyUI (Linux) machine
- Highest priority in the `LoadFromFlame` path resolution chain
- Format: `{ "export_dir": "...", "return_dir": "..." }`

**Path injection in Normal mode (interface/manual)**
- `load_workflow_in_comfyui_interface()` now injects the export path AND folder name into `FlameLoad` nodes in Normal mode (previously only in API mode)
- `widgets_values` padded to 6 elements as needed: `wv[0]` = auto_load_latest, `wv[1]` = folder, `wv[5]` = export_dir

**`folder` widget: COMBO → STRING**
- The `folder` input of `LoadFromFlame` is now a free text field (STRING) instead of a dropdown (COMBO)
- Reason: ComfyUI ignores injected values in a COMBO if the value is not already in the list

**Settings: live reload without restarting Flame**
- Injection functions now call `load_config()` (fresh disk read) instead of the stale module-level `CONFIG` global
- Settings changes take effect immediately after saving, no Flame restart required

**Settings UI — new fields**
- "ComfyUI Input (remote)" and "ComfyUI Output (remote)" fields in the Paths tab
- Explanatory hint label for NAS setup

### Bug fixes

**`LoadFromFlame` preview — EXR files**
- `OPENCV_IO_ENABLE_OPENEXR = "1"` moved to the very top of `__init__.py`, before any import
- Root cause: cv2 was already loaded by ComfyUI before the env var was set → EXR reads returned `None` → empty preview

**`LoadFromFlame` preview — general robustness**
- Explicit 3-channel normalization (handles grayscale, single-channel, 4+ channels)
- `Image.fromarray(i, 'RGB')` with explicit mode
- `os.makedirs(output_dir, exist_ok=True)` to guarantee the temp directory exists
- Removed `compress_level` parameter (Pillow compatibility)
- Confirmation log: `[Flame Load] Preview saved: ...`

**`SendToFlame` — EXR / PNG 16-bit crash**
- Removed `Image.fromarray(data, mode='I;16')` for RGB uint16 arrays (Pillow does not support this → `Cannot handle this data type: (1, 1, 3), <u2`)
- Fix: goes directly to `cv2.imwrite()` for 16-bit RGB PNG; clean fallback to 8-bit if cv2 is unavailable

**Profile save**
- `save_profile_dialog()` was building an incomplete config dict
- Missing fields added: `comfy_input_dir_remote`, `comfy_output_dir_remote`, `pipeline_export_path`, `pipeline_result_path`, `import_destination`
- `load_config_to_ui()` completed: now also updates `pipeline_export` and `pipeline_result` fields when switching profiles

### Cleanup / audit

- `import datetime` moved to module level (removed lazy import inside `log()`)
- `from pathlib import Path` removed from `comfy_integration.py` (unused)
- `import struct` removed from `flame_integration/__init__.py` (unused)
- `__version__` updated: `"2.1"` → `"2.2"`
- `get_preset_path_for_format()`: uses `load_config()` instead of the stale `CONFIG` global
- `inject_image_path_in_workflow()`: `load_config()` called once before the node loop (not once per node)

---

## V2.1 — Rocky Linux / Linux and UI Improvements

This section describes all changes made on the branch `rocky-linux-improvements` for running Comfy-Flame on Linux (e.g. Rocky Linux), plus interface, path, export format, and pipeline improvements.

**Summary:** Linux is detected via `platform.system() == 'Linux'` and gets OS-specific defaults (ComfyUI base path, port 8188). The config file was moved to `~/.flame_comfy_config.json`. Export presets were expanded to multiple formats (PNG 8/16-bit, EXR 16/32-bit, JPEG) in a new `export_presets/` folder. The UI theme was switched from "Logik Portal" to a PyFlame-standard palette (Flame 2025/2026), and user-facing strings were translated from French to English. A Flame token system was added for pipeline export/result paths (with an "Add Token" button in settings). The watcher now uses `flame.schedule_idle_event()` for safe imports into the Batch Schematic reel "ComfyUI Results", with optional pipeline notification path and stale-notification cleanup. The ComfyUI custom nodes were enhanced: LoadFromFlame supports TIFF and EXR (with multiple backends), plus `IS_CHANGED`/`VALIDATE_INPUTS`; SendToFlame gained file type, bit depth, pipeline copy, EXR compression, and related options.

---

## 1. Platform and paths

- **Config file:** Moved from next to the script to **`~/.flame_comfy_config.json`** so it is user-specific and works regardless of install location.
- **ComfyUI base path (defaults):**
  - **Linux:** `~/ComfyUI` (input: `~/ComfyUI/input/Flame_outputs`, output: `~/ComfyUI/output/flame_returns`, workflows: `~/ComfyUI/flame_comfy_workflows`).
  - **macOS (non-Linux):** `~/Documents/ComfyUI` (unchanged behaviour).
- **Default port:** **8188** on Linux, **8000** on macOS (ComfyUI often uses 8188 on Linux).
- **Presets directory:** Export presets live under **`/opt/Autodesk/shared/python/comfy_integration/export_presets/`**. The single file **`comfy_integration/EXPORT_PNG_COMFYUI.xml`** at the repo root was **removed**; the PNG 8-bit preset is now `export_presets/EXPORT_PNG_COMFYUI.xml`.

---

## 2. Configuration

New or changed keys in the JSON config:

| Key | Description | Default |
|-----|-------------|---------|
| `export_format` | Display name of the selected export preset (e.g. `"PNG 8-bit"`). | `"PNG 8-bit"` |
| `presets_dir` | Directory containing the export preset XMLs. | `"/opt/Autodesk/shared/python/comfy_integration/export_presets"` |
| `pipeline_export_path` | Token-based path for exports (optional). When set, Flame exports to this path (tokens resolved); the integration can symlink/copy into ComfyUI input. | `""` |
| `pipeline_result_path` | Token-based path for results (optional). When set, SendToFlame copies results and writes a notification here so the watcher can import from a network share. | `""` |
| `preset_path` | Now points to the default preset path (e.g. `.../export_presets/EXPORT_PNG_COMFYUI.xml`). Resolved at runtime via `get_preset_path_for_format(CONFIG['export_format'])`. | See `presets_dir` + selected format |

**Helper:** `get_preset_path_for_format(export_format)` returns the full path to the preset XML for a given format name. The mapping is in **`EXPORT_PRESETS`** (display name → XML filename).

---

## 3. Export formats and presets

- **Preset mapping (display name → XML filename):**
  - `PNG 8-bit` → `EXPORT_PNG_COMFYUI.xml`
  - `PNG 16-bit` → `EXPORT_PNG16_COMFYUI.xml`
  - `EXR 16-bit float` → `EXPORT_EXR_COMFYUI.xml`
  - `EXR 32-bit float` → `EXPORT_EXR32_COMFYUI.xml`
  - `JPEG 8-bit` → `EXPORT_JPEG_COMFYUI.xml`
- **New folder:** `comfy_integration/export_presets/` containing the five XML files above.
- **UI:** The settings dialog has an "Export format" dropdown listing these presets plus a "Custom preset..." option that shows a path field for a custom XML.

---

## 4. UI and theming

- **Theme:** The "Logik Portal" colour palette was replaced with a **PyFlame-standard** palette (aligned with Flame 2025/2026), including:
  - Background, widget, input, text, highlight, border, and state colours (e.g. `FLAME_BG`, `FLAME_WIDGET_BG`, `FLAME_BLUE`, `FLAME_HIGHLIGHT`).
  - Font: `Discreet`, size 13px.
- **Strings:** User-facing and log strings that were in French were changed to **English** (e.g. "Configuration sauvegardee" → "Configuration saved", "Erreur" → "Error", "Demarre" / "Arrete" → "Started" / "Stopped"). Some internal docstrings may still be in French; those can be anglicized in a follow-up if desired.

---

## 5. Pipeline and Flame tokens

- **Token system:** Path fields (pipeline export path, pipeline result path) support **Flame-style tokens** (aligned with the Flame WriteFile node). Resolved at export/notification time.
- **Token list (by category):**
  - **Project:** `<project>`, `<project nickname>`
  - **User:** `<user>`, `<user nickname>`, `<workstation>`
  - **Batch:** `<batch name>`, `<batch iteration>`, `<iteration>`
  - **Clip:** `<clip name>`, `<shot name>`, `<tape>`, `<clip height>`, `<clip width>`, `<clip resolution>`, `<colour space>`, `<extension>`, `<polarity>`
  - **Date/Time:** `<date>`, `<time>`, `<YYYY>`, `<YY>`, `<MM>`, `<DD>`, `<hh>`, `<mm>`, `<ss>`
- **UI:** An **"Add Token ▾"** button next to the pipeline path fields opens a menu to insert a token at the cursor.
- **Where tokens are resolved:** Export path (when using `pipeline_export_path`), pipeline result path when writing notifications and when injecting into SendToFlame nodes (`pipeline_result_path`).

---

## 6. Watcher

- **Safe import:** The watcher no longer calls Flame API from inside the QTimer callback. When a notification file is detected, the actual import is **scheduled with `flame.schedule_idle_event()`**, which runs in Flame’s idle loop (same pattern as Flame’s `watch_folder.py`). This avoids CoTimer assertions and SIGABRT/SIGSEGV.
- **Notification paths:** The watcher can monitor two notification paths: the **local** ComfyUI output dir (e.g. `.../output/flame_returns/notification.json`) and an optional **pipeline** path (e.g. a network share). `start_watcher(..., pipeline_notification_file=...)` is used when `pipeline_result_path` is set.
- **Stale notification cleanup:** On watcher start, any existing `notification.json` at the monitored paths is read and discarded (and the folder marked as already imported). This avoids re-importing from a previous session and "Destination is locked" errors when Flame starts.
- **Import target:** Imports go into the **Batch Schematic** reel named **"ComfyUI Results"** (created if missing). The previous behaviour of creating a "ComfyUI" library and date-based folders was removed; all results go into this single reel with names like `{clip_name}_comfyui_{timestamp}`.

---

## 7. ComfyUI custom nodes (`flame_integration/__init__.py`)

### LoadFromFlame

- **Formats:** Supports **`.tif` / `.tiff`** in addition to `.png`, `.jpg`, `.jpeg`, `.exr` (folder listing and API).
- **EXR loading:** New `_load_exr()` that tries, in order: **OpenCV** (with `OPENCV_IO_ENABLE_OPENEXR`), **OpenImageIO**, then **OpenEXR + Imath**. Returns float32 RGB in [0,1]. Non-EXR images still use Pillow where appropriate; 16-bit and float modes are handled for PNG/TIFF.
- **`IS_CHANGED`:** Implemented (e.g. time-based) so ComfyUI re-validates and can re-execute the node when needed.
- **`VALIDATE_INPUTS`:** Custom validation so a folder name is accepted even if not in the current dropdown, as long as the folder exists on disk when not using "auto load latest".
- **Default folder:** The "folder" input now has a default (first available folder when the list is built).

### SendToFlame

- **New required inputs:** `file_type` (exr / png / tiff / jpg), `bit_depth` (8 / 16 / 16f / 32f). Valid combinations per format are enforced (e.g. EXR: 16f, 32f; PNG: 8, 16).
- **New optional inputs:** `pipeline_result_path`, `exr_compression` (zip, zips, none, rle, pxr24, dwaa), `jpg_quality`, `colorspace` (linear, sRGB, ACEScg), `frame_padding` (for frame numbers in filenames).
- **Save logic:** EXR via OpenEXR or OpenImageIO; PNG 8/16-bit; TIFF (tifffile or Pillow); JPEG. EXR falls back to PNG 16-bit if no EXR library is available.
- **Pipeline copy:** When `pipeline_result_path` is set (from the node input or injected from config), results are copied to that path and a second **notification file** is written there (`notification.json` with `pipeline_folder` set). The Flame watcher can then import from that network path when monitoring the pipeline notification file.
- **Notification payload:** Now includes `file_type`, `bit_depth`, `colorspace`; UI text reflects format (e.g. "EXR 16-bit (zip)").

---

## 8. Breaking changes and migration

- **Config file location:** Old installs may have had config next to the script. New default is **`~/.flame_comfy_config.json`**. Users may need to copy or merge settings and point the script to the new path (or the code can be given a one-time fallback to the old path if you prefer).
- **Preset path:** The single `EXPORT_PNG_COMFYUI.xml` at repo root was **removed**. Install must copy the contents of **`comfy_integration/export_presets/`** to `/opt/Autodesk/shared/python/comfy_integration/export_presets/` (or the configured `presets_dir`).
- **Watcher import destination:** Imports no longer go into a "ComfyUI" library with date folders; they go into the Batch Schematic reel **"ComfyUI Results"**. Existing scripts or expectations that look for clips in the old structure will need to be updated.
- **SendToFlame workflow JSON:** Old workflows that do not define `file_type`, `bit_depth`, or the new optional inputs will get defaults (e.g. `file_type="exr"`, `bit_depth="16"`). Documented in the node so saved workflows remain valid.

---

## 9. Files touched

**Modified:**

- `comfy_integration/comfy_integration.py` — Config, paths, Linux detection, export presets, PyFlame UI, token system, pipeline paths, preset resolution, watcher startup (pipeline notification path).
- `comfy_integration/comfy_watcher.py` — Config path, token resolution, `schedule_idle_event` import flow, pipeline notification path, stale cleanup, import into "ComfyUI Results" reel only.
- `flame_integration/__init__.py` — LoadFromFlame: TIFF/EXR, `_load_exr`, `IS_CHANGED`, `VALIDATE_INPUTS`, default folder; SendToFlame: file_type, bit_depth, pipeline_result_path, EXR/PNG/TIFF/JPG save, pipeline copy and notification.

**Deleted:**

- `comfy_integration/EXPORT_PNG_COMFYUI.xml` (replaced by the file inside `export_presets/`).

**Added:**

- `comfy_integration/export_presets/EXPORT_PNG_COMFYUI.xml`
- `comfy_integration/export_presets/EXPORT_PNG16_COMFYUI.xml`
- `comfy_integration/export_presets/EXPORT_EXR_COMFYUI.xml`
- `comfy_integration/export_presets/EXPORT_EXR32_COMFYUI.xml`
- `comfy_integration/export_presets/EXPORT_JPEG_COMFYUI.xml`

---

## Suggested branch and commit (for Gaspar)

- **Branch name:** `rocky-linux-improvements` (or `linux-and-ui-improvements`).
- **Commit message (English):**  
  `Linux support, path/config changes, PyFlame UI, export presets, pipeline tokens, watcher idle-import, LoadFromFlame/SendToFlame enhancements`
