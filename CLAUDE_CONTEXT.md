# CONTEXTE PROJET — ComfyUI ↔ Autodesk Flame Integration

## Qui
Gaspar, artiste-auteur, entrepreneur individuel basé à Ivry-sur-Seine.
Travaille en post-production vidéo haut de gamme (RED Komodo, Autodesk Flame, AI créatif).

## Ce qu'on a construit
Un système **bidirectionnel** entre Autodesk Flame (Mac) et ComfyUI (Linux) relié via Tailscale.
Permet d'envoyer des clips depuis Flame, les traiter avec des workflows AI dans ComfyUI, et les récupérer automatiquement dans Flame.

---

## Infrastructure

### Réseau
- **Tailscale** relie les deux machines
- Mac : `gasparmatheron@Gaspars-MacBook-Pro`
- Linux : `senses-ia@100.126.234.119`
- ComfyUI tourne sur `http://100.126.234.119:8188`

### SSHFS
Le dossier ComfyUI Linux est monté sur Mac :
```
~/ComfyUI_Remote/ → /home/senses-ia/ComfyUI/ (via SSHFS)
```
**CRITIQUE : doit être monté avec `-o cache=no -o direct_io`** sinon les nouveaux fichiers créés sur Linux ne sont pas visibles sur Mac.

Commande de montage :
```bash
sshfs senses-ia@100.126.234.119:/home/senses-ia/ComfyUI ~/ComfyUI_Remote \
  -o follow_symlinks -o volname=ComfyUI_Remote -o noatime -o cache=no -o direct_io
```

---

## Fichiers clés

### Mac — Scripts Flame
**`/opt/Autodesk/shared/python/comfy_integration/comfy_integration.py`**
Script principal. Crée les menus contextuels dans Flame, gère l'export des clips, le chargement des workflows, l'ouverture de Safari. Démarre le watcher au chargement.

**`/opt/Autodesk/shared/python/comfy_integration/comfy_watcher.py`**
Watcher auto-import. Utilise **QTimer (PySide6)** au lieu de threading (threading causait des SIGSEGV dans Flame). Polling toutes les 3 secondes sur `notification.json`.

**`~/.flame_comfy_config.json`**
Config JSON : URL ComfyUI, chemins des dossiers, liste des workflows, timeout.

**`~/Documents/ComfyUI/flame_comfy_workflows/*.json`**
Workflows ComfyUI sauvegardés, chargés automatiquement dans ComfyUI via l'API.

### Linux — Custom Node ComfyUI
**`/home/senses-ia/ComfyUI/custom_nodes/flame_integration/__init__.py`**
Contient deux nodes :
- `LoadFromFlame` : charge les séquences PNG depuis `input/Flame_outputs/NOM_CLIP/`
- `SendToFlame` : sauvegarde les images dans `output/flame_returns/NOM_CLIP_HHMM/` et crée `notification.json`

**`/home/senses-ia/ComfyUI/custom_nodes/flame_integration/web/js/flame_preview.js`**
Preview animée des images dans l'interface ComfyUI.

---

## Flux de données

```
Flame → Export PNG → input/Flame_outputs/NOM_CLIP/
                              ↓
                    ComfyUI LoadFromFlame node
                              ↓
                    [Traitement AI workflow]
                              ↓
                    ComfyUI SendToFlame node
                              ↓
              output/flame_returns/NOM_CLIP_HHMM/ + notification.json
                              ↓
                    Watcher Flame (QTimer 3s)
                              ↓
              flame.import_clips() → Library ComfyUI/2026-02-11/
```

---

## API Flame importantes (trouvées par exploration)

```python
# Navigation
workspace = flame.project.current_project.current_workspace

# Libraries — IMPORTANT: utiliser workspace.libraries (pas desktop.libraries qui retourne None)
workspace.libraries                          # Liste des libraries
workspace.create_library("ComfyUI")          # Créer une library

# Folders dans une library
library.folders                              # Liste des folders
library.create_folder("2026-02-11")          # Créer un folder

# Import
flame.import_clips(path, destination)        # Import clips dans library/folder

# Clips
clip.cached                                  # Statut cache (ex: "Cached")
clip.cache_media()                           # Mettre en cache
```

**Pièges connus :**
- `desktop.libraries` → retourne `None` (ne pas utiliser)
- `desktop.create_library()` → retourne `None` (ne pas utiliser)
- `flame.media_panel.import_clips()` → n'existe pas
- `flame.batch.import_clips()` → signature différente, ne marche pas pour import library
- `flame.import_clips(path, destination)` → ✅ fonctionne
- `workspace.create_library()` → ✅ fonctionne

---

## Watcher — Logique

```python
# Évite les doublons avec deux trackers
self.imported_folders = set()        # Noms de dossiers déjà importés
self.last_notification_time = None   # Timestamp de la dernière notif

# Pour forcer un re-import depuis la console Flame
import comfy_watcher
comfy_watcher._watcher.imported_folders.clear()
comfy_watcher._watcher.last_notification_time = None
comfy_watcher._watcher._check_notification()
```

---

## Format notification.json

```json
{
  "timestamp": "20260211_162424",
  "workflow_name": "CANNY_TEST",
  "clip_name": "HASYG12",
  "output_folder": "HASYG12_2424",
  "files": ["flame_output_20260211_162424.000000.png", "..."],
  "frame_count": 30,
  "status": "ready"
}
```

Le nom du dossier = `clip_name` + `_HHMM` (ex: `HASYG12_1624`) pour éviter les doublons à chaque export.

---

## Custom Node — Détails

### SendToFlame
```python
# Le dossier est nommé avec timestamp _HHMM
base_name = clip_name if clip_name else workflow_name
folder_name = f"{base_name}_{timestamp[-4:]}"  # Ex: HASYG12_1624
```

### LoadFromFlame
- Dropdown dynamique : liste les sous-dossiers de `input/Flame_outputs/` qui contiennent des images
- Preview animée via le fichier JS
- Supporte PNG, JPG, EXR

---

## Organisation Flame résultante

```
Library: ComfyUI
└── 2026-02-11/
    ├── HASYG12_1624
    ├── BANDE_DEMO_059_1830
└── 2026-02-12/
    └── ...
```

---

## Ce qui n'est PAS encore fait
- Import en mode "Cached" automatique (`clip.cache_media()` est implémenté mais comportement à vérifier)
- Interface de gestion des workflows dans Flame (en cours dans comfy_integration.py)
- Nettoyage automatique des dossiers anciens dans `flame_returns/`
