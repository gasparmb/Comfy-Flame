#!/bin/bash
# ============================================================
# ComfyUI <-> Flame Integration — Deploy Script
# Installation locale : Flame + ComfyUI sur la même machine
#
# macOS  : ComfyUI dans ~/Documents/ComfyUI
# Linux  : ComfyUI dans ~/ComfyUI
#
# Pour une installation distante (SSHFS, réseau), copier
# les fichiers manuellement selon la documentation.
# ============================================================

set -e

# Couleurs
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ---- CHEMINS ----
FLAME_PYTHON_DIR="/opt/Autodesk/shared/python"

OS=$(uname -s)
if [ "$OS" = "Darwin" ]; then
    COMFYUI_DIR="$HOME/Documents/ComfyUI"
else
    COMFYUI_DIR="$HOME/ComfyUI"
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# ---- HEADER ----
echo ""
echo "========================================="
echo "  ComfyUI <-> Flame  —  Deploy"
echo "========================================="
echo ""
echo "  OS      : $OS"
echo "  Source  : $SCRIPT_DIR"
echo "  Flame   : $FLAME_PYTHON_DIR/comfy_integration/"
echo "  ComfyUI : $COMFYUI_DIR/custom_nodes/flame_integration/"
echo ""

# ---- VERIFICATIONS ----
if [ ! -d "$SCRIPT_DIR/comfy_integration" ]; then
    echo -e "${RED}ERREUR: comfy_integration/ introuvable dans $SCRIPT_DIR${NC}"
    exit 1
fi

if [ ! -d "$SCRIPT_DIR/flame_integration" ]; then
    echo -e "${RED}ERREUR: flame_integration/ introuvable dans $SCRIPT_DIR${NC}"
    exit 1
fi

if [ ! -d "$FLAME_PYTHON_DIR" ]; then
    echo -e "${RED}ERREUR: $FLAME_PYTHON_DIR n'existe pas.${NC}"
    echo "Flame ne semble pas installé sur cette machine."
    exit 1
fi

if [ ! -d "$COMFYUI_DIR" ]; then
    echo -e "${RED}ERREUR: $COMFYUI_DIR n'existe pas.${NC}"
    echo "ComfyUI ne semble pas installé sur cette machine."
    exit 1
fi

echo "-----------------------------------------"

# ---- 1. FLAME HOOK ----
FLAME_DEST="$FLAME_PYTHON_DIR/comfy_integration"
echo -n "Flame scripts...  "

if [ ! -w "$FLAME_PYTHON_DIR" ]; then
    echo ""
    echo -e "${YELLOW}Droits admin requis pour écrire dans $FLAME_PYTHON_DIR${NC}"
    sudo mkdir -p "$FLAME_DEST"
    sudo cp "$SCRIPT_DIR/comfy_integration/comfy_integration.py" "$FLAME_DEST/"
    sudo cp "$SCRIPT_DIR/comfy_integration/comfy_watcher.py"     "$FLAME_DEST/"
    sudo cp -r "$SCRIPT_DIR/comfy_integration/export_presets"    "$FLAME_DEST/"
    sudo chmod -R 755 "$FLAME_DEST"
else
    mkdir -p "$FLAME_DEST"
    cp "$SCRIPT_DIR/comfy_integration/comfy_integration.py" "$FLAME_DEST/"
    cp "$SCRIPT_DIR/comfy_integration/comfy_watcher.py"     "$FLAME_DEST/"
    cp -r "$SCRIPT_DIR/comfy_integration/export_presets"    "$FLAME_DEST/"
fi

echo -e "${GREEN}OK${NC}  -> $FLAME_DEST/"

# ---- 2. COMFYUI NODE ----
COMFY_DEST="$COMFYUI_DIR/custom_nodes/flame_integration"
echo -n "ComfyUI nodes...  "

mkdir -p "$COMFY_DEST/web/js"
cp "$SCRIPT_DIR/flame_integration/__init__.py"             "$COMFY_DEST/"
cp "$SCRIPT_DIR/flame_integration/web/flame_preview.js"    "$COMFY_DEST/web/"
cp "$SCRIPT_DIR/flame_integration/web/js/flame_preview.js" "$COMFY_DEST/web/js/"

echo -e "${GREEN}OK${NC}  -> $COMFY_DEST/"

# ---- 3. DOSSIERS DE TRAVAIL ----
echo -n "Work directories.."

mkdir -p "$COMFYUI_DIR/input/Flame_outputs"
mkdir -p "$COMFYUI_DIR/output/flame_returns"
mkdir -p "$COMFYUI_DIR/flame_comfy_workflows"

echo -e "  ${GREEN}OK${NC}"

# ---- RECAP ----
echo ""
echo "-----------------------------------------"
echo -e "${GREEN}Deploy terminé !${NC}"
echo ""
echo "  Flame :  $FLAME_DEST/"
echo "           comfy_integration.py"
echo "           comfy_watcher.py"
echo "           export_presets/ (5 presets XML)"
echo ""
echo "  ComfyUI: $COMFY_DEST/"
echo "           __init__.py"
echo "           web/flame_preview.js"
echo "           web/js/flame_preview.js"
echo ""
echo "  Dossiers créés si absents:"
echo "           $COMFYUI_DIR/input/Flame_outputs"
echo "           $COMFYUI_DIR/output/flame_returns"
echo "           $COMFYUI_DIR/flame_comfy_workflows"
echo ""
echo -e "${YELLOW}Redémarrez Flame pour prendre en compte les modifications.${NC}"
echo ""
