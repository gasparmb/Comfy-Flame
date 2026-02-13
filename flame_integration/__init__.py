# -*- coding: utf-8 -*-
"""
ComfyUI Custom Node: Flame Integration
Complete bidirectional integration between Autodesk Flame and ComfyUI
"""

import os
import json
import glob
import shutil
from datetime import datetime
from pathlib import Path
import numpy as np
from PIL import Image
import torch
import folder_paths
import server
from aiohttp import web

WEB_DIRECTORY = "./web"

# Configuration
COMFY_BASE = Path(__file__).parent.parent.parent
FLAME_EXPORT_DIR = str(COMFY_BASE / "input" / "Flame_outputs")
FLAME_RETURN_DIR = str(COMFY_BASE / "output" / "flame_returns")
FLAME_NOTIFICATION_FILE = str(COMFY_BASE / "output" / "flame_returns" / "notification.json")

os.makedirs(FLAME_RETURN_DIR, exist_ok=True)

print(f"[Flame Integration] Initialized:")
print(f"  Export Dir: {FLAME_EXPORT_DIR}")
print(f"  Return Dir: {FLAME_RETURN_DIR}")


SELECTION_INDEX_OPTIONS = ["Last", "Last-1", "Last-2", "Last-3", "Last-4",
                           "Last-5", "Last-6", "Last-7", "Last-8", "Last-9"]


def parse_selection_index(s):
    """'Last' -> 0, 'Last-1' -> 1, 'Last-2' -> 2, etc."""
    if s == "Last":
        return 0
    try:
        return int(s.split("-")[1])
    except (IndexError, ValueError):
        return 0


def get_flame_folders():
    """Get list of available Flame export folders"""
    folders = []
    if os.path.exists(FLAME_EXPORT_DIR):
        for item in os.listdir(FLAME_EXPORT_DIR):
            if item.startswith('.'):
                continue
            item_path = os.path.join(FLAME_EXPORT_DIR, item)
            if os.path.isdir(item_path):
                images = [f for f in os.listdir(item_path)
                         if f.lower().endswith(('.png', '.jpg', '.jpeg', '.exr'))]
                if images:
                    folders.append(item)
    
    folders.sort(reverse=True)
    return folders if folders else [""]


