# -*- coding: utf-8 -*-

"""
ComfyUI Integration for Flame
Version: 2.0 - Workflow Integration
Author: Gaspar Matheron
Creation Date: 07.02.2025

Description:
    Export clips to ComfyUI and automatically load them in a selected workflow.
    
Menu:
    Right-click on clip -> ComfyUI -> [List of available workflows]

To install:
    1. Copy comfy_integration.py to: /opt/Autodesk/shared/python/comfy_integration/
    2. Copy EXPORT_PNG_COMFYUI.xml to: /opt/Autodesk/shared/python/comfy_integration/
    3. Save your ComfyUI workflows as JSON in: ~/flame_comfy_workflows/
    4. Restart Flame

Workflow Setup:
    1. In ComfyUI, create your workflow (e.g., with MatAnyone for matting)
    2. Save the workflow as API format: Settings -> Enable Dev Mode Options
    3. Click "Save (API Format)" and save to ~/flame_comfy_workflows/AutoMatte.json
    4. The workflow will appear in the Flame menu automatically
"""

import os
import re
import time
import json
from pathlib import Path
from PySide6 import QtWidgets, QtCore, QtGui

# Import du watcher
try:
    import comfy_watcher
except ImportError:
    comfy_watcher = None
    print("[ComfyUI] Warning: comfy_watcher non disponible")

# ================== CONFIG ==================
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "comfy_config.json")

# Configuration par defaut — chemins dynamiques bases sur le user courant
_HOME = os.path.expanduser("~")
DEFAULT_CONFIG = {
    "comfy_url": "http://127.0.0.1",
    "comfy_port": 8000,
    "comfy_input_dir": os.path.join(_HOME, "Documents/ComfyUI/input/Flame_outputs"),
    "comfy_output_dir": os.path.join(_HOME, "Documents/ComfyUI/output/flame_returns"),
    "preset_path": "/opt/Autodesk/shared/python/comfy_integration/EXPORT_PNG_COMFYUI.xml",
    "workflows_dir": os.path.join(_HOME, "Documents/ComfyUI/flame_comfy_workflows"),
    "output_format": "png",
    "output_quality": 95,
    "colorspace": "default",
    "timeout": 300,
    "auto_import": True,
    "open_browser_manual": True,
    "show_notifications": True,
    "favorite_workflows": [],  # Liste des noms de workflows favoris
    "connection_mode": "local",  # local, remote_ssh, network_share
    "remote_ssh_host": "user@remote-host",
    "remote_path": "/home/user/ComfyUI/input/Flame_outputs",
}

