"""Validation des types de données"""

import re
from datetime import datetime, date, time
from typing import Any
from error.exceptions import TypeMismatchError

class TypeValidator:
    """Valide les types de données SQL"""
    
    # Mapping des types SQL vers les types Python
    TYPE_MAPPING = {
        # Entiers
        'int': int,
        'integer': int,
        'bigint': int,
        'biginteger': int,
        'smallint': int,
        
        # Flottants
        'float': float,
        'double': float,
        'real': float,
        'decimal': float,
        'numeric': float,
        
        # Chaînes
        'str': str,
        'string': str,
        'text': str,
        'varchar': str,
        'char': str,
        
        # Booléens
        'bool': bool,
        'boolean': bool,
        
        # Dates/Temps
        'datetime': datetime,
        'date': date,
        'time': time,
        'timestamp': datetime
    }
    
    def __init__(self):
        pass
    
    def validate_type_name(self, type_name: str) -> bool:
        """Vérifie si un nom de type est valide"""
        type_lower = type_name.lower()
        if type_lower not in self.TYPE_MAPPING:
            raise ValueError(f"Type SQL invalide: {type_name}")
        return True
    
    def requires_quotes(self, sql_type: str) -> bool:
        """Vérifie si un type nécessite des guillemets pour les valeurs littérales"""
        type_lower = sql_type.lower()
        
        # Types qui nécessitent des guillemets
        string_types = ['str', 'string', 'text', 'varchar', 'char']
        datetime_types = ['datetime', 'date', 'time', 'timestamp']
        
        return type_lower in string_types or type_lower in datetime_types
    
    def validate(self, value: Any, sql_type: str) -> bool:
        """Valide une valeur contre un type SQL
        
        Args:
            value: La valeur à valider
            sql_type: Le type SQL (str)
        
        Returns:
            bool: True si la valeur est valide, False sinon
        """
        # NULL est valide pour tous les types
        if value is None:
            return True
        
        type_lower = sql_type.lower()
        
        if type_lower not in self.TYPE_MAPPING:
            return False
        
        expected_type = self.TYPE_MAPPING[type_lower]
        
        # Validation selon le type
        if expected_type == int:
            return self._validate_int(value)
        
        elif expected_type == float:
            return self._validate_float(value)
        
        elif expected_type == str:
            return self._validate_str(value)
        
        elif expected_type == bool:
            return self._validate_bool(value)
        
        elif expected_type == datetime:
            return self._validate_datetime(value)
        
        elif expected_type == date:
            return self._validate_date(value)
        
        elif expected_type == time:
            return self._validate_time(value)
        
        return False
    
    def _validate_int(self, value: Any) -> bool:
        """Valide un entier"""
        if isinstance(value, int) and not isinstance(value, bool):
            return True
        
        if isinstance(value, str):
            try:
                int(value)
                return True
            except ValueError:
                return False
        
        return False
    
    def _validate_float(self, value: Any) -> bool:
        """Valide un flottant"""
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
        
        if isinstance(value, str):
            try:
                float(value)
                return True
            except ValueError:
                return False
        
        return False
    
    def _validate_str(self, value: Any) -> bool:
        """Valide une chaîne"""
        return isinstance(value, str)
    
    def _validate_bool(self, value: Any) -> bool:
        """Valide un booléen"""
        if isinstance(value, bool):
            return True
        
        return False
    
    def _validate_datetime(self, value: Any) -> bool:
        """Valide un datetime"""
        if isinstance(value, datetime):
            return True
        
        if isinstance(value, str):
            try:
                # Format: YYYY-MM-DD HH:MM:SS
                datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
                return True
            except ValueError:
                try:
                    # Format: YYYY-MM-DD
                    datetime.strptime(value, '%Y-%m-%d')
                    return True
                except ValueError:
                    return False
        
        return False
    
    def _validate_date(self, value: Any) -> bool:
        """Valide une date"""
        if isinstance(value, date):
            return True
        
        if isinstance(value, str):
            try:
                # Format: YYYY-MM-DD
                datetime.strptime(value, '%Y-%m-%d')
                return True
            except ValueError:
                return False
        
        return False
    
    def _validate_time(self, value: Any) -> bool:
        """Valide un time"""
        if isinstance(value, time):
            return True
        
        if isinstance(value, str):
            try:
                # Format: HH:MM:SS
                datetime.strptime(value, '%H:%M:%S')
                return True
            except ValueError:
                try:
                    # Format: HH:MM
                    datetime.strptime(value, '%H:%M')
                    return True
                except ValueError:
                    return False
        
        return False
    
    def get_python_type(self, sql_type: str) -> type:
        """Retourne le type Python correspondant au type SQL"""
        type_lower = sql_type.lower()
        return self.TYPE_MAPPING.get(type_lower, str)