#!/bin/bash
# ============================================================
# ComfyUI <-> Flame Integration — Deploy Script
# Copie les fichiers depuis ce dossier vers leurs destinations
# ============================================================

set -e

# Couleurs
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ---- CHEMINS A CONFIGURER ----
# Flame Python hooks (partagé, tous les users)
FLAME_PYTHON_DIR="/opt/Autodesk/shared/python"

# ComfyUI custom nodes (adapter si votre ComfyUI est ailleurs)
COMFYUI_DIR="$HOME/ComfyUI"

# Dossier source (là où se trouve ce script)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# ---- VERIFICATION ----
echo ""
echo "========================================="
echo "  ComfyUI <-> Flame  —  Deploy"
echo "========================================="
echo ""
echo "Source :  $SCRIPT_DIR"
echo "Flame  :  $FLAME_PYTHON_DIR/comfy_integration/"
echo "ComfyUI:  $COMFYUI_DIR/custom_nodes/flame_integration/"
echo ""

# Vérifier que les dossiers source existent
if [ ! -d "$SCRIPT_DIR/comfy_integration" ]; then
    echo -e "${RED}ERREUR: Dossier comfy_integration/ introuvable dans $SCRIPT_DIR${NC}"
    exit 1
fi

if [ ! -d "$SCRIPT_DIR/flame_integration" ]; then
    echo -e "${RED}ERREUR: Dossier flame_integration/ introuvable dans $SCRIPT_DIR${NC}"
    exit 1
fi

# Vérifier que Flame est installé
if [ ! -d "$FLAME_PYTHON_DIR" ]; then
    echo -e "${RED}ERREUR: $FLAME_PYTHON_DIR n'existe pas.${NC}"
    echo "Flame ne semble pas installé, ou le chemin est différent."
    exit 1
fi

# Vérifier que ComfyUI est installé
if [ ! -d "$COMFYUI_DIR" ]; then
    echo -e "${YELLOW}ATTENTION: $COMFYUI_DIR n'existe pas.${NC}"
    echo "ComfyUI n'est pas à cet emplacement."
    echo ""
    read -p "Entrez le chemin vers votre dossier ComfyUI (ou Ctrl+C pour annuler): " COMFYUI_DIR
    if [ ! -d "$COMFYUI_DIR" ]; then
        echo -e "${RED}ERREUR: $COMFYUI_DIR n'existe pas.${NC}"
        exit 1
    fi
fi

echo "-----------------------------------------"

# ---- 1. FLAME : comfy_integration (nécessite sudo) ----
FLAME_DEST="$FLAME_PYTHON_DIR/comfy_integration"

echo -n "Flame scripts...  "

# /opt/Autodesk appartient à root, on a besoin de sudo
if [ ! -w "$FLAME_PYTHON_DIR" ]; then
    echo ""
    echo -e "${YELLOW}Droits admin requis pour écrire dans $FLAME_PYTHON_DIR${NC}"
    sudo mkdir -p "$FLAME_DEST"
    sudo cp "$SCRIPT_DIR/comfy_integration/comfy_integration.py"   "$FLAME_DEST/"
    sudo cp "$SCRIPT_DIR/comfy_integration/comfy_watcher.py"       "$FLAME_DEST/"
    sudo cp "$SCRIPT_DIR/comfy_integration/EXPORT_PNG_COMFYUI.xml" "$FLAME_DEST/"
    sudo chmod -R 755 "$FLAME_DEST"
else
    mkdir -p "$FLAME_DEST"
    cp "$SCRIPT_DIR/comfy_integration/comfy_integration.py"   "$FLAME_DEST/"
    cp "$SCRIPT_DIR/comfy_integration/comfy_watcher.py"       "$FLAME_DEST/"
    cp "$SCRIPT_DIR/comfy_integration/EXPORT_PNG_COMFYUI.xml" "$FLAME_DEST/"
fi

echo -e "${GREEN}OK${NC}  -> $FLAME_DEST/"

# ---- 2. COMFYUI : flame_integration (custom node) ----
COMFY_DEST="$COMFYUI_DIR/custom_nodes/flame_integration"

echo -n "ComfyUI nodes...  "

mkdir -p "$COMFY_DEST/web/js"

cp "$SCRIPT_DIR/flame_integration/__init__.py"          "$COMFY_DEST/"
cp "$SCRIPT_DIR/flame_integration/web/flame_preview.js" "$COMFY_DEST/web/"
cp "$SCRIPT_DIR/flame_integration/web/js/flame_preview.js" "$COMFY_DEST/web/js/"

echo -e "${GREEN}OK${NC}  -> $COMFY_DEST/"

# ---- 3. DOSSIERS DE TRAVAIL ----
echo -n "Work directories.."

COMFY_INPUT="$COMFYUI_DIR/input/Flame_outputs"
COMFY_OUTPUT="$COMFYUI_DIR/output/flame_returns"
WORKFLOWS="$HOME/flame_comfy_workflows"

mkdir -p "$COMFY_INPUT"
mkdir -p "$COMFY_OUTPUT"
mkdir -p "$WORKFLOWS"

echo -e "  ${GREEN}OK${NC}"

# ---- RECAP ----
echo ""
echo "-----------------------------------------"
echo -e "${GREEN}Deploy terminé !${NC}"
echo ""
echo "  Flame :  $FLAME_DEST/"
echo "           comfy_integration.py"
echo "           comfy_watcher.py"
echo "           EXPORT_PNG_COMFYUI.xml"
echo ""
echo "  ComfyUI: $COMFY_DEST/"
echo "           __init__.py"
echo "           web/flame_preview.js"
echo "           web/js/flame_preview.js"
echo ""
echo "  Dossiers créés si absents:"
echo "           $COMFY_INPUT"
echo "           $COMFY_OUTPUT"
echo "           $WORKFLOWS"
echo ""
echo -e "${YELLOW}Redémarrez Flame pour prendre en compte les modifications.${NC}"
echo ""
