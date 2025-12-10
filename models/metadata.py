"""Gestion centralisée des métadonnées"""

import pandas as pd
import os
from .table import Table

class Metadata:
    """Gère toutes les métadonnées du système"""
    
    def __init__(self, metadata_path: str):
        self._metadata_path = metadata_path
        self.databases = None
        self.tables = None
        self.columns = None
        self.sequences = None
        self.constraints = None
        self.users = None
        self.roles = None
        self.role_permissions = None
        self.user_roles = None
        self.load()
    
    @property
    def metadata_path(self) -> str:
        return self._metadata_path
    
    def load(self):
        """Charge toutes les métadonnées depuis les CSV"""
        # Charger le fichier columns.csv pour identifier les colonnes de chaque table
        columns_file = os.path.join(self._metadata_path, 'columns.csv')
        if not os.path.exists(columns_file):
            raise FileNotFoundError(f"Fichier columns.csv introuvable: {columns_file}")
        
        COLUMNS = pd.read_csv(columns_file)
        
        # Extraire les colonnes pour chaque table système
        DATABASE_COLUMNS = COLUMNS[COLUMNS['table_id'] == 1]
        TABLES_COLUMNS = COLUMNS[COLUMNS['table_id'] == 2]
        COLUMNS_COLUMNS = COLUMNS[COLUMNS['table_id'] == 3]
        SEQUENCES_COLUMNS = COLUMNS[COLUMNS['table_id'] == 4]
        CONSTRAINTS_COLUMNS = COLUMNS[COLUMNS['table_id'] == 5]
        USERS_COLUMNS = COLUMNS[COLUMNS['table_id'] == 6]
        ROLES_COLUMNS = COLUMNS[COLUMNS['table_id'] == 7]
        ROLE_PERMISSIONS_COLUMNS = COLUMNS[COLUMNS['table_id'] == 8]
        USER_ROLES_COLUMNS = COLUMNS[COLUMNS['table_id'] == 9]
        
        # Charger chaque table système
        self.databases = self._load_system_table('databases.csv', 1, 'databases', DATABASE_COLUMNS)
        self.tables = self._load_system_table('tables.csv', 2, 'tables', TABLES_COLUMNS)
        self.columns = self._load_system_table('columns.csv', 3, 'columns', COLUMNS_COLUMNS)
        self.sequences = self._load_system_table('sequences.csv', 4, 'sequences', SEQUENCES_COLUMNS)
        self.constraints = self._load_system_table('constraints.csv', 5, 'constraints', CONSTRAINTS_COLUMNS)
        self.users = self._load_system_table('users.csv', 6, 'users', USERS_COLUMNS)
        self.roles = self._load_system_table('roles.csv', 7, 'roles', ROLES_COLUMNS)
        self.role_permissions = self._load_system_table('role_permissions.csv', 8, 'role_permissions', ROLE_PERMISSIONS_COLUMNS)
        self.user_roles = self._load_system_table('user_roles.csv', 9, 'user_roles', USER_ROLES_COLUMNS)
    
    def _load_system_table(self, filename: str, table_id: int, name: str, columns_df: pd.DataFrame) -> Table:
        """Charge une table système"""
        file_path = os.path.join(self._metadata_path, filename)
        
        if os.path.exists(file_path):
            data = pd.read_csv(file_path)
        else:
            # Créer un DataFrame vide avec les bonnes colonnes
            col_names = columns_df['name'].tolist()
            data = pd.DataFrame(columns=col_names)
        
        return Table(
            table_id=table_id,
            name=name,
            columns=columns_df,
            data=data,
            metadata=self
        )
    
    def save(self):
        """Sauvegarde toutes les métadonnées"""
        self.databases.data.to_csv(os.path.join(self._metadata_path, 'databases.csv'), index=False)
        self.tables.data.to_csv(os.path.join(self._metadata_path, 'tables.csv'), index=False)
        self.columns.data.to_csv(os.path.join(self._metadata_path, 'columns.csv'), index=False)
        self.sequences.data.to_csv(os.path.join(self._metadata_path, 'sequences.csv'), index=False)
        self.constraints.data.to_csv(os.path.join(self._metadata_path, 'constraints.csv'), index=False)
        self.users.data.to_csv(os.path.join(self._metadata_path, 'users.csv'), index=False)
        self.roles.data.to_csv(os.path.join(self._metadata_path, 'roles.csv'), index=False)
        self.role_permissions.data.to_csv(os.path.join(self._metadata_path, 'role_permissions.csv'), index=False)
        self.user_roles.data.to_csv(os.path.join(self._metadata_path, 'user_roles.csv'), index=False)
    
    def __repr__(self):
        return f"Metadata(databases={len(self.databases.data)}, tables={len(self.tables.data)})"