# Charger la config
def load_config():
    """Charge la configuration depuis le fichier JSON"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
            # Merge avec les valeurs par defaut pour les nouveaux parametres
            for key, value in DEFAULT_CONFIG.items():
                if key not in config:
                    config[key] = value
            return config
        except Exception as e:
            log(f"Erreur chargement config: {e}")
            return DEFAULT_CONFIG.copy()
    return DEFAULT_CONFIG.copy()

def save_config(config):
    """Sauvegarde la configuration dans le fichier JSON"""
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        log(f"Configuration sauvegardee: {CONFIG_FILE}")
        return True
    except Exception as e:
        log(f"Erreur sauvegarde config: {e}")
        return False

# ========== PROFILES MANAGEMENT ==========
PROFILES_DIR = os.path.expanduser("~/.flame_comfy_profiles")

def get_profile_path(profile_name):
    """Retourne le chemin vers un fichier de profil"""
    safe_name = profile_name.replace(" ", "_").lower()
    return os.path.join(PROFILES_DIR, f"{safe_name}.json")

def list_profiles():
    """Liste tous les profils disponibles"""
    if not os.path.exists(PROFILES_DIR):
        return []
    
    profiles = []
    for filename in os.listdir(PROFILES_DIR):
        if filename.endswith('.json'):
            profile_name = filename[:-5].replace("_", " ").title()
            profiles.append(profile_name)
    
    return sorted(profiles)

def save_profile(profile_name, config):
    """Sauvegarde un profil de configuration"""
    try:
        if not os.path.exists(PROFILES_DIR):
            os.makedirs(PROFILES_DIR)
        
        profile_path = get_profile_path(profile_name)
        with open(profile_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        log(f"Profil sauvegarde: {profile_name}")
        return True
    except Exception as e:
        log(f"Erreur sauvegarde profil: {e}")
        return False

def load_profile(profile_name):
    """Charge un profil de configuration"""
    try:
        profile_path = get_profile_path(profile_name)
        if os.path.exists(profile_path):
            with open(profile_path, 'r') as f:
                config = json.load(f)
            
            # Merge avec les valeurs par defaut
            for key, value in DEFAULT_CONFIG.items():
                if key not in config:
                    config[key] = value
            
            return config
        return None
    except Exception as e:
        log(f"Erreur chargement profil: {e}")
        return None

def delete_profile(profile_name):
    """Supprime un profil"""
    try:
        profile_path = get_profile_path(profile_name)
        if os.path.exists(profile_path):
            os.remove(profile_path)
            log(f"Profil supprime: {profile_name}")
            return True
        return False
    except Exception as e:
        log(f"Erreur suppression profil: {e}")
        return False

# Charger la config au demarrage
CONFIG = load_config()

# Variables globales (pour compatibilite avec le code existant)
COMFY_URL = f"{CONFIG['comfy_url']}:{CONFIG['comfy_port']}"
COMFY_INPUT_DIR = CONFIG['comfy_input_dir']
COMFY_OUTPUT_DIR = CONFIG['comfy_output_dir']
PRESET_PATH = CONFIG['preset_path']
WORKFLOWS_DIR = CONFIG['workflows_dir']

FLAME_NOTIFICATION_FILE = os.path.join(COMFY_OUTPUT_DIR, 'notification.json')

FILE_WAIT_TIMEOUT = 60
__version__ = "2.1"
# ============================================


def log(msg):
    """Print avec prefix"""
    print(f"[ComfyUI] {msg}")


def sanitize_filename(name):
    """Nettoie le nom de fichier"""
    return re.sub(r'[<>:"/\\|?*]', "_", name)


# ========== LOGIK PORTAL EXACT COLORS ==========
LP_BG = '#1e1e1e'
LP_DARKER_BG = '#181818'
LP_WIDGET_BG = '#2d2d2d'
LP_WIDGET_HOVER = '#3a3a3a'
LP_TABLE_HEADER = '#353535'
LP_TABLE_ROW_HOVER = '#2a2a2a'
LP_TEXT = '#c8c8c8'
LP_TEXT_DIM = '#808080'
LP_HIGHLIGHT = '#4a9eff'
LP_BORDER = '#404040'
LP_TAB_INACTIVE = '#2a2a2a'
LP_TAB_UNDERLINE = '#4a9eff'


class ComfyUISettingsDialog(QtWidgets.QDialog):
    """Interface de configuration pour l'integration ComfyUI - Style Logik Portal"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ComfyUI Integration - Settings")
        self.setMinimumSize(800, 650)
        self.config = load_config()
        self.setup_ui()
        self.apply_flame_style()
    
    def apply_flame_style(self):
        """Applique le style Logik Portal exact"""
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {LP_BG};
                color: {LP_TEXT};
                font-family: 'Discreet';
                font-size: 13px;
            }}
            
            QLabel {{
                color: {LP_TEXT};
                background-color: transparent;
                font-size: 13px;
                border: none;
                padding-top: 4px;
            }}
            
            QLabel#header {{
                font-size: 18px;
                color: {LP_TEXT_DIM};
                font-weight: 300;
                padding-top: 0px;
            }}
            
            QLabel#section {{
                font-size: 13px;
                color: {LP_TEXT_DIM};
                padding: 12px 0px 8px 0px;
            }}
            
            QLineEdit {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 8px 12px;
                selection-background-color: {LP_HIGHLIGHT};
                outline: none;
            }}
            
            QLineEdit:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QLineEdit:focus {{
                background-color: {LP_WIDGET_HOVER};
                outline: none;
                border: none;
            }}
            
            QSpinBox {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 8px 12px;
            }}
            
            QSpinBox:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QSpinBox::up-button, QSpinBox::down-button {{
                background-color: transparent;
                border: none;
                width: 16px;
            }}
            
            QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QComboBox {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 8px 12px;
            }}
            
            QComboBox:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QComboBox::drop-down {{
                border: none;
                width: 20px;
            }}
            
            QComboBox QAbstractItemView {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                selection-background-color: {LP_HIGHLIGHT};
                border: none;
            }}
            
            QPushButton {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 10px 24px;
                font-weight: 500;
                font-size: 13px;
                outline: none;
            }}
            
            QPushButton:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QPushButton:pressed {{
                background-color: {LP_DARKER_BG};
                outline: none;
            }}
            
            QPushButton:focus {{
                outline: none;
                border: none;
            }}
            
            QPushButton#primary {{
                background-color: {LP_HIGHLIGHT};
                color: white;
            }}
            
            QPushButton#primary:hover {{
                background-color: #1a8fcf;
            }}
            
            QCheckBox {{
                color: {LP_TEXT};
                spacing: 8px;
            }}
            
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                background-color: {LP_WIDGET_BG};
                border: none;
            }}
            
            QCheckBox::indicator:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QCheckBox::indicator:checked {{
                background-color: {LP_HIGHLIGHT};
            }}
            
            QTabWidget::pane {{
                border: none;
                background-color: {LP_BG};
            }}
            
            QTabBar::tab {{
                background-color: transparent;
                color: {LP_TEXT_DIM};
                padding: 12px 24px;
                border: none;
                border-bottom: 2px solid transparent;
            }}
            
            QTabBar::tab:hover {{
                color: {LP_TEXT};
            }}
            
            QTabBar::tab:selected {{
                color: {LP_TEXT};
                border-bottom: 2px solid {LP_HIGHLIGHT};
            }}
        """)
    
    def setup_ui(self):
        """Creer l'interface style Logik Portal"""
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Container
        container = QtWidgets.QWidget()
        container_layout = QtWidgets.QVBoxLayout(container)
        container_layout.setSpacing(20)
        container_layout.setContentsMargins(30, 30, 30, 30)
        
        # Header
        header_layout = QtWidgets.QVBoxLayout()
        header_layout.setSpacing(4)
        
        title = QtWidgets.QLabel("ComfyUI Integration Settings")
        title.setObjectName("header")
        header_layout.addWidget(title)
        
        version = QtWidgets.QLabel(f"<small>v{__version__}</small>")
        version.setStyleSheet(f"color: {LP_TEXT_DIM}; font-size: 11px;")
        header_layout.addWidget(version)
        
        container_layout.addLayout(header_layout)
        
        # Profile Management
        profile_layout = QtWidgets.QHBoxLayout()
        profile_layout.setSpacing(12)
        
        profile_label = QtWidgets.QLabel("Profile:")
        profile_label.setStyleSheet(f"color: {LP_TEXT_DIM};")
        profile_layout.addWidget(profile_label)
        
        self.profile_combo = QtWidgets.QComboBox()
        self.profile_combo.addItem("Current")
        
        # Charger les profils disponibles
        profiles = list_profiles()
        for profile in profiles:
            self.profile_combo.addItem(profile)
        
        self.profile_combo.currentTextChanged.connect(self.on_profile_changed)
        profile_layout.addWidget(self.profile_combo)
        
        save_profile_btn = QtWidgets.QPushButton("Save Profile")
        save_profile_btn.clicked.connect(self.save_profile_dialog)
        profile_layout.addWidget(save_profile_btn)
        
        self.delete_profile_btn = QtWidgets.QPushButton("Delete")
        self.delete_profile_btn.clicked.connect(self.delete_profile_dialog)
        self.delete_profile_btn.setEnabled(False)  # Disabled pour "Current"
        profile_layout.addWidget(self.delete_profile_btn)
        
        profile_layout.addStretch()
        
        container_layout.addLayout(profile_layout)
        container_layout.addSpacing(10)
        
        # Tabs
        tabs = QtWidgets.QTabWidget()
        
        # TAB 1: CONNECTION
        connection_tab = QtWidgets.QWidget()
        connection_layout = QtWidgets.QVBoxLayout(connection_tab)
        connection_layout.setSpacing(16)
        connection_layout.setContentsMargins(0, 20, 0, 0)
        
        conn_label = QtWidgets.QLabel("ComfyUI Server")
        conn_label.setObjectName("section")
        connection_layout.addWidget(conn_label)
        
        conn_form = QtWidgets.QFormLayout()
        conn_form.setSpacing(12)
        conn_form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        conn_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        conn_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        
        self.url_input = QtWidgets.QLineEdit(self.config['comfy_url'])
        self.url_input.setPlaceholderText("http://127.0.0.1")
        conn_form.addRow("URL:", self.url_input)
        
        self.port_input = QtWidgets.QSpinBox()
        self.port_input.setRange(1000, 65535)
        self.port_input.setValue(self.config['comfy_port'])
        conn_form.addRow("Port:", self.port_input)
        
        test_btn = QtWidgets.QPushButton("Test Connection")
        test_btn.clicked.connect(self.test_connection)
        test_btn.setFixedWidth(160)
        conn_form.addRow("", test_btn)
        
        connection_layout.addLayout(conn_form)
        connection_layout.addStretch()
        
        tabs.addTab(connection_tab, "Connection")
        
        # TAB 2: PATHS
        paths_tab = QtWidgets.QWidget()
        paths_layout = QtWidgets.QVBoxLayout(paths_tab)
        paths_layout.setSpacing(16)
        paths_layout.setContentsMargins(0, 20, 0, 0)
        
        paths_label = QtWidgets.QLabel("File Paths")
        paths_label.setObjectName("section")
        paths_layout.addWidget(paths_label)
        
        paths_form = QtWidgets.QFormLayout()
        paths_form.setSpacing(12)
        paths_form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        paths_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        paths_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        
        input_layout = QtWidgets.QHBoxLayout()
        self.input_dir = QtWidgets.QLineEdit(self.config['comfy_input_dir'])
        input_btn = QtWidgets.QPushButton("Browse")
        input_btn.clicked.connect(lambda: self.browse_directory(self.input_dir))
        input_btn.setFixedWidth(100)
        input_layout.addWidget(self.input_dir)
        input_layout.addWidget(input_btn)
        paths_form.addRow("ComfyUI Input:", input_layout)
        
        output_layout = QtWidgets.QHBoxLayout()
        self.output_dir = QtWidgets.QLineEdit(self.config['comfy_output_dir'])
        output_btn = QtWidgets.QPushButton("Browse")
        output_btn.clicked.connect(lambda: self.browse_directory(self.output_dir))
        output_btn.setFixedWidth(100)
        output_layout.addWidget(self.output_dir)
        output_layout.addWidget(output_btn)
        paths_form.addRow("ComfyUI Output:", output_layout)
        
        workflows_layout = QtWidgets.QHBoxLayout()
        self.workflows_dir = QtWidgets.QLineEdit(self.config['workflows_dir'])
        workflows_btn = QtWidgets.QPushButton("Browse")
        workflows_btn.clicked.connect(lambda: self.browse_directory(self.workflows_dir))
        workflows_btn.setFixedWidth(100)
        workflows_layout.addWidget(self.workflows_dir)
        workflows_layout.addWidget(workflows_btn)
        paths_form.addRow("Workflows:", workflows_layout)
        
        preset_layout = QtWidgets.QHBoxLayout()
        self.preset_path = QtWidgets.QLineEdit(self.config['preset_path'])
        preset_btn = QtWidgets.QPushButton("Browse")
        preset_btn.clicked.connect(lambda: self.browse_file(self.preset_path, "XML Files (*.xml)"))
        preset_btn.setFixedWidth(100)
        preset_layout.addWidget(self.preset_path)
        preset_layout.addWidget(preset_btn)
        paths_form.addRow("Export Preset:", preset_layout)
        
        paths_layout.addLayout(paths_form)
        
        # Section Connection Mode
        paths_layout.addSpacing(20)
        
        connection_label = QtWidgets.QLabel("Connection Mode")
        connection_label.setObjectName("section")
        paths_layout.addWidget(connection_label)
        
        connection_form = QtWidgets.QFormLayout()
        connection_form.setSpacing(12)
        connection_form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        connection_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        connection_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        
        self.connection_mode = QtWidgets.QComboBox()
        self.connection_mode.addItem("Local", "local")
        self.connection_mode.addItem("Remote (SSH)", "remote_ssh")
        self.connection_mode.addItem("Network Share", "network_share")
        
        # Selectionner le mode actuel
        current_mode = self.config.get('connection_mode', 'local')
        index = self.connection_mode.findData(current_mode)
        if index >= 0:
            self.connection_mode.setCurrentIndex(index)
        
        self.connection_mode.currentIndexChanged.connect(self.on_connection_mode_changed)
        connection_form.addRow("Mode:", self.connection_mode)
        
        # Champs SSH (visibles seulement en mode remote_ssh)
        self.remote_ssh_host = QtWidgets.QLineEdit(self.config.get('remote_ssh_host', ''))
        self.remote_ssh_host.setPlaceholderText("user@host or IP")
        self.ssh_host_row = connection_form.addRow("SSH Host:", self.remote_ssh_host)
        
        self.remote_path = QtWidgets.QLineEdit(self.config.get('remote_path', ''))
        self.remote_path.setPlaceholderText("/path/on/remote/server")
        self.remote_path_row = connection_form.addRow("Remote Path:", self.remote_path)
        
        paths_layout.addLayout(connection_form)
        
        # Mettre a jour la visibilite des champs selon le mode
        self.on_connection_mode_changed()
        
        paths_layout.addStretch()
        
        tabs.addTab(paths_tab, "Paths")
        
        # TAB 3: EXPORT
        export_tab = QtWidgets.QWidget()
        export_layout = QtWidgets.QVBoxLayout(export_tab)
        export_layout.setSpacing(16)
        export_layout.setContentsMargins(0, 20, 0, 0)
        
        export_label = QtWidgets.QLabel("Export Settings")
        export_label.setObjectName("section")
        export_layout.addWidget(export_label)
        
        export_form = QtWidgets.QFormLayout()
        export_form.setSpacing(12)
        export_form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        export_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        export_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        
        self.format_combo = QtWidgets.QComboBox()
        self.format_combo.addItems(["png", "exr", "jpeg", "tiff"])
        self.format_combo.setCurrentText(self.config['output_format'])
        export_form.addRow("Format:", self.format_combo)
        
        self.quality_spin = QtWidgets.QSpinBox()
        self.quality_spin.setRange(1, 100)
        self.quality_spin.setValue(self.config['output_quality'])
        export_form.addRow("Quality:", self.quality_spin)
        
        self.colorspace_input = QtWidgets.QLineEdit(self.config['colorspace'])
        self.colorspace_input.setPlaceholderText("default, ACEScg, sRGB, etc.")
        export_form.addRow("Colorspace:", self.colorspace_input)
        
        export_layout.addLayout(export_form)
        export_layout.addStretch()
        
        tabs.addTab(export_tab, "Export")
        
        # TAB 4: BEHAVIOR
        behavior_tab = QtWidgets.QWidget()
        behavior_layout = QtWidgets.QVBoxLayout(behavior_tab)
        behavior_layout.setSpacing(16)
        behavior_layout.setContentsMargins(0, 20, 0, 0)
        
        behavior_label = QtWidgets.QLabel("Workflow Behavior")
        behavior_label.setObjectName("section")
        behavior_layout.addWidget(behavior_label)
        
        behavior_form = QtWidgets.QFormLayout()
        behavior_form.setSpacing(12)
        behavior_form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        behavior_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        behavior_form.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        
        self.timeout_spin = QtWidgets.QSpinBox()
        self.timeout_spin.setRange(30, 3600)
        self.timeout_spin.setValue(self.config['timeout'])
        self.timeout_spin.setSuffix(" seconds")
        behavior_form.addRow("Timeout:", self.timeout_spin)
        
        self.auto_import_check = QtWidgets.QCheckBox("Auto-import results into Flame")
        self.auto_import_check.setChecked(self.config['auto_import'])
        behavior_form.addRow("", self.auto_import_check)
        
        self.open_browser_check = QtWidgets.QCheckBox("Open browser in manual mode")
        self.open_browser_check.setChecked(self.config['open_browser_manual'])
        behavior_form.addRow("", self.open_browser_check)
        
        self.notifications_check = QtWidgets.QCheckBox("Show Flame notifications")
        self.notifications_check.setChecked(self.config['show_notifications'])
        behavior_form.addRow("", self.notifications_check)
        
        behavior_layout.addLayout(behavior_form)
        behavior_layout.addStretch()
        
        tabs.addTab(behavior_tab, "Behavior")
        
        container_layout.addWidget(tabs)
        
        # Bottom buttons
        button_layout = QtWidgets.QHBoxLayout()
        button_layout.setSpacing(12)
        
        reset_btn = QtWidgets.QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self.reset_defaults)
        reset_btn.setFixedWidth(160)
        button_layout.addWidget(reset_btn)
        
        button_layout.addStretch()
        
        cancel_btn = QtWidgets.QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        cancel_btn.setFixedWidth(120)
        button_layout.addWidget(cancel_btn)
        
        save_btn = QtWidgets.QPushButton("Save")
        save_btn.clicked.connect(self.save_and_accept)
        save_btn.setObjectName("primary")
        save_btn.setFixedWidth(120)
        button_layout.addWidget(save_btn)
        
        container_layout.addLayout(button_layout)
        
        main_layout.addWidget(container)
    
    def browse_directory(self, line_edit):
        """Ouvre un dialog pour choisir un dossier"""
        directory = QtWidgets.QFileDialog.getExistingDirectory(
            self, "Select Directory", line_edit.text()
        )
        if directory:
            line_edit.setText(directory)
    
    def browse_file(self, line_edit, file_filter):
        """Ouvre un dialog pour choisir un fichier"""
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select File", line_edit.text(), file_filter
        )
        if filename:
            line_edit.setText(filename)
    
    def test_connection(self):
        """Test la connexion a ComfyUI"""
        url = f"{self.url_input.text()}:{self.port_input.value()}"
        try:
            import urllib.request
            response = urllib.request.urlopen(f"{url}/system_stats", timeout=5)
            if response.status == 200:
                msg = QtWidgets.QMessageBox(self)
                msg.setWindowTitle("Connection Test")
                msg.setText("✓ Connection successful!")
                msg.setInformativeText(f"ComfyUI is running at:\n{url}")
                msg.setIcon(QtWidgets.QMessageBox.Information)
                msg.exec_()
            else:
                msg = QtWidgets.QMessageBox(self)
                msg.setWindowTitle("Connection Test")
                msg.setText(f"✗ Unexpected response code: {response.status}")
                msg.setIcon(QtWidgets.QMessageBox.Warning)
                msg.exec_()
        except Exception as e:
            msg = QtWidgets.QMessageBox(self)
            msg.setWindowTitle("Connection Test")
            msg.setText("✗ Connection failed")
            msg.setInformativeText(f"{str(e)}\n\nMake sure ComfyUI is running.")
            msg.setIcon(QtWidgets.QMessageBox.Warning)
            msg.exec_()
    
    def on_profile_changed(self, profile_name):
        """Quand on change de profil dans le dropdown"""
        if profile_name == "Current":
            self.delete_profile_btn.setEnabled(False)
            return
        
        self.delete_profile_btn.setEnabled(True)
        
        # Charger le profil
        config = load_profile(profile_name)
        if config:
            self.config = config
            self.load_config_to_ui()
    
    def load_config_to_ui(self):
        """Charge la config dans l'UI"""
        self.url_input.setText(self.config['comfy_url'])
        self.port_input.setValue(self.config['comfy_port'])
        self.input_dir.setText(self.config['comfy_input_dir'])
        self.output_dir.setText(self.config['comfy_output_dir'])
        self.workflows_dir.setText(self.config['workflows_dir'])
        self.preset_path.setText(self.config['preset_path'])
        self.format_combo.setCurrentText(self.config['output_format'])
        self.quality_spin.setValue(self.config['output_quality'])
        self.colorspace_input.setText(self.config['colorspace'])
        self.timeout_spin.setValue(self.config['timeout'])
        self.auto_import_check.setChecked(self.config['auto_import'])
        self.open_browser_check.setChecked(self.config['open_browser_manual'])
        self.notifications_check.setChecked(self.config['show_notifications'])
        
        # Connection mode
        current_mode = self.config.get('connection_mode', 'local')
        index = self.connection_mode.findData(current_mode)
        if index >= 0:
            self.connection_mode.setCurrentIndex(index)
        
        self.remote_ssh_host.setText(self.config.get('remote_ssh_host', ''))
        self.remote_path.setText(self.config.get('remote_path', ''))
    
    def on_connection_mode_changed(self):
        """Affiche/masque les champs selon le mode de connexion"""
        mode = self.connection_mode.currentData()
        
        # Champs SSH visibles seulement en mode remote_ssh
        is_remote_ssh = (mode == 'remote_ssh')
        self.remote_ssh_host.setVisible(is_remote_ssh)
        self.remote_path.setVisible(is_remote_ssh)
        
        # Masquer aussi les labels (rows)
        # Note: Les labels sont dans le FormLayout, on ne peut pas les masquer facilement
        # Solution: activer/desactiver au lieu de masquer
        self.remote_ssh_host.setEnabled(is_remote_ssh)
        self.remote_path.setEnabled(is_remote_ssh)
    
    def save_profile_dialog(self):
        """Dialog pour sauvegarder un profil"""
        current_profile = self.profile_combo.currentText()
        
        # Demander le nom du profil
        profile_name, ok = QtWidgets.QInputDialog.getText(
            self, "Save Profile",
            "Enter profile name:",
            QtWidgets.QLineEdit.Normal,
            current_profile if current_profile != "Current" else ""
        )
        
        if ok and profile_name:
            # Sauvegarder la config actuelle de l'UI
            config = {
                'comfy_url': self.url_input.text(),
                'comfy_port': self.port_input.value(),
                'comfy_input_dir': self.input_dir.text(),
                'comfy_output_dir': self.output_dir.text(),
                'workflows_dir': self.workflows_dir.text(),
                'preset_path': self.preset_path.text(),
                'output_format': self.format_combo.currentText(),
                'output_quality': self.quality_spin.value(),
                'colorspace': self.colorspace_input.text(),
                'timeout': self.timeout_spin.value(),
                'auto_import': self.auto_import_check.isChecked(),
                'open_browser_manual': self.open_browser_check.isChecked(),
                'show_notifications': self.notifications_check.isChecked(),
                'connection_mode': self.connection_mode.currentData(),
                'remote_ssh_host': self.remote_ssh_host.text(),
                'remote_path': self.remote_path.text(),
                'favorite_workflows': self.config.get('favorite_workflows', []),
            }
            
            if save_profile(profile_name, config):
                # Rafraichir le dropdown
                self.profile_combo.blockSignals(True)
                self.profile_combo.clear()
                self.profile_combo.addItem("Current")
                
                profiles = list_profiles()
                for profile in profiles:
                    self.profile_combo.addItem(profile)
                
                # Selectionner le profil sauvegarde
                index = self.profile_combo.findText(profile_name)
                if index >= 0:
                    self.profile_combo.setCurrentIndex(index)
                
                self.profile_combo.blockSignals(False)
                
                msg = QtWidgets.QMessageBox(self)
                msg.setWindowTitle("Profile Saved")
                msg.setText(f"Profile '{profile_name}' saved successfully!")
                msg.setIcon(QtWidgets.QMessageBox.Information)
                msg.exec_()
    
    def delete_profile_dialog(self):
        """Dialog pour supprimer un profil"""
        profile_name = self.profile_combo.currentText()
        
        if profile_name == "Current":
            return
        
        reply = QtWidgets.QMessageBox.question(
            self, "Delete Profile",
            f"Are you sure you want to delete profile '{profile_name}'?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if reply == QtWidgets.QMessageBox.Yes:
            if delete_profile(profile_name):
                # Rafraichir le dropdown
                self.profile_combo.blockSignals(True)
                self.profile_combo.clear()
                self.profile_combo.addItem("Current")
                
                profiles = list_profiles()
                for profile in profiles:
                    self.profile_combo.addItem(profile)
                
                self.profile_combo.setCurrentIndex(0)  # Retour a "Current"
                self.profile_combo.blockSignals(False)
                self.delete_profile_btn.setEnabled(False)
                
                msg = QtWidgets.QMessageBox(self)
                msg.setWindowTitle("Profile Deleted")
                msg.setText(f"Profile '{profile_name}' deleted successfully!")
                msg.setIcon(QtWidgets.QMessageBox.Information)
                msg.exec_()
    
    def reset_defaults(self):
        """Restore les valeurs par defaut"""
        reply = QtWidgets.QMessageBox.question(
            self, "Reset to Defaults",
            "Are you sure you want to reset all settings to default values?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if reply == QtWidgets.QMessageBox.Yes:
            self.config = DEFAULT_CONFIG.copy()
            self.load_config_to_ui()
    
    def save_and_accept(self):
        """Sauvegarde la config et ferme le dialog"""
        self.config['comfy_url'] = self.url_input.text()
        self.config['comfy_port'] = self.port_input.value()
        self.config['comfy_input_dir'] = self.input_dir.text()
        self.config['comfy_output_dir'] = self.output_dir.text()
        self.config['workflows_dir'] = self.workflows_dir.text()
        self.config['preset_path'] = self.preset_path.text()
        self.config['output_format'] = self.format_combo.currentText()
        self.config['output_quality'] = self.quality_spin.value()
        self.config['colorspace'] = self.colorspace_input.text()
        self.config['timeout'] = self.timeout_spin.value()
        self.config['auto_import'] = self.auto_import_check.isChecked()
        self.config['open_browser_manual'] = self.open_browser_check.isChecked()
        self.config['show_notifications'] = self.notifications_check.isChecked()
        self.config['connection_mode'] = self.connection_mode.currentData()
        self.config['remote_ssh_host'] = self.remote_ssh_host.text()
        self.config['remote_path'] = self.remote_path.text()
        
        if save_config(self.config):
            msg = QtWidgets.QMessageBox(self)
            msg.setWindowTitle("Settings Saved")
            msg.setText("Settings saved successfully!")
            msg.setInformativeText("Restart Flame for all changes to take effect.")
            msg.setIcon(QtWidgets.QMessageBox.Information)
            msg.exec_()
            self.accept()
        else:
            msg = QtWidgets.QMessageBox(self)
            msg.setWindowTitle("Save Error")
            msg.setText("Failed to save settings.")
            msg.setIcon(QtWidgets.QMessageBox.Warning)
            msg.exec_()


def show_settings_dialog():
    """Affiche le dialog de configuration"""
    dialog = ComfyUISettingsDialog()
    result = dialog.exec_()
    
    if result == QtWidgets.QDialog.Accepted:
        # Recharger la config globale
        global CONFIG, COMFY_URL, COMFY_INPUT_DIR, COMFY_OUTPUT_DIR, PRESET_PATH, WORKFLOWS_DIR, FLAME_NOTIFICATION_FILE
        CONFIG = load_config()
        COMFY_URL = f"{CONFIG['comfy_url']}:{CONFIG['comfy_port']}"
        COMFY_INPUT_DIR = CONFIG['comfy_input_dir']
        COMFY_OUTPUT_DIR = CONFIG['comfy_output_dir']
        PRESET_PATH = CONFIG['preset_path']
        WORKFLOWS_DIR = CONFIG['workflows_dir']
        
        # Recalculer le fichier notification
        FLAME_NOTIFICATION_FILE = os.path.join(COMFY_OUTPUT_DIR, 'notification.json')
        
        log("Configuration reloadee")
        log(f"  Input Dir: {COMFY_INPUT_DIR}")
        log(f"  Output Dir: {COMFY_OUTPUT_DIR}")
        return True
    
    return False


# Nouveau WorkflowManagerDialog - Style Logik Portal exact

class WorkflowManagerDialog(QtWidgets.QDialog):
    """Gestionnaire de workflows - Style Logik Portal exact"""
    
    def __init__(self, selection=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("")  # Pas de titre dans la barre
        self.setMinimumSize(1100, 700)
        self.config = load_config()
        self.workflows = get_available_workflows()
        self.selection = selection
        self.selected_workflow = None
        self.setup_ui()
        self.apply_logik_style()
        self.populate_table()
    
    def apply_logik_style(self):
        """Style Logik Portal exact"""
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {LP_BG};
                color: {LP_TEXT};
                font-family: 'Discreet';
                font-size: 13px;
            }}
            
            QLabel#title {{
                color: {LP_TEXT_DIM};
                font-size: 18px;
                font-weight: 300;
            }}
            
            QLabel#section {{
                color: {LP_TEXT_DIM};
                font-size: 13px;
                padding-bottom: 8px;
            }}
            
            QTableWidget {{
                background-color: {LP_BG};
                color: {LP_TEXT};
                border: none;
                gridline-color: {LP_BORDER};
                selection-background-color: {LP_TABLE_ROW_HOVER};
                selection-color: {LP_TEXT};
                outline: none;
            }}
            
            QTableWidget::item {{
                padding: 8px;
                border-bottom: 1px solid {LP_BORDER};
                outline: none;
            }}
            
            QTableWidget::item:hover {{
                background-color: {LP_TABLE_ROW_HOVER};
            }}
            
            QTableWidget::item:selected {{
                background-color: {LP_TABLE_ROW_HOVER};
                outline: none;
                border: none;
            }}
            
            QTableWidget::item:focus {{
                outline: none;
                border-bottom: 1px solid {LP_BORDER};
            }}
            
            QHeaderView::section {{
                background-color: {LP_TABLE_HEADER};
                color: {LP_TEXT_DIM};
                padding: 10px 8px;
                border: none;
                border-right: 1px solid {LP_BORDER};
                border-bottom: 1px solid {LP_BORDER};
                font-weight: 500;
            }}
            
            QHeaderView::section:hover {{
                background-color: {LP_WIDGET_HOVER};
                color: {LP_TEXT};
            }}
            
            QLineEdit {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 8px 12px;
                margin-left: 8px;
                outline: none;
            }}
            
            QLineEdit:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QLineEdit:focus {{
                background-color: {LP_WIDGET_HOVER};
                outline: none;
                border: none;
            }}
            
            QTextEdit {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 12px;
            }}
            
            QPushButton {{
                background-color: {LP_WIDGET_BG};
                color: {LP_TEXT};
                border: none;
                padding: 10px 24px;
                font-size: 13px;
                outline: none;
            }}
            
            QPushButton:hover {{
                background-color: {LP_WIDGET_HOVER};
            }}
            
            QPushButton:pressed {{
                background-color: {LP_DARKER_BG};
                outline: none;
            }}
            
            QPushButton:focus {{
                outline: none;
                border: none;
            }}
            
            QPushButton#primary {{
                background-color: {LP_HIGHLIGHT};
                color: white;
            }}
            
            QPushButton#primary:hover {{
                background-color: #5aa8ff;
            }}
            
            QPushButton#favorite {{
                color: #ffd700;
            }}
        """)
    
    def setup_ui(self):
        """Interface style Logik Portal"""
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title = QtWidgets.QLabel(f"ComfyUI Workflow Manager v{__version__}")
        title.setObjectName("title")
        main_layout.addWidget(title)
        
        main_layout.addSpacing(20)
        
        # Section label
        section_label = QtWidgets.QLabel("Available Workflows")
        section_label.setObjectName("section")
        main_layout.addWidget(section_label)
        
        # Table
        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Name", "Format", "Modified", "Favorite"])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QtWidgets.QHeaderView.Fixed)
        self.table.setColumnWidth(3, 80)
        self.table.setSelectionBehavior(QtWidgets.QTableWidget.SelectRows)
        self.table.setSelectionMode(QtWidgets.QTableWidget.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        main_layout.addWidget(self.table)
        
        main_layout.addSpacing(12)
        
        # Buttons row
        button_layout = QtWidgets.QHBoxLayout()
        button_layout.setSpacing(12)
        
        refresh_btn = QtWidgets.QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_workflows)
        button_layout.addWidget(refresh_btn)
        
        self.favorite_btn = QtWidgets.QPushButton("★ Toggle Favorite")
        self.favorite_btn.setObjectName("favorite")
        self.favorite_btn.clicked.connect(self.toggle_favorite)
        self.favorite_btn.setEnabled(False)
        button_layout.addWidget(self.favorite_btn)
        
        button_layout.addStretch()
        
        self.load_btn = QtWidgets.QPushButton("Load Workflow")
        self.load_btn.setObjectName("primary")
        self.load_btn.clicked.connect(self.load_workflow)
        self.load_btn.setEnabled(False)
        button_layout.addWidget(self.load_btn)
        
        main_layout.addLayout(button_layout)
        
        main_layout.addSpacing(12)
        
        # Search
        search_layout = QtWidgets.QHBoxLayout()
        search_label = QtWidgets.QLabel("Search")
        search_label.setStyleSheet(f"color: {LP_TEXT_DIM};")
        self.search_input = QtWidgets.QLineEdit()
        self.search_input.textChanged.connect(self.filter_table)
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        main_layout.addLayout(search_layout)
        
        main_layout.addSpacing(20)
        
        # Description section
        desc_label = QtWidgets.QLabel("Workflow Description")
        desc_label.setObjectName("section")
        main_layout.addWidget(desc_label)
        
        self.description_text = QtWidgets.QTextEdit()
        self.description_text.setReadOnly(True)
        self.description_text.setMaximumHeight(150)
        main_layout.addWidget(self.description_text)
        
        main_layout.addSpacing(20)
        
        # Done button
        done_layout = QtWidgets.QHBoxLayout()
        done_layout.addStretch()
        done_btn = QtWidgets.QPushButton("Done")
        done_btn.clicked.connect(self.close)
        done_layout.addWidget(done_btn)
        main_layout.addLayout(done_layout)
    
    def populate_table(self):
        """Remplit la table"""
        self.table.setRowCount(0)
        favorites = self.config.get('favorite_workflows', [])
        
        for workflow_name, workflow_path in self.workflows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # Name
            name_item = QtWidgets.QTableWidgetItem(workflow_name)
            name_item.setData(QtCore.Qt.UserRole, (workflow_name, workflow_path))
            if workflow_name in favorites:
                font = name_item.font()
                font.setBold(True)
                name_item.setFont(font)
            self.table.setItem(row, 0, name_item)
            
            # Format
            try:
                _, is_api = load_workflow_json(workflow_path)
                format_str = "API (Auto)" if is_api else "Normal (Manual)"
            except:
                format_str = "Unknown"
            format_item = QtWidgets.QTableWidgetItem(format_str)
            self.table.setItem(row, 1, format_item)
            
            # Modified
            try:
                import datetime
                mtime = os.path.getmtime(workflow_path)
                modified = datetime.datetime.fromtimestamp(mtime).strftime("%Y.%m.%d")
            except:
                modified = "Unknown"
            modified_item = QtWidgets.QTableWidgetItem(modified)
            self.table.setItem(row, 2, modified_item)
            
            # Favorite indicator
            fav_item = QtWidgets.QTableWidgetItem("★" if workflow_name in favorites else "")
            fav_item.setTextAlignment(QtCore.Qt.AlignCenter)
            self.table.setItem(row, 3, fav_item)
    
    def filter_table(self, text):
        """Filtre la table"""
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            if text.lower() in name_item.text().lower():
                self.table.setRowHidden(row, False)
            else:
                self.table.setRowHidden(row, True)
    
    def on_selection_changed(self):
        """Selection changée"""
        selected = self.table.selectedItems()
        if not selected:
            self.load_btn.setEnabled(False)
            self.favorite_btn.setEnabled(False)
            self.description_text.clear()
            self.selected_workflow = None
            return
        
        name_item = self.table.item(selected[0].row(), 0)
        workflow_name, workflow_path = name_item.data(QtCore.Qt.UserRole)
        self.selected_workflow = (workflow_name, workflow_path)
        
        self.load_btn.setEnabled(True)
        self.favorite_btn.setEnabled(True)
        
        # Description
        desc = f"Workflow: {workflow_name}\n"
        desc += f"Path: {workflow_path}\n\n"
        desc += "ComfyUI workflow for AI-powered image processing."
        self.description_text.setPlainText(desc)
    
    def toggle_favorite(self):
        """Toggle favori"""
        if not self.selected_workflow:
            return
        
        workflow_name, _ = self.selected_workflow
        favorites = self.config.get('favorite_workflows', [])
        
        if workflow_name in favorites:
            favorites.remove(workflow_name)
        else:
            favorites.append(workflow_name)
        
        self.config['favorite_workflows'] = favorites
        save_config(self.config)
        
        # Reload global config
        global CONFIG
        CONFIG = load_config()
        
        # Refresh table
        self.populate_table()
    
    def refresh_workflows(self):
        """Refresh workflows"""
        self.workflows = get_available_workflows()
        self.populate_table()
        log("Workflows refreshed")
    
    def load_workflow(self):
        """Load workflow"""
        if not self.selected_workflow:
            return
        
        workflow_name, workflow_path = self.selected_workflow
        
        if self.selection:
            workflow, is_api = load_workflow_json(workflow_path)
            mode = "auto" if is_api else "manual"
            self.close()
            export_and_load_workflow(self.selection, workflow_name, workflow_path, mode=mode)
        else:
            self.accept()


def show_workflow_manager(selection=None):
    """Affiche le gestionnaire de workflows"""
    dialog = WorkflowManagerDialog(selection=selection)
    result = dialog.exec_()
    
    if not selection and result == QtWidgets.QDialog.Accepted and dialog.selected_workflow:
        return dialog.selected_workflow
    
    return None, None


def get_available_workflows():
    """
    Scanne le dossier workflows et retourne la liste des workflows disponibles
    
    Returns:
        list: Liste de tuples (nom_affichage, chemin_fichier)
    """
    workflows = []
    
    if not os.path.exists(WORKFLOWS_DIR):
        os.makedirs(WORKFLOWS_DIR)
        log(f"Dossier workflows cree: {WORKFLOWS_DIR}")
        return workflows
    
    # Scanner tous les fichiers JSON
    for filename in os.listdir(WORKFLOWS_DIR):
        if filename.endswith('.json'):
            workflow_path = os.path.join(WORKFLOWS_DIR, filename)
            
            # Nom d'affichage = nom du fichier sans extension
            display_name = filename.replace('.json', '')
            
            workflows.append((display_name, workflow_path))
    
    workflows.sort()  # Tri alphabetique
    return workflows


def load_workflow_json(workflow_path):
    """
    Charge un workflow JSON et detecte automatiquement le format
    
    Returns:
        tuple: (workflow_dict, is_api_format)
    """
    try:
        with open(workflow_path, 'r') as f:
            workflow = json.load(f)
        
        # Detecter le format
        # Format API: structure plate avec des IDs numeriques comme cles
        # Format normal: contient "nodes", "links", "groups", etc.
        
        is_api_format = False
        
        if isinstance(workflow, dict):
            # Si on trouve "nodes" c'est le format normal
            if "nodes" in workflow:
                log("Format detecte: Normal (interface)")
                is_api_format = False
            else:
                # Sinon c'est probablement le format API
                log("Format detecte: API")
                is_api_format = True
        
        return workflow, is_api_format
        
    except Exception as e:
        log(f"Erreur lors du chargement du workflow: {e}")
        return None, False


def convert_normal_to_api_format(workflow):
    """
    Convertit un workflow format normal en format API
    
    Returns:
        dict: Workflow au format API
    """
    log("Conversion du workflow normal vers format API...")
    
    api_workflow = {}
    
    if "nodes" not in workflow:
        log("ERREUR: Format de workflow non reconnu")
        return None
    
    # Parcourir tous les nodes
    for node in workflow["nodes"]:
        node_id = str(node["id"])
        
        # Creer l'entree API pour ce node
        api_workflow[node_id] = {
            "class_type": node["type"],
            "inputs": {}
        }
        
        # Copier les widgets (inputs) du node
        if "widgets_values" in node and node["widgets_values"]:
            # Les widgets sont les valeurs des inputs
            # On doit mapper les widgets aux noms d'inputs
            # C'est complexe car ca depend du type de node
            
            # Pour LoadImage specifiquement
            if node["type"] == "LoadImage" and len(node["widgets_values"]) > 0:
                api_workflow[node_id]["inputs"]["image"] = node["widgets_values"][0]
    
    # Parcourir les links pour connecter les nodes
    if "links" in workflow:
        for link in workflow["links"]:
            # link format: [id, source_node, source_slot, target_node, target_slot, type]
            if len(link) >= 5:
                target_node = str(link[3])
                target_slot = link[4]
                source_node = str(link[1])
                source_slot = link[2]
                
                # Ajouter la connexion
                if target_node in api_workflow:
                    # Le nom du slot depend du type de node - on utilise l'index
                    slot_name = f"input_{target_slot}"
                    api_workflow[target_node]["inputs"][slot_name] = [source_node, source_slot]
    
    log(f"Workflow converti: {len(api_workflow)} nodes")
    return api_workflow


def inject_image_path_in_workflow(workflow, image_path, is_api_format):
    """
    Injecte le chemin de l'image dans le workflow
    """
    # Si c'est un dossier, prendre le premier fichier
    if os.path.isdir(image_path):
        files = sorted([f for f in os.listdir(image_path) if f.endswith('.png')])
        if files:
            folder_name = os.path.basename(image_path)
            comfy_path = f"{folder_name}/{files[0]}"
        else:
            log("ERREUR: Aucun fichier PNG trouve dans le dossier")
            return workflow
    else:
        comfy_path = os.path.basename(image_path)
    
    log(f"Injection de l'image dans le workflow: {comfy_path}")
    
    modified = False
    
    if is_api_format:
        # Format API
        for node_id, node_data in workflow.items():
            if isinstance(node_data, dict):
                if node_data.get('class_type') == 'LoadImage':
                    if 'inputs' in node_data:
                        node_data['inputs']['image'] = comfy_path
                        log(f"Node LoadImage trouve (ID: {node_id}) - image injectee")
                        modified = True
    else:
        # Format normal
        if "nodes" in workflow:
            for node in workflow["nodes"]:
                if node.get("type") == "LoadImage":
                    if "widgets_values" not in node:
                        node["widgets_values"] = []
                    
                    # Le premier widget est generalement le nom de l'image
                    if len(node["widgets_values"]) > 0:
                        node["widgets_values"][0] = comfy_path
                    else:
                        node["widgets_values"].append(comfy_path)
                    
                    log(f"Node LoadImage trouve (ID: {node['id']}) - image injectee")
                    modified = True
    
    if not modified:
        log("ATTENTION: Aucun node LoadImage trouve dans le workflow")
        log("Le workflow doit contenir au moins un node 'LoadImage'")
    
    return workflow


def watch_flame_notification_and_import(workflow_name, clip_name, timeout=300):
    """
    Surveille le fichier de notification et importe automatiquement dans Flame
    
    Args:
        workflow_name: Nom du workflow execute
        clip_name: Nom du clip original
        timeout: Temps max d'attente en secondes (5 min par defaut)
        
    Returns:
        bool: True si import reussi
    """
    import flame
    
    notification_file = "/tmp/flame_comfy_notification.json"
    
    log(f"\nAttente du resultat ComfyUI...")
    log(f"Surveillance du fichier: {notification_file}")
    log(f"Timeout: {timeout} secondes")
    
    # Supprimer l'ancien fichier de notification s'il existe
    if os.path.exists(notification_file):
        os.remove(notification_file)
        log("Ancien fichier de notification supprime")
    
    start_time = time.time()
    last_mtime = 0
    
    while time.time() - start_time < timeout:
        # Verifier si le fichier existe
        if os.path.exists(notification_file):
            # Verifier si le fichier a ete modifie
            current_mtime = os.path.getmtime(notification_file)
            
            if current_mtime > last_mtime:
                last_mtime = current_mtime
                
                # Attendre un peu pour s'assurer que le fichier est complet
                time.sleep(1)
                
                try:
                    # Lire le fichier de notification
                    with open(notification_file, 'r') as f:
                        notification = json.load(f)
                    
                    # Verifier que c'est pret
                    if notification.get('status') == 'ready':
                        files = notification.get('files', [])
                        
                        if not files:
                            log("ERREUR: Aucun fichier dans la notification")
                            continue
                        
                        log(f"Notification recue! {len(files)} fichier(s)")
                        
                        # Determiner quoi importer
                        if len(files) == 1:
                            import_path = files[0]
                            log(f"Image unique: {import_path}")
                        else:
                            # Plusieurs fichiers - importer le dossier
                            import_path = os.path.dirname(files[0])
                            log(f"Sequence: {len(files)} fichiers dans {import_path}")
                        
                        # Verifier que le fichier existe
                        if not os.path.exists(import_path):
                            log(f"ERREUR: Fichier introuvable: {import_path}")
                            continue
                        
                        # Importer dans Flame
                        log(f"Import dans Flame...")
                        
                        try:
                            # Obtenir ou creer une Library "ComfyUI"
                            workspace = flame.project.current_project.current_workspace
                            
                            comfy_library = None
                            
                            # Chercher si la library "ComfyUI" existe deja
                            for library in workspace.libraries:
                                if library.name == "ComfyUI":
                                    comfy_library = library
                                    log("Library 'ComfyUI' trouvee")
                                    break
                            
                            # Si elle n'existe pas, la creer
                            if not comfy_library:
                                log("Creation de la library 'ComfyUI'...")
                                comfy_library = workspace.create_library("ComfyUI")
                                log("Library 'ComfyUI' creee!")
                            
                            # Obtenir ou creer un folder dans la library pour ce workflow
                            workflow_folder = None
                            
                            for folder in comfy_library.folders:
                                if folder.name == workflow_name:
                                    workflow_folder = folder
                                    break
                            
                            if not workflow_folder:
                                log(f"Creation du folder '{workflow_name}'...")
                                workflow_folder = comfy_library.create_folder(workflow_name)
                            
                            log(f"Import vers: Library ComfyUI / {workflow_name}")
                            
                            # Importer avec flame.import_clips()
                            imported = flame.import_clips(import_path, workflow_folder)
                            
                            if imported:
                                log(f"Import reussi! Clip importe dans Library ComfyUI/{workflow_name}")
                                
                                # Renommer le clip
                                if isinstance(imported, list) and len(imported) > 0:
                                    clip = imported[0]
                                else:
                                    clip = imported
                                
                                new_name = f"{clip_name}_result"
                                
                                if hasattr(clip, 'name'):
                                    if hasattr(clip.name, 'set_value'):
                                        clip.name.set_value(new_name)
                                    else:
                                        clip.name = new_name
                                
                                log(f"Clip renomme: {new_name}")
                                
                                flame.messages.show_in_console(
                                    f"Resultat dans Library ComfyUI/{workflow_name}",
                                    duration=5
                                )
                                
                                # Nettoyer le fichier de notification
                                os.remove(notification_file)
                                
                                return True
                            else:
                                log("ERREUR: import_clips a retourne None")
                                
                        except Exception as e:
                            log(f"ERREUR lors de l'import Flame: {e}")
                            import traceback
                            traceback.print_exc()
                            
                            flame.messages.show_in_console(
                                "Erreur import - voir console",
                                duration=5
                            )
                            return False
                
                except json.JSONDecodeError as e:
                    log(f"Erreur lecture notification (fichier incomplet?): {e}")
                    # Continuer a attendre
                
                except Exception as e:
                    log(f"Erreur traitement notification: {e}")
                    import traceback
                    traceback.print_exc()
        
        time.sleep(1)
    
    log(f"Timeout: aucune notification recue apres {timeout}s")
    log("Verifiez que votre workflow ComfyUI contient un node 'Send to Flame'")
    
    flame.messages.show_in_console(
        "Timeout - ajoutez node 'Send to Flame' au workflow",
        duration=7
    )
    
    return False


def load_workflow_in_comfyui_interface(workflow_path, workflow_name, clip_folder_name):
    """
    Prepare le workflow pour le mode manuel en injectant le chemin exact
    ET charge automatiquement dans ComfyUI via JavaScript injection
    
    Args:
        workflow_path: Chemin vers le fichier workflow .json
        workflow_name: Nom du workflow pour les logs
        clip_folder_name: Nom du dossier contenant les images exportees
        
    Returns:
        str: Nom du fichier workflow ou None si erreur
    """
    try:
        # Lire le workflow original
        with open(workflow_path, 'r') as f:
            workflow = json.load(f)
        
        # Injecter le dossier specifique dans les nodes FlameLoad
        if 'nodes' in workflow:
            # Format normal (interface)
            for node in workflow.get('nodes', []):
                if node.get('type') == 'FlameLoad':
                    # Desactiver auto_load_latest et forcer le dossier manuel
                    if 'widgets_values' in node:
                        # widgets_values = [auto_load_latest, manual_folder, start_frame, max_frames]
                        node['widgets_values'][0] = False  # Desactiver auto
                        node['widgets_values'][1] = clip_folder_name  # Forcer ce dossier
                        log(f"FlameLoad configure pour charger: {clip_folder_name}")
        
        # Dossier temp dans ComfyUI user workflows (accessible via SSHFS)
        # Dossier temp dans flame_comfy_workflows/temp/
        current_config = load_config()
        temp_dir = os.path.join(current_config['workflows_dir'], 'temp')
        
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
            log(f"Dossier temp cree: {temp_dir}")
        
        # Nom du fichier temporaire
        temp_name = f"{clip_folder_name}.json"
        temp_path = os.path.join(temp_dir, temp_name)
        
        # Sauvegarder le workflow modifie
        with open(temp_path, 'w') as f:
            json.dump(workflow, f, indent=2)
        
        log(f"Workflow temp sauvegarde: flame_comfy_workflows/temp/{temp_name}")
        log(f"Accessible dans ComfyUI: Load > flame_comfy_workflows/temp/")
        
        # SOLUTION DEFINITIVE: Injecter JavaScript pour charger le workflow
        try:
            import subprocess
            import time
            
            # Construire l'URL attendue a partir de la config
            comfy_host = CONFIG['comfy_url'].replace('http://', '').replace('https://', '')
            comfy_search_url = f"{comfy_host}:{CONFIG['comfy_port']}"
            log(f"Recherche onglet Safari avec URL contenant: {comfy_search_url}")
            
            # Echapper le JSON pour JavaScript
            workflow_json_escaped = json.dumps(workflow).replace('\\', '\\\\').replace('"', '\\"')
            
            # Attendre que Safari ait vraiment charge ComfyUI (boucle avec timeout 30s)
            log("Attente du chargement de ComfyUI dans Safari...")
            max_attempts = 15  # 15 tentatives x 2 secondes = 30 secondes max
            success = False
            
            for attempt in range(max_attempts):
                time.sleep(2)  # Attendre 2 secondes entre chaque tentative
                
                # Etape 1 : verifier si l'onglet existe
                tab_check_script = f'''
tell application "Safari"
    repeat with w in windows
        repeat with t in tabs of w
            if URL of t contains "{comfy_search_url}" then
                return "TAB_FOUND"
            end if
        end repeat
    end repeat
    return "NO_TAB"
end tell
'''
                tab_result = subprocess.run(
                    ['osascript', '-e', tab_check_script],
                    capture_output=True, text=True, timeout=5
                )
                tab_status = tab_result.stdout.strip()
                
                if tab_status != "TAB_FOUND":
                    log(f"⏳ Tentative {attempt + 1}/{max_attempts}: Onglet Safari pas encore ouvert...")
                    continue
                
                # Etape 2 : onglet trouve, verifier si app ComfyUI est prete
                js_check_script = f'''
tell application "Safari"
    repeat with w in windows
        repeat with t in tabs of w
            if URL of t contains "{comfy_search_url}" then
                try
                    set result to do JavaScript "typeof app !== 'undefined' && typeof app.loadGraphData === 'function' ? 'READY' : 'NOT_READY'" in t
                    return result
                on error errMsg
                    return "JS_BLOCKED: " & errMsg
                end try
            end if
        end repeat
    end repeat
    return "NO_TAB"
end tell
'''
                js_result = subprocess.run(
                    ['osascript', '-e', js_check_script],
                    capture_output=True, text=True, timeout=5
                )
                status = js_result.stdout.strip()
                
                if status == "READY":
                    log(f"✅ ComfyUI pret (apres {(attempt + 1) * 2} secondes)")
                    success = True
                    break
                elif status == "NOT_READY":
                    log(f"⏳ Tentative {attempt + 1}/{max_attempts}: ComfyUI charge mais app pas pret...")
                elif status.startswith("JS_BLOCKED"):
                    log(f"⚠️  JavaScript bloque par Safari: activez Develop > Allow JavaScript from Apple Events")
                    log(f"   Le workflow est disponible manuellement dans ComfyUI > Load")
                    success = False
                    break
                else:
                    log(f"⏳ Tentative {attempt + 1}/{max_attempts}: Status inconnu: {status}")
            
            if not success:
                log("❌ Timeout: ComfyUI n'est pas pret apres 30 secondes")
                log(f"Workflow disponible dans ComfyUI > Load > flame_comfy_workflows/temp/{temp_name}")
                return temp_name
            
            # Maintenant injecter le workflow
            # AppleScript pour executer JavaScript dans Safari
            applescript = f'''
tell application "Safari"
    set found to false
    repeat with w in windows
        repeat with t in tabs of w
            if URL of t contains "{comfy_search_url}" then
                set current tab of w to t
                set index of w to 1
                do JavaScript "(function() {{ if (typeof app !== 'undefined' && app.loadGraphData) {{ app.loadGraphData({workflow_json_escaped}); return 'SUCCESS'; }} else {{ return 'APP_NOT_READY'; }} }})();" in t
                set found to true
                exit repeat
            end if
        end repeat
        if found then exit repeat
    end repeat
end tell
'''
            
            # Executer AppleScript
            result = subprocess.run(
                ['osascript', '-e', applescript],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                output = result.stdout.strip()
                if "SUCCESS" in output:
                    log("✅ Workflow charge automatiquement dans ComfyUI!")
                elif "APP_NOT_READY" in output:
                    log("⚠️ ComfyUI pas encore pret apres verification (bizarre!)")
                else:
                    log(f"Reponse AppleScript: {output}")
            else:
                log(f"❌ Chargement automatique echoue: {result.stderr}")
                log(f"Workflow disponible dans ComfyUI > Load > flame_comfy_workflows/temp/{temp_name}")
            
        except Exception as e:
            log(f"❌ Chargement automatique impossible: {e}")
            import traceback
            traceback.print_exc()
            log(f"Workflow disponible dans ComfyUI > Load > flame_comfy_workflows/temp/{temp_name}")
        
        return temp_name
            
    except Exception as e:
        log(f"Erreur preparation workflow: {e}")
        import traceback
        traceback.print_exc()
        return None


def send_workflow_to_comfyui(workflow, workflow_name):
    """
    Sauvegarde le workflow et l'execute automatiquement dans ComfyUI
    
    Returns:
        bool: True si succès
    """
    import urllib.request
    import urllib.error
    import webbrowser
    import shutil
    
    current_config = load_config()
    current_url = f"{current_config['comfy_url']}:{current_config['comfy_port']}"
    comfy_base = current_config['comfy_input_dir'].rsplit('/input', 1)[0]
    
    try:
        # Chemin du dossier workflows de ComfyUI (dynamique)
        current_cfg = load_config()
        comfy_temp_dir = os.path.join(current_cfg['workflows_dir'], 'temp')
        
        # Creer le dossier s'il n'existe pas
        if not os.path.exists(comfy_temp_dir):
            os.makedirs(comfy_temp_dir)
            log(f"Dossier temp cree: {comfy_temp_dir}")
        
        # Nom du workflow temporaire
        temp_workflow_name = workflow_name
        workflow_file = os.path.join(comfy_temp_dir, f"{temp_workflow_name}.json")
        
        # Sauvegarder le workflow
        log(f"Sauvegarde du workflow: {workflow_file}")
        with open(workflow_file, 'w') as f:
            json.dump(workflow, f, indent=2)
        
        log("Workflow sauvegarde!")
        
        # Executer le workflow via l'API
        log("Execution du workflow dans ComfyUI...")
        
        payload = json.dumps({"prompt": workflow}).encode('utf-8')
        req = urllib.request.Request(
            f"{current_url}/prompt",
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
        
        prompt_id = result.get('prompt_id', 'N/A')
        log(f"Workflow execute! Prompt ID: {prompt_id}")
        webbrowser.open(current_url)
        log("ComfyUI ouvert - consultez la Queue pour voir la progression")
        return True
            
    except Exception as e:
        log(f"Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False



    """
    Surveille le dossier output de ComfyUI et importe automatiquement les nouveaux fichiers dans Flame
    
    Args:
        workflow_name: Nom du workflow execute
        clip_name: Nom du clip original
        timeout: Temps max d'attente en secondes (5 min par defaut)
        
    Returns:
        bool: True si import reussi
    """
    import flame
    import glob
    
    log(f"\nSurveillance du dossier output de ComfyUI...")
    log(f"Timeout: {timeout} secondes")
    
    # Lister les fichiers existants avant
    existing_files = set(glob.glob(os.path.join(COMFY_OUTPUT_DIR, "**/*"), recursive=True))
    
    start_time = time.time()
    last_file_count = len(existing_files)
    stable_count = 0
    
    while time.time() - start_time < timeout:
        # Lister les fichiers actuels
        current_files = set(glob.glob(os.path.join(COMFY_OUTPUT_DIR, "**/*"), recursive=True))
        
        # Nouveaux fichiers
        new_files = current_files - existing_files
        
        if new_files:
            # Filtrer pour ne garder que les images
            image_files = [f for f in new_files if f.lower().endswith(('.png', '.jpg', '.jpeg', '.exr', '.tif', '.tiff'))]
            
            if image_files:
                # Attendre que le nombre de fichiers se stabilise (export termine)
                current_count = len(current_files)
                
                if current_count == last_file_count:
                    stable_count += 1
                else:
                    stable_count = 0
                    last_file_count = current_count
                
                # Si stable pendant 3 secondes, c'est probablement fini
                if stable_count >= 3:
                    log(f"Export ComfyUI termine! {len(image_files)} nouveau(x) fichier(s)")
                    
                    # Trier par date de modification (le plus recent)
                    image_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
                    
                    # Prendre le fichier le plus recent (ou tous si c'est une sequence)
                    file_to_import = image_files[0]
                    
                    # Si c'est dans un dossier, c'est peut-etre une sequence
                    parent_dir = os.path.dirname(file_to_import)
                    files_in_dir = [f for f in image_files if os.path.dirname(f) == parent_dir]
                    
                    if len(files_in_dir) > 1:
                        # Sequence
                        log(f"Sequence detectee: {len(files_in_dir)} fichiers")
                        import_path = parent_dir
                    else:
                        # Image unique
                        import_path = file_to_import
                    
                    # Importer dans Flame
                    log(f"Import dans Flame: {import_path}")
                    
                    try:
                        # Obtenir le desktop actuel
                        desktop = flame.project.current_project.current_workspace.desktop
                        
                        # Importer le media
                        imported_clip = flame.import_clip(import_path)
                        
                        if imported_clip:
                            # Renommer avec un suffixe
                            new_name = f"{clip_name}_comfy_{workflow_name}"
                            imported_clip.name = new_name
                            
                            log(f"Import reussi: {new_name}")
                            
                            flame.messages.show_in_console(
                                f"Resultat importe: {new_name}",
                                duration=5
                            )
                            
                            return True
                        else:
                            log("ERREUR: Import a echoue")
                            
                    except Exception as e:
                        log(f"ERREUR lors de l'import: {e}")
                        import traceback
                        traceback.print_exc()
                        
                        flame.messages.show_in_console(
                            "Erreur import - fichier dans output",
                            duration=5
                        )
                        return False
        
        time.sleep(1)
    
    log(f"Timeout: aucun nouveau fichier detecte apres {timeout}s")
    log("Le resultat peut etre importe manuellement depuis:")
    log(f"   {COMFY_OUTPUT_DIR}")
    
    flame.messages.show_in_console(
        "Timeout - verifiez ComfyUI output",
        duration=5
    )
    
    return False
    """
    Sauvegarde le workflow et l'execute automatiquement dans ComfyUI
    
    Returns:
        bool: True si succès
    """
    import urllib.request
    import urllib.error
    import webbrowser
    import shutil
    
    current_config = load_config()
    current_url = f"{current_config['comfy_url']}:{current_config['comfy_port']}"
    comfy_base = os.path.dirname(current_config['comfy_input_dir'].rstrip('/').rsplit('/input', 1)[0] + '/input')
    comfy_base = comfy_base.rsplit('/input', 1)[0]
    
    try:
        # Chemin du dossier workflows de ComfyUI (dynamique)
        current_cfg = load_config()
        comfy_temp_dir = os.path.join(current_cfg['workflows_dir'], 'temp')
        
        # Creer le dossier s'il n'existe pas
        if not os.path.exists(comfy_temp_dir):
            os.makedirs(comfy_temp_dir)
            log(f"Dossier temp cree: {comfy_temp_dir}")
        
        # Nom du workflow temporaire
        temp_workflow_name = workflow_name
        workflow_file = os.path.join(comfy_temp_dir, f"{temp_workflow_name}.json")
        
        # Sauvegarder le workflow
        log(f"Sauvegarde du workflow: {workflow_file}")
        with open(workflow_file, 'w') as f:
            json.dump(workflow, f, indent=2)
        
        log("Workflow sauvegarde!")
        
        # Executer le workflow via l'API
        log("Execution du workflow dans ComfyUI...")
        
        payload = json.dumps({"prompt": workflow}).encode('utf-8')
        req = urllib.request.Request(
            f"{current_url}/prompt",
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
        
        if result:
            prompt_id = result.get('prompt_id', 'N/A')
            log(f"Workflow execute! Prompt ID: {prompt_id}")
            webbrowser.open(current_url)
            log("ComfyUI ouvert - consultez la Queue pour voir la progression")
            return True
        else:
            log("Erreur execution workflow")
            return False
            
    except Exception as e:
        log(f"Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False


def get_clip_from_item(item):
    """Extrait un PyClip depuis differents types d'objets Flame"""
    import flame
    
    if isinstance(item, (flame.PyClip, flame.PySequence)):
        return item
    
    if isinstance(item, flame.PyClipNode):
        for attr in ['clip', 'source', 'media', 'sequence', 'input']:
            if hasattr(item, attr):
                val = getattr(item, attr)
                if isinstance(val, (flame.PyClip, flame.PySequence)):
                    return val
    
    return None


