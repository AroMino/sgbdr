"""Opérations CRUD (INSERT, UPDATE, DELETE)"""

import pandas as pd
from typing import Dict, Any
from error.exceptions import (
    TableNotFoundError, ColumnNotFoundError, ConstraintViolationError,
    TypeMismatchError
)
from utils.type_validator import TypeValidator
from utils.value_parser import ValueParser

class CRUDOperations:
    """Gère les opérations CRUD"""
    
    def __init__(self, engine):
        self._engine = engine
        self._type_validator = TypeValidator()
        self._value_parser = ValueParser()
    
    def insert(self, parsed: Dict[str, Any]):
        """INSERT INTO table (...) VALUES (...)"""
        table_name = parsed['table_name']
        data = parsed['data']
        
        # Vérifier permissions
        self._engine.check_permission('INSERT', 'TABLE', table_name)
        
        # Récupérer la table
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        # Parser et valider chaque valeur avec son type
        parsed_data = []
        for row in data:
            parsed_row = {}
            for col_name, raw_value in row.items():
                # Récupérer le type de la colonne
                col_info = table.get_column_info(col_name)
                if col_info is None:
                    raise ColumnNotFoundError(col_name, table_name)
                
                col_type = col_info.loc['type'] if isinstance(col_info, pd.Series) else col_info['type']
                
                # Parser la valeur avec validation stricte
                try:
                    parsed_value = self._value_parser.parse(raw_value, col_type)
                    parsed_row[col_name] = parsed_value
                except ValueError as e:
                    raise TypeMismatchError(col_name, col_type, f"{raw_value} - {str(e)}")
            
            parsed_data.append(parsed_row)
        
        # Convertir en DataFrame
        df = pd.DataFrame(parsed_data)
        
        # Traiter les colonnes auto-increment et valeurs par défaut
        for _, col_info in table.columns.iterrows():
            col_name = col_info['name']
            
            if col_name not in df.columns:
                if col_info['auto_increment']:
                    # Gérer auto-increment
                    seq = self._engine.sequence_manager.get_sequence_for_column(
                        table.table_id, col_info['column_id']
                    )
                    if seq is not None:
                        start_val = seq['current_value']
                        df[col_name] = range(start_val, start_val + len(df))
                        # Mettre à jour la séquence
                        self._engine.sequence_manager.update_sequence(
                            table.table_id, col_info['column_id'], start_val + len(df)
                        )
                elif col_info['not_null'] and pd.isna(col_info['default']):
                    raise ConstraintViolationError(
                        'NOT NULL',
                        f"La colonne '{col_name}' est NOT NULL mais absente dans l'insert"
                    )
                else:
                    # Assigner la valeur par défaut si elle existe
                    default_val = col_info['default']
                    col_type = col_info['type']
                    default_val = self._value_parser.parse(default_val, col_type)
                    df[col_name] = default_val if pd.notna(default_val) else None
        
        # Valider les types (vérification finale)
        self._validate_insert_data(table, df)
        
        # Vérifier les contraintes
        self._engine.constraint_manager.check_constraints(table, df, 'INSERT')

        # Insérer les données
        table.data = pd.concat([table.data, df], ignore_index=True)
        
        print(f"✅ {len(df)} ligne(s) insérée(s) dans '{table_name}'")
        return len(df)
    
    def update(self, parsed: Dict[str, Any]):
        """UPDATE table SET ... WHERE ..."""
        table_name = parsed['table_name']
        assignments = parsed['assignments']
        where_condition = parsed.get('where')
        
        # Vérifier permissions
        self._engine.check_permission('UPDATE', 'TABLE', table_name)
        
        # Récupérer la table
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        # Appliquer la condition WHERE
        if where_condition:
            mask = self._evaluate_condition(table, where_condition)
            rows_to_update = table.data[mask].index.tolist()
        else:
            rows_to_update = table.data.index.tolist()
        
        if not rows_to_update:
            print("⚠️  Aucune ligne ne correspond aux critères")
            return 0
        
        # Appliquer les mises à jour
        for assignment in assignments:
            col_name = assignment['column']
            raw_value = assignment['value']
            
            # Vérifier que la colonne existe
            if col_name not in table.data.columns:
                raise ColumnNotFoundError(col_name, table_name)
            
            # Récupérer le type de la colonne
            col_info = table.get_column_info(col_name)
            if col_info is None:
                raise ColumnNotFoundError(col_name, table_name)
            
            # Récupérer les valeurs (gérer Series ou dict)
            col_type = col_info['type'] if isinstance(col_info, dict) else col_info.loc['type']
            col_not_null = col_info['not_null'] if isinstance(col_info, dict) else col_info.loc['not_null']
            
            # Parser et valider la valeur avec ValueParser
            try:
                value = self._value_parser.parse(raw_value, col_type)
            except ValueError as e:
                raise TypeMismatchError(col_name, col_type, f"{raw_value} - {str(e)}")
            
            # Vérifier NOT NULL
            if col_not_null and value is None:
                raise ConstraintViolationError('NOT NULL', f"La colonne '{col_name}' ne peut pas être NULL")
            
            # Mettre à jour
            for idx in rows_to_update:
                table.data.at[idx, col_name] = value
        
        # Vérifier les contraintes après mise à jour
        updated_df = table.data.loc[rows_to_update]
        self._engine.constraint_manager.check_constraints(table, updated_df, 'UPDATE')
        
        print(f"✅ {len(rows_to_update)} ligne(s) mise(s) à jour dans '{table_name}'")
        return len(rows_to_update)
    
    def delete(self, parsed: Dict[str, Any]):
        """DELETE FROM table WHERE ..."""
        table_name = parsed['table_name']
        where_condition = parsed.get('where')
        requires_confirmation = parsed.get('requires_confirmation', False)
        
        # Vérifier permissions
        self._engine.check_permission('DELETE', 'TABLE', table_name)
        
        # Récupérer la table
        table = self._engine.current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        # Appliquer la condition WHERE
        if where_condition:
            mask = self._evaluate_condition(table, where_condition)
            rows_to_delete = table.data[mask].index.tolist()
        else:
            if requires_confirmation:
                response = input(f"⚠️  Supprimer TOUTES les {len(table.data)} lignes de '{table_name}' ? (oui/non): ")
                if response.lower() not in ['oui', 'yes', 'o', 'y']:
                    print("❌ Opération annulée")
                    return 0
            rows_to_delete = table.data.index.tolist()
        
        if not rows_to_delete:
            print("⚠️  Aucune ligne ne correspond aux critères")
            return 0
        
        # Supprimer les lignes
        table.data = table.data.drop(rows_to_delete).reset_index(drop=True)
        
        print(f"✅ {len(rows_to_delete)} ligne(s) supprimée(s) de '{table_name}'")
        return len(rows_to_delete)
    
    def _validate_insert_data(self, table, df: pd.DataFrame):
        """Valide les données avant insertion (vérification finale des types Python)"""
        for col_name in df.columns:
            col_info = table.get_column_info(col_name)
            if col_info is None:
                raise ColumnNotFoundError(col_name, table.name)
            
            # Récupérer le type de la colonne (Series pandas)
            col_type = col_info.loc['type'] if isinstance(col_info, pd.Series) else col_info['type']
            col_not_null = col_info.loc['not_null'] if isinstance(col_info, pd.Series) else col_info['not_null']
            
            # Valider les types Python
            for idx, value in enumerate(df[col_name]):
                if pd.notna(value) and value is not None:
                    if not self._type_validator.validate(value, col_type):
                        raise TypeMismatchError(col_name, col_type, value)
                elif col_not_null:
                    raise ConstraintViolationError('NOT NULL', f"La colonne '{col_name}' ne peut pas être NULL")
    
    def _evaluate_condition(self, table, condition):
        """Évalue une condition WHERE"""
        from operations.select_executor import SelectExecutor
        executor = SelectExecutor(self._engine)
        # Construire l'alias_map pour la table
        alias_map = {}
        for col in table.data.columns:
            alias_map[col] = col
            alias_map[f"{table.name}.{col}"] = col
        return executor._evaluate_condition(table.data, condition, alias_map)