"""
ComfyUI Watcher - Mode Polling avec QTimer
Compatible Flame (pas de threading brut)
"""

import os
import json
from PySide6 import QtCore

try:
    import flame
except ImportError:
    flame = None


def log(msg):
    """Log pour Flame"""
    try:
        if flame:
            flame.messages.show_in_console(msg, duration=0)
    except:
        pass


class ComfyUIWatcher(QtCore.QObject):
    """Watcher en mode polling avec QTimer (compatible Qt/Flame)"""
    
    def __init__(self, output_dir, notification_file, check_interval=3000):
        super().__init__()
        self.output_dir = output_dir
        self.notification_file = notification_file
        self.check_interval = check_interval  # millisecondes
        self.last_notification_time = None
        self.imported_folders = set()
        
        # Timer Qt (thread-safe avec Flame)
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self._check_notification)
        
        log(f"[ComfyUI Watcher] Initialise - polling {check_interval/1000}s")
    
    def start(self):
        """Demarre le watcher"""
        if not self.timer.isActive():
            self.timer.start(self.check_interval)
            log("[ComfyUI Watcher] Demarre")
    
    def stop(self):
        """Arrete le watcher"""
        if self.timer.isActive():
            self.timer.stop()
            log("[ComfyUI Watcher] Arrete")
    
    def _check_notification(self):
        """Verifie si un nouveau fichier notification existe"""
        if not os.path.exists(self.notification_file):
            return
        
        try:
            with open(self.notification_file, 'r') as f:
                notification = json.load(f)
            
            timestamp = notification.get('timestamp', '')
            output_folder = notification.get('output_folder', '')
            
            if not output_folder:
                return
            
            # Eviter de re-importer
            if output_folder in self.imported_folders:
                return
            
            if self.last_notification_time and timestamp <= self.last_notification_time:
                return
            
            log(f"[ComfyUI Watcher] Nouvelle notification: {output_folder}")
            
            # Import dans Flame
            self._import_to_flame(notification)
            
            # Mettre a jour le tracker
            self.last_notification_time = timestamp
            self.imported_folders.add(output_folder)
            
            # Supprimer notification
            try:
                os.remove(self.notification_file)
            except:
                pass
                
        except json.JSONDecodeError:
            pass
        except Exception as e:
            log(f"[ComfyUI Watcher] Erreur: {e}")
    
    def _import_to_flame(self, notification):
        """Importe les images dans Flame"""
        if not flame:
            log("[ComfyUI Watcher] Flame non disponible")
            return
        
        output_folder = notification.get('output_folder', '')
        clip_name = notification.get('clip_name', output_folder)
        frame_count = notification.get('frame_count', 0)
        
        folder_path = os.path.join(self.output_dir, output_folder)
        
        if not os.path.exists(folder_path):
            log(f"[ComfyUI Watcher] ERREUR: Dossier introuvable: {folder_path}")
            return
        
        log(f"[ComfyUI Watcher] Import: {clip_name} ({frame_count} frames)")
        
        try:
            from datetime import datetime
            workspace = flame.project.current_project.current_workspace
            
            # Chercher la library ComfyUI
            comfyui_library = None
            libraries = workspace.libraries if workspace.libraries else []
            
            for library in libraries:
                if library.name == "ComfyUI":
                    comfyui_library = library
                    break
            
            # Si elle n'existe pas, la créer
            if not comfyui_library:
                comfyui_library = workspace.create_library("ComfyUI")
                log("[ComfyUI Watcher] Library ComfyUI creee")
            
            # Créer ou trouver le dossier de la date du jour
            today = datetime.now().strftime("%Y-%m-%d")
            date_folder = None
            
            for folder in comfyui_library.folders:
                if folder.name == today:
                    date_folder = folder
                    break
            
            if not date_folder:
                date_folder = comfyui_library.create_folder(today)
                log(f"[ComfyUI Watcher] Dossier {today} cree")
            
            # Import dans le dossier de date
            flame.import_clips(folder_path, date_folder)
            
            log(f"[ComfyUI Watcher] ✓ Import reussi: {clip_name} dans {today}/")
            
        except Exception as e:
            import traceback
            log(f"[ComfyUI Watcher] ERREUR import: {e}")
            log(f"[ComfyUI Watcher] Traceback: {traceback.format_exc()}")


# Instance globale
_watcher = None


def start_watcher(output_dir, notification_file):
    """Demarre le watcher global"""
    global _watcher
    
    if _watcher:
        _watcher.stop()
    
    _watcher = ComfyUIWatcher(output_dir, notification_file, check_interval=3000)
    _watcher.start()
    
    return _watcher


def stop_watcher():
    """Arrete le watcher global"""
    global _watcher
    
    if _watcher:
        _watcher.stop()
        _watcher = None