def export_clip_to_png(clip, preset_path, export_folder):
    """Exporte un clip en sequence PNG via flame.PyExporter"""
    import flame
    
    clip_name = sanitize_filename(clip.name.get_value())
    sequence_dir = os.path.join(export_folder, clip_name)
    
    log(f"Export du clip: {clip_name}")
    
    if not os.path.exists(sequence_dir):
        os.makedirs(sequence_dir)
    
    if not os.path.exists(preset_path):
        log(f"ERREUR: Preset non trouve a: {preset_path}")
        return None
    
    exporter = flame.PyExporter()
    exporter.foreground = True
    
    try:
        exporter.export(clip, preset_path, sequence_dir)
        log("Export lance")
        return sequence_dir
    except Exception as e:
        log(f"Erreur durant l'export: {e}")
        return None


def wait_for_sequence(sequence_dir, timeout=FILE_WAIT_TIMEOUT):
    """Attend que les fichiers PNG soient crees"""
    log(f"Attente des fichiers PNG...")
    
    start = time.time()
    
    while time.time() - start < timeout:
        if os.path.exists(sequence_dir):
            files = os.listdir(sequence_dir)
            png_files = [f for f in files if f.lower().endswith('.png')]
            
            if png_files:
                png_files.sort()
                first_frame = os.path.join(sequence_dir, png_files[0])
                
                if os.path.getsize(first_frame) > 0:
                    log(f"Export termine: {len(png_files)} fichiers")
                    time.sleep(2)
                    return sequence_dir
        
        time.sleep(1)
    
    log(f"Timeout: aucun fichier PNG cree")
    return None


