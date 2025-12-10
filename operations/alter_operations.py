"""Opérations ALTER TABLE"""

import pandas as pd
from typing import Dict, Any
from error.exceptions import (
    TableNotFoundError, ColumnNotFoundError, AlterError
)
from utils.type_validator import TypeValidator

class AlterOperations:
    """Gère les opérations ALTER TABLE"""
    
    def __init__(self, engine):
        self._engine = engine
        self._type_validator = TypeValidator()
    
    def alter_table(self, parsed: Dict[str, Any]):
        """Dispatcher pour ALTER TABLE"""
        action = parsed['action']
        table_name = parsed['table_name']
        
        # Vérifier permissions
        self._engine.check_permission('ALTER', 'TABLE', table_name)
        
        if action == 'ADD COLUMN':
            self._add_column(table_name, parsed['column_def'])
        elif action == 'DROP COLUMN':
            self._drop_column(table_name, parsed['column_name'])
        elif action == 'RENAME COLUMN':
            self._rename_column(table_name, parsed['old_name'], parsed['new_name'])
        elif action == 'MODIFY COLUMN':
            self._modify_column(table_name, parsed['column_def'])
        elif action == 'RENAME TO':
            self._rename_table(table_name, parsed['new_name'])
        elif action == 'ADD CONSTRAINT':
            self._add_constraint(table_name, parsed['constraint'])
        elif action == 'DROP CONSTRAINT':
            self._drop_constraint(table_name, parsed['constraint_name'])
        else:
            raise AlterError(f"Action non supportée: {action}")
    
    def _add_column(self, table_name: str, column_def: Dict[str, Any]):
        """Ajoute une colonne"""
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        col_name = column_def['name']
        col_type = column_def['type']
        not_null = column_def.get('not_null', False)
        default = column_def.get('default')
        auto_increment = column_def.get('auto_increment', False)
        
        # Vérifier que la colonne n'existe pas
        if table.has_column(col_name):
            raise AlterError(f"La colonne '{col_name}' existe déjà")
        
        # Valider le type
        self._type_validator.validate_type_name(col_type)
        
        # Obtenir le nouvel ID de colonne
        col_id = self._engine.get_next_sequence_value(3)
        
        # Ajouter aux métadonnées
        new_col = pd.DataFrame([{
            'column_id': col_id,
            'table_id': table.table_id,
            'name': col_name,
            'type': col_type,
            'auto_increment': auto_increment,
            'not_null': not_null,
            'default': default
        }])
        
        self._engine.metadata.columns.data = pd.concat(
            [self._engine.metadata.columns.data, new_col],
            ignore_index=True
        )
        table.columns = pd.concat([table.columns, new_col], ignore_index=True)
        
        # Ajouter aux données
        if auto_increment:
            table.data[col_name] = range(1, len(table.data) + 1)
            # Créer une séquence
            self._engine.sequence_manager.create_sequence(table.table_id, col_id, len(table.data) + 1)
        else:
            table.data[col_name] = default
        
        print(f"✅ Colonne '{col_name}' ajoutée à '{table_name}'")
    
    def _drop_column(self, table_name: str, column_name: str):
        """Supprime une colonne"""
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        if not table.has_column(column_name):
            raise ColumnNotFoundError(column_name, table_name)
        
        # Vérifier les contraintes
        pk_constraints = table.get_constraint('PRIMARY KEY', column_name)
        if not pk_constraints.empty:
            raise AlterError(f"Impossible de supprimer '{column_name}': fait partie de la clé primaire")
        
        # Récupérer l'ID de colonne
        col_info = table.get_column_info(column_name)
        col_id = col_info['column_id']
        
        # Supprimer de la table
        table.data = table.data.drop(columns=[column_name])
        
        # Supprimer des métadonnées
        table.columns = table.columns[table.columns['name'] != column_name]
        self._engine.metadata.columns.data = self._engine.metadata.columns.data[
            self._engine.metadata.columns.data['column_id'] != col_id
        ]
        
        # Supprimer les contraintes associées
        table.constraints = table.constraints[~table.constraints['column'].str.contains(column_name)]
        self._engine.metadata.constraints.data = self._engine.metadata.constraints.data[
            ~((self._engine.metadata.constraints.data['table_id'] == table.table_id) &
              (self._engine.metadata.constraints.data['column'].str.contains(column_name)))
        ]
        
        # Supprimer la séquence si elle existe
        self._engine.sequence_manager.delete_sequence_by_column(table.table_id, col_id)
        
        print(f"✅ Colonne '{column_name}' supprimée de '{table_name}'")
    
    def _rename_column(self, table_name: str, old_name: str, new_name: str):
        """Renomme une colonne"""
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        if not table.has_column(old_name):
            raise ColumnNotFoundError(old_name, table_name)
        
        if table.has_column(new_name) and new_name != old_name:
            raise AlterError(f"La colonne '{new_name}' existe déjà")
        
        # Renommer dans les données
        table.data = table.data.rename(columns={old_name: new_name})
        
        # Renommer dans les métadonnées
        table.columns.loc[table.columns['name'] == old_name, 'name'] = new_name
        self._engine.metadata.columns.data.loc[
            (self._engine.metadata.columns.data['table_id'] == table.table_id) &
            (self._engine.metadata.columns.data['name'] == old_name),
            'name'
        ] = new_name
        
        print(f"✅ Colonne '{old_name}' renommée en '{new_name}'")
    
    def _modify_column(self, table_name: str, column_def: Dict[str, Any]):
        """Modifie une colonne"""
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        col_name = column_def['name']
        if not table.has_column(col_name):
            raise ColumnNotFoundError(col_name, table_name)
        
        col_info = table.get_column_info(col_name)
        col_idx = table.columns[table.columns['name'] == col_name].index[0]
        
        # Mettre à jour les attributs
        if 'type' in column_def:
            self._type_validator.validate_type_name(column_def['type'])
            table.columns.at[col_idx, 'type'] = column_def['type']
        
        if 'not_null' in column_def:
            if column_def['not_null'] and table.data[col_name].isna().any():
                raise AlterError(f"Impossible d'ajouter NOT NULL: la colonne '{col_name}' contient des NULL")
            table.columns.at[col_idx, 'not_null'] = column_def['not_null']
        
        if 'default' in column_def:
            table.columns.at[col_idx, 'default'] = column_def['default']
        
        # Mettre à jour les métadonnées
        metadata_idx = self._engine.metadata.columns.data[
            (self._engine.metadata.columns.data['table_id'] == table.table_id) &
            (self._engine.metadata.columns.data['name'] == col_name)
        ].index[0]
        
        for key in ['type', 'not_null', 'default']:
            if key in column_def:
                self._engine.metadata.columns.data.at[metadata_idx, key] = column_def[key]
        
        print(f"✅ Colonne '{col_name}' modifiée")
    
    def _rename_table(self, old_name: str, new_name: str):
        """Renomme une table"""
        table = self._engine.current_database.get_table(old_name)
        if not table:
            raise TableNotFoundError(old_name)
        
        # Mettre à jour le nom
        table.name = new_name
        self._engine.metadata.tables.data.loc[
            self._engine.metadata.tables.data['table_id'] == table.table_id,
            'name'
        ] = new_name
        
        print(f"✅ Table '{old_name}' renommée en '{new_name}'")
    
    def _add_constraint(self, table_name: str, constraint: Dict[str, Any]):
        """Ajoute une contrainte"""
        self._engine.constraint_manager.add_constraint(table_name, constraint)
    
    def _drop_constraint(self, table_name: str, constraint_name: str):
        """Supprime une contrainte"""
        self._engine.constraint_manager.drop_constraint(table_name, constraint_name)