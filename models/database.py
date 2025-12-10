"""Modèle Database"""

import os
from typing import List, Optional
from .table import Table

class Database:
    """Représente une base de données"""
    
    def __init__(self, db_id: int = None, name: str = None, owner: str = None, tables: List[Table] = None):
        self.db_id = db_id
        self.name = name
        self.owner = owner
        self.tables = tables if tables is not None else []
    
    @staticmethod
    def load(data_path: str, db_id: int, metadata, current_user: str = None):
        """Charge une base de données depuis les métadonnées"""
        # Récupérer les infos de la base
        db_rows = metadata.databases.data[metadata.databases.data['db_id'] == db_id]
        if db_rows.empty:
            return None
        
        db_name = db_rows.iloc[0]['name']
        db_owner = db_rows.iloc[0]['owner']
        
        # Charger les tables
        table_rows = metadata.tables.data[metadata.tables.data['db_id'] == db_id]
        tables = []
        
        for _, table_row in table_rows.iterrows():
            table_id = int(table_row['table_id'])
            table_name = table_row['name']
            
            # Charger la table
            table = Table.load(data_path, table_id, table_name, metadata)
            if table:
                tables.append(table)
        
        return Database(db_id, db_name, db_owner, tables)
    
    def get_table(self, table_name: str) -> Optional[Table]:
        """Récupère une table par son nom"""
        for table in self.tables:
            if table.name == table_name:
                return table
        return None
    
    def add_table(self, table: Table):
        """Ajoute une table à la base"""
        self.tables.append(table)
    
    def remove_table(self, table_name: str) -> bool:
        """Retire une table de la base"""
        for i, table in enumerate(self.tables):
            if table.name == table_name:
                self.tables.pop(i)
                return True
        return False
    
    def __repr__(self):
        return f"Database(id={self.db_id}, name='{self.name}', tables={len(self.tables)})"