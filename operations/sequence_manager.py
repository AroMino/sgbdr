"""Gestion des séquences auto-increment"""

import pandas as pd
from typing import Optional

class SequenceManager:
    """Gère les séquences pour auto-increment"""
    
    def __init__(self, metadata):
        self._metadata = metadata
    
    def create_sequence(self, table_id: int, column_id: int, start_value: int = 1, increment: int = 1):
        """Crée une nouvelle séquence"""
        # Obtenir le nouvel ID de séquence
        if not self._metadata.sequences.data.empty:
            seq_id = self._metadata.sequences.data['sequence_id'].max() + 1
        else:
            seq_id = 1
        
        new_seq = pd.DataFrame([{
            'sequence_id': seq_id,
            'table_id': table_id,
            'column_id': column_id,
            'current_value': start_value,
            'increment': increment
        }])
        
        self._metadata.sequences.data = pd.concat(
            [self._metadata.sequences.data, new_seq],
            ignore_index=True
        )
    
    def get_sequence_for_column(self, table_id: int, column_id: int) -> Optional[pd.Series]:
        """Récupère la séquence pour une colonne"""
        seq = self._metadata.sequences.data[
            (self._metadata.sequences.data['table_id'] == table_id) &
            (self._metadata.sequences.data['column_id'] == column_id)
        ]
        
        if seq.empty:
            return None
        return seq.iloc[0]
    
    def update_sequence(self, table_id: int, column_id: int, new_value: int):
        """Met à jour une séquence"""
        self._metadata.sequences.data.loc[
            (self._metadata.sequences.data['table_id'] == table_id) &
            (self._metadata.sequences.data['column_id'] == column_id),
            'current_value'
        ] = new_value
    
    def delete_sequence_by_column(self, table_id: int, column_id: int):
        """Supprime une séquence par colonne"""
        self._metadata.sequences.data = self._metadata.sequences.data[
            ~((self._metadata.sequences.data['table_id'] == table_id) &
              (self._metadata.sequences.data['column_id'] == column_id))
        ]
    
    def delete_sequence_by_id(self, sequence_id: int):
        """Supprime une séquence par ID"""
        self._metadata.sequences.data = self._metadata.sequences.data[
            self._metadata.sequences.data['sequence_id'] != sequence_id
        ]
    
    def delete_sequences_for_table(self, table_id: int):
        """Supprime toutes les séquences d'une table"""
        self._metadata.sequences.data = self._metadata.sequences.data[
            self._metadata.sequences.data['table_id'] != table_id
        ]