"""Initialisation du SGBDR"""

import os
import pandas as pd
from datetime import datetime
from config import Config

class SGBDRInitializer:
    """Initialise le système de fichiers du SGBDR"""
    
    def __init__(self, config: Config):
        self._config = config
    
    def initialize(self):
        """Initialise tous les fichiers système"""
        print("🔧 Initialisation du SGBDR...")
        
        # Créer les répertoires
        os.makedirs(self._config.metadata_path, exist_ok=True)
        os.makedirs(self._config.data_path, exist_ok=True)
        
        # Créer les tables système
        self._create_system_tables()
        
        # Créer les rôles par défaut
        self._create_default_roles()
        
        # Créer l'utilisateur admin
        self._create_admin_user()
        
        # Créer la base de données par défaut
        self._create_default_database()
        
        print("✅ SGBDR initialisé avec succès!")
        print(f"📁 Répertoire: {self._config.root_path}")
        print(f"👤 Utilisateur admin créé (mot de passe: admin)")
        print(f"🗄️  Base de données par défaut: {self._config.default_database}")
    
    def _create_system_tables(self):
        """Crée les tables système"""
        # Définir les colonnes pour chaque table système
        column_defs = {
            1: [  # databases
                ('db_id', 'int', True, True, None),
                ('name', 'str', False, True, None),
                ('owner', 'str', False, True, None),
                ('created_at', 'datetime', False, True, None)
            ],
            2: [  # tables
                ('table_id', 'int', True, True, None),
                ('name', 'str', False, True, None),
                ('db_id', 'int', False, True, None),
                ('owner', 'str', False, True, None),
                ('created_at', 'datetime', False, True, None)
            ],
            3: [  # columns
                ('column_id', 'int', True, True, None),
                ('table_id', 'int', False, True, None),
                ('name', 'str', False, True, None),
                ('type', 'str', False, True, None),
                ('auto_increment', 'bool', False, True, False),
                ('not_null', 'bool', False, True, False),
                ('default', 'str', False, False, None)
            ],
            4: [  # sequences
                ('sequence_id', 'int', True, True, None),
                ('table_id', 'int', False, True, None),
                ('column_id', 'int', False, True, None),
                ('current_value', 'int', False, True, 1),
                ('increment', 'int', False, True, 1)
            ],
            5: [  # constraints
                ('constraint_id', 'int', True, True, None),
                ('table_id', 'int', False, True, None),
                ('name', 'str', False, True, None),
                ('column', 'str', False, True, None),
                ('type', 'str', False, True, None),
                ('expression', 'str', False, False, None)
            ],
            6: [  # users
                ('user_id', 'int', True, True, None),
                ('username', 'str', False, True, None),
                ('password', 'str', False, True, None),
                ('role', 'str', False, True, 'user')
            ],
            7: [  # roles
                ('name', 'str', False, True, None),
                ('description', 'str', False, False, None),
                ('is_system', 'bool', False, True, False)
            ],
            8: [  # role_permissions
                ('role_name', 'str', False, True, None),
                ('privilege', 'str', False, True, None),
                ('object_type', 'str', False, True, None),
                ('object_name', 'str', False, True, None)
            ],
            9: [  # user_roles
                ('username', 'str', False, True, None),
                ('role_name', 'str', False, True, None)
            ]
        }
        
        # Créer columns.csv
        columns_data = []
        col_id = 1
        for table_id, cols in column_defs.items():
            for name, type_, auto_inc, not_null, default in cols:
                columns_data.append({
                    'column_id': col_id,
                    'table_id': table_id,
                    'name': name,
                    'type': type_,
                    'auto_increment': auto_inc,
                    'not_null': not_null,
                    'default': default
                })
                col_id += 1
        
        columns_df = pd.DataFrame(columns_data)
        columns_df.to_csv(
            os.path.join(self._config.metadata_path, 'columns.csv'),
            index=False
        )
        
        # Créer les autres fichiers CSV vides
        tables = {
            'databases': ['db_id', 'name', 'owner', 'created_at'],
            'tables': ['table_id', 'name', 'db_id', 'owner', 'created_at'],
            'sequences': ['sequence_id', 'table_id', 'column_id', 'current_value', 'increment'],
            'constraints': ['constraint_id', 'table_id', 'name', 'column', 'type', 'expression'],
            'users': ['user_id', 'username', 'password', 'role'],
            'roles': ['name', 'description', 'is_system'],
            'role_permissions': ['role_name', 'privilege', 'object_type', 'object_name'],
            'user_roles': ['username', 'role_name']
        }
        
        for table_name, cols in tables.items():
            df = pd.DataFrame(columns=cols)
            df.to_csv(
                os.path.join(self._config.metadata_path, f'{table_name}.csv'),
                index=False
            )
        
        # Créer les séquences initiales
        sequences_data = []
        for table_id in range(1, 10):
            sequences_data.append({
                'sequence_id': table_id,
                'table_id': table_id,
                'column_id': table_id,  # Simplifié
                'current_value': 101,
                'increment': 1
            })
        
        sequences_df = pd.DataFrame(sequences_data)
        sequences_df.to_csv(
            os.path.join(self._config.metadata_path, 'sequences.csv'),
            index=False
        )
    
    def _create_default_roles(self):
        """Crée les rôles par défaut"""
        roles_data = [
            {'name': 'admin', 'description': 'Administrateur système', 'is_system': True},
            {'name': 'user', 'description': 'Utilisateur standard', 'is_system': True},
            {'name': 'readonly', 'description': 'Lecture seule', 'is_system': True}
        ]
        
        roles_df = pd.DataFrame(roles_data)
        roles_df.to_csv(
            os.path.join(self._config.metadata_path, 'roles.csv'),
            index=False
        )
        
        # Permissions pour admin
        admin_perms = [
            {'role_name': 'admin', 'privilege': 'ALL', 'object_type': 'DATABASE', 'object_name': '*'},
            {'role_name': 'admin', 'privilege': 'ALL', 'object_type': 'TABLE', 'object_name': '*'}
        ]
        
        # Permissions pour user
        user_perms = [
            {'role_name': 'user', 'privilege': 'SELECT', 'object_type': 'TABLE', 'object_name': '*'},
            {'role_name': 'user', 'privilege': 'INSERT', 'object_type': 'TABLE', 'object_name': '*'},
            {'role_name': 'user', 'privilege': 'UPDATE', 'object_type': 'TABLE', 'object_name': '*'},
            {'role_name': 'user', 'privilege': 'DELETE', 'object_type': 'TABLE', 'object_name': '*'}
        ]
        
        # Permissions pour readonly
        readonly_perms = [
            {'role_name': 'readonly', 'privilege': 'SELECT', 'object_type': 'TABLE', 'object_name': '*'}
        ]
        
        all_perms = admin_perms + user_perms + readonly_perms
        perms_df = pd.DataFrame(all_perms)
        perms_df.to_csv(
            os.path.join(self._config.metadata_path, 'role_permissions.csv'),
            index=False
        )
    
    def _create_admin_user(self):
        """Crée l'utilisateur admin"""
        from utils.authenticator import Authenticator
        
        if self._config.hash_passwords:
            password = Authenticator.hash_password('admin')
        else:
            password = 'admin'
        
        users_data = [{
            'user_id': 100,
            'username': 'admin',
            'password': password,
            'role': 'admin'
        }]
        
        users_df = pd.DataFrame(users_data)
        users_df.to_csv(
            os.path.join(self._config.metadata_path, 'users.csv'),
            index=False
        )
        
        # Assigner le rôle admin
        user_roles_data = [{
            'username': 'admin',
            'role_name': 'admin'
        }]
        
        user_roles_df = pd.DataFrame(user_roles_data)
        user_roles_df.to_csv(
            os.path.join(self._config.metadata_path, 'user_roles.csv'),
            index=False
        )
    
    def _create_default_database(self):
        """Crée la base de données par défaut"""
        databases_data = [{
            'db_id': 100,
            'name': self._config.default_database,
            'owner': 'admin',
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }]
        
        databases_df = pd.DataFrame(databases_data)
        databases_df.to_csv(
            os.path.join(self._config.metadata_path, 'databases.csv'),
            index=False
        )