class LoadFromFlame:
    """Load image sequences from Flame exports"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "auto_load_latest": ("BOOLEAN", {"default": True}),
                "folder": (get_flame_folders(), {}),
                "start_frame": ("INT", {"default": 0, "min": 0, "max": 10000}),
                "max_frames": ("INT", {"default": -1, "min": -1, "max": 10000}),
                "selection_index": (SELECTION_INDEX_OPTIONS, {"default": "Last"}),
            },
        }
    
    RETURN_TYPES = ("IMAGE", "MASK", "INT", "STRING")
    RETURN_NAMES = ("images", "masks", "frame_count", "source_name")
    FUNCTION = "load_sequence"
    CATEGORY = "Flame Integration"
    
    def load_sequence(self, auto_load_latest, folder, start_frame=0, max_frames=-1, selection_index="Last"):
        """Load image sequence from selected folder"""

        # Si auto_load_latest, prendre le dossier selon selection_index
        if auto_load_latest:
            folders = get_flame_folders()
            if not folders or folders[0] == "":
                print(f"[Flame Load] No folders found")
                return self._return_empty("No folders")

            idx = parse_selection_index(selection_index)

            if idx >= len(folders):
                print(f"[Flame Load] WARNING: {selection_index} (idx={idx}) but only {len(folders)} folder(s) available. Using last available.")
                idx = len(folders) - 1

            folder = folders[idx]
            print(f"[Flame Load] Auto-loading {selection_index} (idx={idx}): {folder}")
        
        if not folder:
            print(f"[Flame Load] No folder selected")
            return self._return_empty("No folder")
        
        export_path = os.path.join(FLAME_EXPORT_DIR, folder)
        
        if not os.path.exists(export_path):
            print(f"[Flame Load] ERROR: Folder not found: {export_path}")
            return self._return_empty(folder)
        
        return self._load_images_from_path(export_path, folder, start_frame, max_frames)
    
    def _return_empty(self, name):
        """Return empty tensors"""
        empty_img = torch.zeros((1, 64, 64, 3))
        empty_mask = torch.zeros((1, 64, 64))
        return {"ui": {"images": []}, "result": (empty_img, empty_mask, 0, name)}
    
    def _load_images_from_path(self, export_path, source_name, start_frame, max_frames):
        """Load images from path"""
        image_files = []
        for ext in ['.png', '.jpg', '.jpeg', '.exr']:
            image_files.extend(glob.glob(os.path.join(export_path, f"*{ext}")))
        
        image_files.sort()
        
        if not image_files:
            print(f"[Flame Load] ERROR: No images in {export_path}")
            return self._return_empty(source_name)
        
        if start_frame > 0:
            image_files = image_files[start_frame:]
        
        if max_frames > 0:
            image_files = image_files[:max_frames]
        
        print(f"[Flame Load] Loading {len(image_files)} frames from {source_name}")
        
        images = []
        masks = []
        
        for img_path in image_files:
            img = Image.open(img_path)
            
            if img.mode != 'RGB':
                if img.mode == 'RGBA':
                    mask = np.array(img.split()[-1]).astype(np.float32) / 255.0
                    masks.append(mask)
                    img = img.convert('RGB')
                else:
                    img = img.convert('RGB')
                    masks.append(np.ones((img.size[1], img.size[0]), dtype=np.float32))
            else:
                masks.append(np.ones((img.size[1], img.size[0]), dtype=np.float32))
            
            img_array = np.array(img).astype(np.float32) / 255.0
            images.append(img_array)
        
        images_tensor = torch.from_numpy(np.stack(images))
        masks_tensor = torch.from_numpy(np.stack(masks))
        
        print(f"[Flame Load] Loaded {len(images)} frames successfully")
        
        # Preview
        results = []
        for tensor_img in images_tensor:
            i = 255. * tensor_img.cpu().numpy()
            img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))
            
            output_dir = folder_paths.get_temp_directory()
            
            import hashlib
            import time
            hash_str = hashlib.sha256(f"{source_name}{time.time()}".encode()).hexdigest()[:16]
            preview_filename = f"flame_preview_{hash_str}.png"
            preview_path = os.path.join(output_dir, preview_filename)
            
            img.save(preview_path, compress_level=4)
            
            results.append({
                "filename": preview_filename,
                "subfolder": "",
                "type": "temp"
            })
        
        return {"ui": {"images": results}, "result": (images_tensor, masks_tensor, len(images), source_name)}


class SendToFlame:
    """Send processed images back to Flame"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "filename_prefix": ("STRING", {"default": "flame_output"}),
            },
            "optional": {
                "workflow_name": ("STRING", {"default": ""}),
                "clip_name": ("STRING", {"default": ""}),
            }
        }
    
    RETURN_TYPES = ()
    FUNCTION = "send_to_flame"
    OUTPUT_NODE = True
    CATEGORY = "Flame Integration"
    
    def send_to_flame(self, images, filename_prefix="flame_output", workflow_name="", clip_name=""):
        """Save images and notify Flame"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Nom du dossier avec timestamp _HHMM
        base_name = clip_name if clip_name else (workflow_name if workflow_name else filename_prefix)
        folder_name = f"{base_name}_{timestamp[-4:]}"  # Ajoute _HHMM à la fin
        
        output_folder = os.path.join(FLAME_RETURN_DIR, folder_name)
        os.makedirs(output_folder, exist_ok=True)
        
        saved_files = []
        
        for idx, image in enumerate(images):
            i = 255. * image.cpu().numpy()
            img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))
            
            if len(images) > 1:
                filename = f"{filename_prefix}_{timestamp}.{idx:06d}.png"
            else:
                filename = f"{filename_prefix}_{timestamp}.png"
            
            filepath = os.path.join(output_folder, filename)
            img.save(filepath, compress_level=4)
            saved_files.append(filename)
            
            print(f"[Flame Return] Saved: {filepath}")
        
        notification = {
            "timestamp": timestamp,
            "workflow_name": workflow_name if workflow_name else "unknown",
            "clip_name": clip_name if clip_name else base_name,
            "output_folder": folder_name,
            "files": saved_files,
            "frame_count": len(saved_files),
            "status": "ready"
        }
        
        with open(FLAME_NOTIFICATION_FILE, 'w') as f:
            json.dump(notification, f, indent=2)
        
        print(f"[Flame Return] Notification created")
        print(f"[Flame Return] {len(saved_files)} images ready for Flame")
        
        return {"ui": {"text": [f"Sent {len(saved_files)} images to Flame in folder: {folder_name}"]}}


NODE_CLASS_MAPPINGS = {
    "FlameLoad": LoadFromFlame,
    "FlameSend": SendToFlame,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "FlameLoad": "Load from Flame",
    "FlameSend": "Send to Flame",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]


# API routes
@server.PromptServer.instance.routes.get("/flame/folder_images")
async def get_folder_images(request):
    folder = request.rel_url.query.get("folder", "")
    max_frames = int(request.rel_url.query.get("max_frames", "20"))

    if not folder or ".." in folder:
        return web.json_response({"error": "Invalid folder"}, status=400)

    folder_path = os.path.join(FLAME_EXPORT_DIR, folder)
    if not os.path.isdir(folder_path):
        return web.json_response({"error": "Folder not found"}, status=404)

    image_files = []
    for ext in ['.png', '.jpg', '.jpeg', '.exr']:
        image_files.extend(glob.glob(os.path.join(folder_path, f"*{ext}")))
    image_files.sort()

    if not image_files:
        return web.json_response({"error": "No images"}, status=404)

    total_frames = len(image_files)

    if max_frames > 0 and total_frames > max_frames:
        step = total_frames / max_frames
        image_files = [image_files[int(i * step)] for i in range(max_frames)]

    filenames = [os.path.basename(f) for f in image_files]

    return web.json_response({
        "subfolder": f"Flame_outputs/{folder}",
        "total_frames": total_frames,
        "preview_frames": len(filenames),
        "images": filenames
    })