def copy_to_comfyui(sequence_dir):
    """Copie la sequence vers le dossier input de ComfyUI avec verification"""
    import shutil
    import time
    import glob as glob_module
    
    folder_name = os.path.basename(sequence_dir)
    comfy_dest = os.path.join(COMFY_INPUT_DIR, folder_name)
    
    # Detecter si on exporte deja directement dans input (pas besoin de copier)
    if os.path.abspath(sequence_dir) == os.path.abspath(comfy_dest):
        log(f"Export direct dans ComfyUI input - pas de copie necessaire")
        png_count = len([f for f in os.listdir(sequence_dir) if f.lower().endswith('.png')])
        log(f"Pret: {png_count} fichiers")
        return sequence_dir
    
    log(f"Copie vers ComfyUI...")
    
    # Attendre que les fichiers soient stables (completement ecrits)
    png_files = glob_module.glob(os.path.join(sequence_dir, "*.png"))
    
    if png_files:
        log(f"Verification que {len(png_files)} fichiers PNG sont complets...")
        max_wait = 10  # 10 secondes max
        stable = False
        
        for attempt in range(max_wait):
            all_stable = True
            
            for png_file in png_files:
                # Verifier que le fichier existe et a une taille > 0
                if not os.path.exists(png_file):
                    all_stable = False
                    break
                    
                size1 = os.path.getsize(png_file)
                if size1 == 0:
                    all_stable = False
                    break
                
                # Attendre 0.5s et verifier que la taille n'a pas change
                time.sleep(0.5)
                
                if not os.path.exists(png_file):
                    all_stable = False
                    break
                    
                size2 = os.path.getsize(png_file)
                if size1 != size2:
                    all_stable = False
                    break
                
                # Verifier l'en-tete PNG (premiers 8 bytes)
                try:
                    with open(png_file, 'rb') as f:
                        header = f.read(8)
                        # PNG header: 89 50 4E 47 0D 0A 1A 0A
                        if header != b'\x89PNG\r\n\x1a\n':
                            log(f"Warning: {os.path.basename(png_file)} - en-tete PNG invalide")
                            all_stable = False
                            break
                except:
                    all_stable = False
                    break
            
            if all_stable:
                stable = True
                log(f"✓ Tous les fichiers sont stables et valides")
                break
            else:
                if attempt < max_wait - 1:
                    log(f"  Attente stabilisation... ({attempt + 1}/{max_wait})")
                    time.sleep(0.5)
        
        if not stable:
            log(f"Warning: Les fichiers peuvent ne pas etre completement ecrits")
    
    # Determiner le mode de connexion
    connection_mode = CONFIG.get('connection_mode', 'local')
    
    # MODE 1: LOCAL - Export direct, pas de copie
    if connection_mode == 'local':
        log(f"Mode local: fichiers deja dans le bon emplacement")
        png_count = len([f for f in os.listdir(sequence_dir) if f.lower().endswith('.png')])
        log(f"Pret: {png_count} fichiers")
        return sequence_dir
    
    # MODE 2: REMOTE SSH - Copie via SCP
    elif connection_mode == 'remote_ssh':
        import subprocess
        
        ssh_host = CONFIG.get('remote_ssh_host', '')
        remote_path = CONFIG.get('remote_path', '')
        
        if not ssh_host or not remote_path:
            log("ERREUR: Mode SSH actif mais host ou path non configure")
            return None
        
        log(f"Mode SSH: copie via SCP vers {ssh_host}:{remote_path}")
        
        try:
            # Copier le dossier via SCP
            cmd = [
                'scp', '-r', '-q',
                sequence_dir,
                f"{ssh_host}:{remote_path}/"
            ]
            
            log(f"Execution: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                png_count = len([f for f in os.listdir(sequence_dir) if f.lower().endswith('.png')])
                log(f"✓ Copie SCP terminee: {png_count} fichiers")
                return sequence_dir  # Retourner le chemin local
            else:
                log(f"ERREUR SCP: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            log("ERREUR: Timeout SCP (>60s)")
            return None
        except Exception as e:
            log(f"ERREUR SCP: {e}")
            return None
    
    # MODE 3: NETWORK SHARE - Export direct sur partage monte
    elif connection_mode == 'network_share':
        log(f"Mode partage reseau: fichiers deja dans le bon emplacement")
        png_count = len([f for f in os.listdir(sequence_dir) if f.lower().endswith('.png')])
        log(f"Pret: {png_count} fichiers")
        return sequence_dir
    
    # Fallback: mode inconnu
    else:
        log(f"ERREUR: Mode de connexion inconnu: {connection_mode}")
        return None


def export_and_load_workflow(selection, workflow_name, workflow_path, mode="auto"):
    """
    Fonction principale: exporte le clip et charge le workflow dans ComfyUI
    
    Args:
        selection: Clips selectionnes dans Flame
        workflow_name: Nom du workflow (pour affichage)
        workflow_path: Chemin vers le fichier JSON du workflow
        mode: "auto" = execution immediate, "manual" = ouverture pour review
    """
    import flame
    
    log("="*70)
    log(f"EXPORT VERS COMFYUI - WORKFLOW: {workflow_name}")
    log(f"Mode: {mode.upper()}")
    log("="*70)
    
    # Verifier preset
    if not os.path.exists(PRESET_PATH):
        log("ERREUR: Preset PNG non trouve!")
        flame.messages.show_in_console("Preset PNG manquant", duration=5)  # Toujours afficher les erreurs
        return
    
    # Verifier ComfyUI — relire la config pour avoir l'URL a jour
    current_config = load_config()
    current_url = f"{current_config['comfy_url']}:{current_config['comfy_port']}"
    try:
        import urllib.request
        response = urllib.request.urlopen(f"{current_url}/system_stats", timeout=5)
        if response.status != 200:
            log("ComfyUI non accessible")
            flame.messages.show_in_console("ComfyUI non accessible", duration=5)
            return
    except Exception as e:
        log(f"ComfyUI non accessible sur {current_url}: {e}")
        flame.messages.show_in_console(f"ComfyUI non accessible ({current_url})", duration=5)
        return
    
    # Charger le workflow
    log(f"\nChargement du workflow: {workflow_name}")
    workflow, is_api_format = load_workflow_json(workflow_path)
    
    if not workflow:
        log("ERREUR: Impossible de charger le workflow")
        flame.messages.show_in_console("Workflow invalide", duration=5)  # Toujours afficher les erreurs
        return
    
    # En mode manuel, on ne convertit PAS et on n'execute PAS
    # On laisse juste le workflow disponible pour que l'utilisateur le charge
    if mode == "manual":
        log("Mode manuel: pas de conversion necessaire")
        log("L'utilisateur chargera le workflow manuellement dans ComfyUI")
    else:
        # Mode auto: conversion si necessaire
        if not is_api_format:
            workflow = convert_normal_to_api_format(workflow)
            if not workflow:
                log("ERREUR: Impossible de convertir le workflow")
                flame.messages.show_in_console("Erreur conversion workflow", duration=5)
                return
    
    # Traiter le premier clip
    clip = get_clip_from_item(selection[0])
    
    if not clip:
        log("ERREUR: Aucun clip trouve")
        return
    
    log(f"\nTraitement de: {clip.name.get_value()}")
    
    # 1. Exporter
    sequence_dir = export_clip_to_png(clip, PRESET_PATH, COMFY_INPUT_DIR)
    
    if not sequence_dir:
        log("ERREUR: Export echoue")
        return
    
    # 2. Attendre fin export
    exported_dir = wait_for_sequence(sequence_dir)
    
    if not exported_dir:
        log("ERREUR: Timeout export")
        return
    
    # 3. Copier vers ComfyUI
    comfy_path = copy_to_comfyui(exported_dir)
    
    # 4. Preparer les informations pour l'injection
    clip_folder_name = os.path.basename(comfy_path)
    exported_files = sorted([f for f in os.listdir(comfy_path) if f.lower().endswith('.png')])
    
    if not exported_files:
        log("ERREUR: Aucun fichier PNG trouve apres copie")
        return
    
    first_file_relative = os.path.join(clip_folder_name, exported_files[0])
    
    # 5. Envoyer le workflow a ComfyUI (ou juste ouvrir en mode manuel)
    if mode == "auto":
        # Mode automatique: executer immediatement via API
        # Le workflow DOIT etre en format API pour ca
        if not is_api_format:
            log("ATTENTION: Le workflow n'est pas en format API")
            log("Pour le mode Auto, sauvegardez le workflow en format API dans ComfyUI")
            log("(Settings > Enable Dev Mode > Save API Format)")
            
            flame.messages.show_in_console(
                "Workflow doit etre en format API pour mode Auto",
                duration=7
            )
            return
        
        # Preparer et injecter l'image
        log(f"\nPreparation du workflow...")
        log(f"Injection de l'image dans le workflow: {first_file_relative}")
        workflow_with_image = inject_image_path(workflow, first_file_relative)
        
        result = send_workflow_to_comfyui(workflow_with_image, workflow_name)
        
        if result:
            log("\n" + "="*70)
            log("WORKFLOW ENVOYE!")
            log("="*70)
            log(f"Workflow: {workflow_name}")
            log("Le workflow s'execute dans ComfyUI")
            log("Attente du resultat pour import automatique...")
            log("="*70)
            
            # 6. Surveiller les notifications et importer automatiquement
            clip_name = clip.name.get_value()
            
            if CONFIG['auto_import']:
                import_success = watch_flame_notification_and_import(workflow_name, clip_name, timeout=CONFIG['timeout'])
                
                if import_success:
                    log("\n" + "="*70)
                    log("SUCCES COMPLET!")
                    log("="*70)
                    log("Le resultat a ete importe automatiquement dans Flame")
                    log("="*70)
                    
                    if CONFIG['show_notifications']:
                        flame.messages.show_in_console("Resultat importe!", duration=5)
                else:
                    log("\n" + "="*70)
                    log("WORKFLOW TERMINE")
                    log("="*70)
                    log("Le resultat peut etre dans le dossier output")
                    log(f"   {COMFY_OUTPUT_DIR}")
                    log("="*70)
            else:
                log(f"\nAuto-import desactive - le resultat reste dans {COMFY_OUTPUT_DIR}")
                if CONFIG['show_notifications']:
                    flame.messages.show_in_console("Workflow termine - import manuel requis", duration=5)
        else:
            log("\nERREUR: Echec envoi du workflow")
            flame.messages.show_in_console("Erreur - voir console", duration=5)
    
    else:
        # Mode manuel: preparer le workflow pour chargement manuel
        log("\n" + "="*70)
        log("MODE MANUEL")
        log("="*70)
        log("Les images sont exportees et pretes dans ComfyUI")
        log("")
        
        # Ouvrir ComfyUI dans le navigateur si demande
        if CONFIG['open_browser_manual']:
            import webbrowser
            webbrowser.open(COMFY_URL)
        
        # Preparer le workflow avec le chemin exact injecte EN ARRIERE-PLAN
        import threading
        def inject_workflow_async():
            workflow_filename = load_workflow_in_comfyui_interface(workflow_path, workflow_name, clip_folder_name)
            if not workflow_filename:
                log("ERREUR: Impossible de preparer le workflow")
        
        # Lancer dans un thread pour ne pas bloquer Flame
        thread = threading.Thread(target=inject_workflow_async, daemon=True)
        thread.start()
        
        log("=" * 70)
        log("MODE MANUEL")
        log("=" * 70)
        log("ComfyUI s'ouvre, le workflow va se charger automatiquement...")
        log("Le workflow est pre-configure pour VOS images")
        log("")
        log("Modifiez, testez, Queue Prompt, Send to Flame")
        log("=" * 70)
        
        if CONFIG['show_notifications']:
            flame.messages.show_in_console(
                "Workflow charge automatiquement dans ComfyUI!",
                duration=5
            )
        
        # NE PAS attendre en mode manuel - ca bloquerait Flame
        # L'utilisateur travaillera librement et le resultat arrivera via le watcher
        log("\nFlame reste disponible - travaillez librement dans ComfyUI!")
        log("Le resultat sera importe automatiquement via le watcher en arriere-plan")


def create_workflow_action(workflow_name, workflow_path):
    """
    Cree une action de menu pour un workflow
    Le mode (Auto/Manuel) est detecte automatiquement selon le format du workflow:
    - Format API -> Mode Auto (execution immediate)
    - Format Normal -> Mode Manuel (ouverture dans l'interface)
    
    Returns:
        dict: Action de menu
    """
    def execute_workflow(selection):
        # Charger le workflow pour detecter son format
        workflow, is_api_format = load_workflow_json(workflow_path)
        
        if workflow is None:
            log(f"ERREUR: Impossible de charger le workflow: {workflow_name}")
            return
        
        # Detecter automatiquement le mode selon le format
        mode = "auto" if is_api_format else "manual"
        log(f"Mode detecte pour '{workflow_name}': {mode.upper()} (format {'API' if is_api_format else 'Normal'})")
        
        export_and_load_workflow(selection, workflow_name, workflow_path, mode=mode)
    
    # Retourner une seule action
    return {
        'name': workflow_name,
        'execute': execute_workflow,
        'minimumVersion': '2026'
    }


def scope_clip(selection):
    """Determine si le menu doit etre visible"""
    import flame
    return any(isinstance(item, (flame.PyClip, flame.PySequence)) for item in selection)


def get_media_panel_custom_ui_actions():
    """Menu contextuel dans le Media Panel avec workflows favoris et gestionnaire"""
    global CONFIG
    CONFIG = load_config()
    
    # Recuperer la liste des workflows
    workflows = get_available_workflows()
    favorites = CONFIG.get('favorite_workflows', [])
    
    actions = []
    
    # Ajouter les workflows favoris en premier
    # Prefixe espace (ASCII 32) pour forcer l'ordre avant '---' (ASCII 45)
    if favorites and workflows:
        favorite_workflows = [(name, path) for name, path in workflows if name in favorites]
        for workflow_name, workflow_path in favorite_workflows:
            workflow_action = create_workflow_action(workflow_name, workflow_path)
            workflow_action['name'] = ' ' + workflow_name  # espace force le tri avant ---
            actions.append(workflow_action)
    
    # Separateur (--- est apres espace, avant les lettres)
    actions.append({
        'name': '---',
        'isVisible': lambda sel: True,
        'isEnabled': lambda sel: False
    })

    # Action "Workflows..." (W avant ~)
    def open_workflow_manager(selection):
        show_workflow_manager(selection=selection)
    
    actions.append({
        'name': 'Workflows...',
        'execute': open_workflow_manager,
        'minimumVersion': '2026'
    })

    # Action Settings — prefixe ~ (ASCII 126) pour etre tout en bas
    def open_settings(selection):
        show_settings_dialog()
    
    actions.append({
        'name': '~Settings...',
        'execute': open_settings,
        'minimumVersion': '2026'
    })
    
    return [{
        'name': 'ComfyUI',
        'actions': actions
    }]


def get_batch_custom_ui_actions():
    """Menu contextuel dans Batch"""
    return get_media_panel_custom_ui_actions()


def initialize():
    """Initialisation"""
    log("\n" + "="*70)
    log(f"ComfyUI Integration v{__version__} - CHARGE")
    log("="*70)
    log(f"   ComfyUI URL: {COMFY_URL}")
    log(f"   Input dir: {COMFY_INPUT_DIR}")
    log(f"   Output dir: {COMFY_OUTPUT_DIR}")
    log(f"   Workflows dir: {WORKFLOWS_DIR}")
    log(f"   Auto-import: {'ON' if CONFIG['auto_import'] else 'OFF'}")
    log(f"   Timeout: {CONFIG['timeout']}s")
    log(f"   Config file: {CONFIG_FILE}")
    
    # Creer les dossiers
    for directory in [COMFY_INPUT_DIR, WORKFLOWS_DIR]:
        if not os.path.exists(directory):
            try:
                os.makedirs(directory)
                log(f"   Dossier cree: {directory}")
            except Exception as e:
                log(f"   Erreur: {directory}: {e}")
    
    # Verifier le dossier output (peut etre monte via SSHFS)
    if os.path.exists(COMFY_OUTPUT_DIR):
        log(f"   Output accessible: OK")
    else:
        log(f"   ATTENTION: Output dir inaccessible (normal si ComfyUI distant)")
        log(f"   Le dossier sera cree par ComfyUI au premier export")
    
    # Lister les workflows disponibles
    workflows = get_available_workflows()
    
    if workflows:
        log(f"\n   Workflows disponibles ({len(workflows)}):")
        for name, path in workflows:
            log(f"      - {name}")
    else:
        log(f"\n   Aucun workflow trouve dans: {WORKFLOWS_DIR}")
        log(f"   Ajoutez des fichiers .json (workflows ComfyUI)")
    
    log("\n   Menu contextuel: Clip > ComfyUI > [Workflows...]")
    log("   Settings: Clip > ComfyUI > Settings...")
    log("="*70 + "\n")
    
    # Demarrer le watcher si auto-import est active
    if CONFIG['auto_import'] and comfy_watcher:
        try:
            comfy_watcher.start_watcher(COMFY_OUTPUT_DIR, FLAME_NOTIFICATION_FILE)
            log("[ComfyUI] Watcher demarre (auto-import actif)")
        except Exception as e:
            log(f"[ComfyUI] Erreur watcher: {e}")


try:
    initialize()
except Exception as e:
    print(f"[ComfyUI] ERREUR initialisation: {e}")
    print("[ComfyUI] Le menu sera quand meme disponible")
