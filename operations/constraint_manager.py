"""Gestion des contraintes"""

import pandas as pd
from typing import Dict, Any
from error.exceptions import (
    ConstraintViolationError, TableNotFoundError, ColumnNotFoundError
)

class ConstraintManager:
    """Gère les contraintes (PK, UNIQUE, CHECK, NOT NULL)"""
    
    def __init__(self, engine):
        self._engine = engine
    
    def check_constraints(self, table, df: pd.DataFrame, operation: str):
        """Vérifie toutes les contraintes"""
        self._check_primary_key(table, df, operation)
        self._check_unique(table, df, operation)
        self._check_not_null(table, df)
        self._check_check_constraints(table, df)
    
    def _check_primary_key(self, table, df: pd.DataFrame, operation: str):
        """Vérifie les contraintes PRIMARY KEY"""
        pk_constraints = table.get_constraint('PRIMARY KEY')
        
        for _, constraint in pk_constraints.iterrows():
            columns = constraint['column'].split(',')
            
            # Vérifier les doublons dans df
            if df[columns].duplicated().any():
                raise ConstraintViolationError(
                    'PRIMARY KEY',
                    f"Valeurs dupliquées dans les colonnes {columns}"
                )
            
            # Vérifier les doublons avec les données existantes (pour INSERT)
            if operation == 'INSERT' and not table.data.empty:
                # Créer des tuples pour comparaison
                existing_keys = set(table.data[columns].apply(tuple, axis=1))
                new_keys = set(df[columns].apply(tuple, axis=1))
                
                duplicates = existing_keys & new_keys
                if duplicates:
                    raise ConstraintViolationError(
                        'PRIMARY KEY',
                        f"Valeur(s) dupliquée(s): {duplicates}"
                    )
    
    def _check_unique(self, table, df: pd.DataFrame, operation: str):
        """Vérifie les contraintes UNIQUE"""
        unique_constraints = table.get_constraint('UNIQUE')
        
        for _, constraint in unique_constraints.iterrows():
            columns = constraint['column'].split(',')
            
            # Vérifier les doublons dans df
            if df[columns].duplicated().any():
                raise ConstraintViolationError(
                    'UNIQUE',
                    f"Valeurs dupliquées dans les colonnes {columns}"
                )
            
            # Vérifier avec les données existantes
            if operation == 'INSERT' and not table.data.empty:
                existing_keys = set(table.data[columns].apply(tuple, axis=1))
                new_keys = set(df[columns].apply(tuple, axis=1))
                
                duplicates = existing_keys & new_keys
                if duplicates:
                    raise ConstraintViolationError(
                        'UNIQUE',
                        f"Valeur(s) dupliquée(s): {duplicates}"
                    )
    
    def _check_not_null(self, table, df: pd.DataFrame):
        """Vérifie les contraintes NOT NULL"""
        for col_name in df.columns:
            col_info = table.get_column_info(col_name)
            if col_info is not None and col_info['not_null']:
                if df[col_name].isna().any():
                    raise ConstraintViolationError(
                        'NOT NULL',
                        f"La colonne '{col_name}' ne peut pas contenir de valeurs NULL"
                    )
    
    def _check_check_constraints(self, table, df: pd.DataFrame):
        """Vérifie les contraintes CHECK"""
        check_constraints = table.get_constraint('CHECK')
        
        for _, constraint in check_constraints.iterrows():
            expression = constraint.get('expression')
            if expression:
                # Évaluer l'expression pour chaque ligne
                # Simplifié pour l'instant
                pass
    
    def add_constraint(self, table_name: str, constraint: Dict[str, Any]):
        """Ajoute une contrainte"""
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        constraint_type = constraint['type']
        columns = constraint.get('columns', [])
        expression = constraint.get('expression')
        name = constraint.get('name')
        
        # Obtenir le nouvel ID
        constraint_id = self._engine.get_next_sequence_value(5)
        
        # Si NOT NULL, le gérer différemment
        if constraint_type == 'NOT NULL':
            for col_name in columns:
                col_info = table.get_column_info(col_name)
                if col_info is None:
                    raise ColumnNotFoundError(col_name, table_name)
                
                # Vérifier qu'il n'y a pas de NULL existants
                if not table.data.empty and table.data[col_name].isna().any():
                    raise ConstraintViolationError(
                        'NOT NULL',
                        f"Impossible d'ajouter NOT NULL: la colonne '{col_name}' contient des NULL"
                    )
                
                # Mettre à jour la colonne
                col_idx = table.columns[table.columns['name'] == col_name].index[0]
                table.columns.at[col_idx, 'not_null'] = True
                
                # Mettre à jour les métadonnées
                self._engine.metadata.columns.data.loc[
                    (self._engine.metadata.columns.data['table_id'] == table.table_id) &
                    (self._engine.metadata.columns.data['name'] == col_name),
                    'not_null'
                ] = True
        else:
            # Autres contraintes
            column_str = ','.join(columns)
            
            new_constraint = pd.DataFrame([{
                'constraint_id': constraint_id,
                'table_id': table.table_id,
                'name': name or f"{constraint_type.lower()}_{table.table_id}_{constraint_id}",
                'column': column_str,
                'type': constraint_type,
                'expression': expression
            }])
            
            self._engine.metadata.constraints.data = pd.concat(
                [self._engine.metadata.constraints.data, new_constraint],
                ignore_index=True
            )
            table.constraints = pd.concat([table.constraints, new_constraint], ignore_index=True)
        
        print(f"✅ Contrainte {constraint_type} ajoutée")
    
    def drop_constraint(self, table_name: str, constraint_name: str):
        """Supprime une contrainte"""
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        # Trouver la contrainte
        constraint = table.constraints[table.constraints['name'] == constraint_name]
        if constraint.empty:
            raise ValueError(f"Contrainte '{constraint_name}' introuvable")
        
        constraint_type = constraint.iloc[0]['type']
        
        if constraint_type == 'NOT NULL':
            # Gérer NOT NULL
            column = constraint.iloc[0]['column']
            col_idx = table.columns[table.columns['name'] == column].index[0]
            table.columns.at[col_idx, 'not_null'] = False
            
            self._engine.metadata.columns.data.loc[
                (self._engine.metadata.columns.data['table_id'] == table.table_id) &
                (self._engine.metadata.columns.data['name'] == column),
                'not_null'
            ] = False
        
        # Supprimer la contrainte
        table.constraints = table.constraints[table.constraints['name'] != constraint_name]
        self._engine.metadata.constraints.data = self._engine.metadata.constraints.data[
            self._engine.metadata.constraints.data['name'] != constraint_name
        ]
        
        print(f"✅ Contrainte '{constraint_name}' supprimée")