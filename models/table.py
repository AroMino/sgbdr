"""Modèle Table amélioré"""

import pandas as pd
import numpy as np
import os
from typing import Optional, List, Dict, Any
from error.exceptions import ColumnNotFoundError, ConstraintViolationError

class Table:
    """Représente une table de base de données"""
    
    def __init__(self, table_id: int = None, name: str = None, db_id: int = None,
                 columns: pd.DataFrame = None, constraints: pd.DataFrame = None,
                 data: pd.DataFrame = None, metadata=None, alias: str = None):
        self.table_id = table_id
        self.name = name
        self.alias = alias
        self.db_id = db_id
        self.columns = columns if columns is not None else pd.DataFrame()
        self.constraints = constraints if constraints is not None else pd.DataFrame()
        self.data = data if data is not None else pd.DataFrame()
        self.metadata = metadata
        self._path = None
    
    @property
    def path(self) -> str:
        return self._path
    
    @path.setter
    def path(self, value: str):
        self._path = value
    
    @staticmethod
    def load(data_path: str, table_id: int, table_name: str, metadata):
        """Charge une table depuis le disque"""
        # Charger les données
        file_path = os.path.join(data_path, f"{table_id}.csv")
        
        if os.path.exists(file_path):
            data = pd.read_csv(file_path)
        else:
            data = pd.DataFrame()
        
        # Charger les colonnes
        columns = metadata.columns.data[metadata.columns.data['table_id'] == table_id].copy()
        
        # Charger les contraintes
        constraints = metadata.constraints.data[metadata.constraints.data['table_id'] == table_id].copy()
        
        table = Table(table_id, table_name, None, columns, constraints, data, metadata)
        table.path = file_path
        
        return table
    
    def save(self, data_path: str):
        """Sauvegarde la table sur le disque"""
        if self.table_id:
            file_path = os.path.join(data_path, f"{self.table_id}.csv")
            self.data.to_csv(file_path, index=False)
            self._path = file_path
    
    def get_column_info(self, column_name: str) -> Optional[pd.Series]:
        """Retourne les informations d'une colonne"""
        col = self.columns[self.columns['name'] == column_name]
        if col.empty:
            return None
        return col.iloc[0]
    
    def has_column(self, column_name: str) -> bool:
        """Vérifie si une colonne existe"""
        return column_name in self.data.columns
    
    def get_constraint(self, constraint_type: str, column_name: str = None) -> pd.DataFrame:
        """Retourne les contraintes d'un certain type"""
        result = self.constraints[self.constraints['type'] == constraint_type]
        if column_name:
            result = result[result['column'].str.contains(column_name)]
        return result
    
    def add_prefix_to_columns(self, prefix: str):
        """Ajoute un préfixe aux colonnes (pour les JOINs)"""
        new_data = self.data.copy()
        new_data.columns = [f"{prefix}.{col}" for col in new_data.columns]
        return Table(self.table_id, self.name, self.db_id, self.columns, 
                    self.constraints, new_data, self.metadata)
    
    def select_columns(self, column_names: List[str]):
        """Sélectionne certaines colonnes"""
        missing = [col for col in column_names if col not in self.data.columns]
        if missing:
            raise ColumnNotFoundError(missing[0], self.name)
        
        new_data = self.data[column_names].copy()
        return Table(self.table_id, self.name, self.db_id, self.columns,
                    self.constraints, new_data, self.metadata)
    
    def where(self, condition_func):
        """Filtre les lignes selon une condition"""
        if self.data.empty:
            return self
        
        mask = condition_func(self.data)
        filtered_data = self.data[mask].reset_index(drop=True)
        return Table(self.table_id, self.name, self.db_id, self.columns,
                    self.constraints, filtered_data, self.metadata)
    
    def order_by(self, columns: List[str], ascending: List[bool]):
        """Trie les lignes"""
        sorted_data = self.data.sort_values(by=columns, ascending=ascending).reset_index(drop=True)
        return Table(self.table_id, self.name, self.db_id, self.columns,
                    self.constraints, sorted_data, self.metadata)
    
    def limit(self, n: int, offset: int = 0):
        """Limite le nombre de lignes"""
        limited_data = self.data.iloc[offset:offset + n].reset_index(drop=True)
        return Table(self.table_id, self.name, self.db_id, self.columns,
                    self.constraints, limited_data, self.metadata)
    
    def resolve_column(self, col_expr: str) -> Optional[str]:
        """Résout un nom de colonne (avec ou sans préfixe)"""
        col_expr = str(col_expr).strip()
        
        # Correspondance exacte
        if col_expr in self.data.columns:
            return col_expr
        
        # Chercher avec préfixe
        for col in self.data.columns:
            if col.endswith('.' + col_expr) or col.split('.')[-1] == col_expr:
                return col
        
        return None
    
    def __repr__(self):
        return f"Table(id={self.table_id}, name='{self.name}', rows={len(self.data)}, cols={len(self.columns)})"