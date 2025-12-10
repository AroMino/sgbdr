"""Configuration du SGBDR"""

import yaml
import os
from pathlib import Path

class Config:
    """Classe de configuration"""
    
    def __init__(self, config_file: str = "config.yaml"):
        self._config_file = config_file
        self._config = self._load_config()
        self._validate_config()
    
    def _load_config(self) -> dict:
        """Charge la configuration depuis le fichier YAML"""
        try:
            if not os.path.exists(self._config_file):
                raise FileNotFoundError(
                    f"Fichier de configuration '{self._config_file}' introuvable"
                )
            
            with open(self._config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            return config or {}
        
        except Exception as e:
            raise Exception(f"Erreur de chargement de la configuration: {e}")
    
    def _validate_config(self):
        """Valide la configuration"""
        required_sections = ['storage', 'database', 'user', 'security', 'system']
        
        for section in required_sections:
            if section not in self._config:
                raise ValueError(f"Section '{section}' manquante dans la configuration")
    
    # Storage
    @property
    def root_path(self) -> str:
        path = self._config['storage'].get('root_path', './root')
        Path(path).mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def data_path(self) -> str:
        path = os.path.join(self.root_path, self._config['storage'].get('data_dir', 'data'))
        Path(path).mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def metadata_path(self) -> str:
        path = os.path.join(self.root_path, self._config['storage'].get('metadata_dir', 'metadata'))
        Path(path).mkdir(parents=True, exist_ok=True)
        return path
    
    # Database
    @property
    def default_database(self) -> str:
        return self._config['database'].get('default', 'default_db')
    
    # User
    @property
    def default_user(self) -> str:
        return self._config['user'].get('default', 'admin')
    
    # Security
    @property
    def hash_passwords(self) -> bool:
        return self._config['security'].get('hash_passwords', True)
    
    @property
    def password_min_length(self) -> int:
        return self._config['security'].get('password_min_length', 6)
    
    # System
    @property
    def auto_save(self) -> bool:
        return self._config['system'].get('auto_save', True)
    
    @property
    def show_query_time(self) -> bool:
        return self._config['system'].get('show_query_time', False)