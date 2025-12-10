"""Parsing des valeurs SQL vers Python"""

import re
from datetime import datetime, date, time
from typing import Any, Optional
from .type_validator import TypeValidator

class ValueParser:
    """Parse les valeurs SQL en valeurs Python avec validation stricte du format"""
    
    def __init__(self):
        self._type_validator = TypeValidator()
    
    def parse(self, value_str: str, sql_type: str) -> Any:
        """Parse une valeur SQL en valeur Python
        
        Args:
            value_str: La valeur sous forme de chaîne (peut contenir des guillemets)
            sql_type: Le type SQL attendu
        
        Returns:
            La valeur convertie en type Python approprié
            
        Raises:
            ValueError: Si la valeur ne respecte pas le format attendu pour le type
        """
        if value_str is None:
            return None
        
        value_str = str(value_str).strip()
        
        # NULL
        if value_str.upper() == 'NULL':
            return None
        
        type_lower = sql_type.lower()
        
        # Vérifier si le type existe
        try:
            self._type_validator.validate_type_name(sql_type)
        except ValueError as e:
            raise ValueError(str(e))
        
        # Router vers le bon parser selon le type
        if type_lower in ['int', 'integer', 'bigint', 'biginteger', 'smallint']:
            return self._parse_int(value_str)
        
        elif type_lower in ['float', 'double', 'real', 'decimal', 'numeric']:
            return self._parse_float(value_str)
        
        elif type_lower in ['bool', 'boolean']:
            return self._parse_bool(value_str)
        
        elif type_lower in ['datetime', 'timestamp']:
            return self._parse_datetime(value_str)
        
        elif type_lower == 'date':
            return self._parse_date(value_str)
        
        elif type_lower == 'time':
            return self._parse_time(value_str)
        
        elif type_lower in ['str', 'string', 'text', 'varchar', 'char']:
            return self._parse_str(value_str)
        
        else:
            raise ValueError(f"Type non supporté: {sql_type}")
    
    def _has_quotes(self, value_str: str) -> bool:
        """Vérifie si la valeur est entourée de guillemets"""
        return ((value_str.startswith("'") and value_str.endswith("'")) or 
                (value_str.startswith('"') and value_str.endswith('"')))
    
    def _remove_quotes(self, value_str: str) -> str:
        """Enlève les guillemets d'une valeur"""
        if self._has_quotes(value_str):
            return value_str[1:-1]
        return value_str
    
    def _parse_int(self, value_str: str) -> int:
        """Parse un entier - NE DOIT PAS avoir de guillemets"""
        if self._has_quotes(value_str):
            raise ValueError(f"Les entiers ne doivent pas être entre guillemets: {value_str}")
        
        try:
            return int(value_str)
        except ValueError:
            raise ValueError(f"Format entier invalide: '{value_str}'")
    
    def _parse_float(self, value_str: str) -> float:
        """Parse un flottant - NE DOIT PAS avoir de guillemets"""
        if self._has_quotes(value_str):
            raise ValueError(f"Les nombres flottants ne doivent pas être entre guillemets: {value_str}")
        
        try:
            return float(value_str)
        except ValueError:
            raise ValueError(f"Format flottant invalide: '{value_str}'")
    
    def _parse_bool(self, value_str: str) -> bool:
        """Parse un booléen - NE DOIT PAS avoir de guillemets"""
        if self._has_quotes(value_str):
            raise ValueError(f"Les booléens ne doivent pas être entre guillemets: {value_str}")
        
        value_upper = value_str.upper()
        
        if value_upper in ['TRUE']:
            return True
        elif value_upper in ['FALSE']:
            return False
        else:
            raise ValueError(f"Format booléen invalide: '{value_str}' (attendu: TRUE ou FALSE)")
    
    def _parse_datetime(self, value_str: str) -> str:
        """Parse un datetime - DOIT avoir des guillemets"""
        if not self._has_quotes(value_str):
            raise ValueError(f"Les datetime doivent être entre guillemets: {value_str} (ex: '{value_str}')")
        
        # Enlever les guillemets
        clean_value = self._remove_quotes(value_str)
        
        try:
            # Format: YYYY-MM-DD HH:MM:SS
            dt = datetime.strptime(clean_value, '%Y-%m-%d %H:%M:%S')
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except ValueError:
            try:
                # Format: YYYY-MM-DD (ajouter 00:00:00)
                dt = datetime.strptime(clean_value, '%Y-%m-%d')
                return dt.strftime('%Y-%m-%d %H:%M:%S')
            except ValueError:
                raise ValueError(f"Format datetime invalide: {value_str} (attendu: 'YYYY-MM-DD HH:MM:SS')")
    
    def _parse_date(self, value_str: str) -> str:
        """Parse une date - DOIT avoir des guillemets"""
        if not self._has_quotes(value_str):
            raise ValueError(f"Les dates doivent être entre guillemets: {value_str} (ex: '{value_str}')")
        
        # Enlever les guillemets
        clean_value = self._remove_quotes(value_str)
        
        try:
            # Format: YYYY-MM-DD
            dt = datetime.strptime(clean_value, '%Y-%m-%d')
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            raise ValueError(f"Format date invalide: {value_str} (attendu: 'YYYY-MM-DD')")
    
    def _parse_time(self, value_str: str) -> str:
        """Parse un time - DOIT avoir des guillemets"""
        if not self._has_quotes(value_str):
            raise ValueError(f"Les times doivent être entre guillemets: {value_str} (ex: '{value_str}')")
        
        # Enlever les guillemets
        clean_value = self._remove_quotes(value_str)
        
        try:
            # Format: HH:MM:SS
            t = datetime.strptime(clean_value, '%H:%M:%S')
            return t.strftime('%H:%M:%S')
        except ValueError:
            try:
                # Format: HH:MM
                t = datetime.strptime(clean_value, '%H:%M')
                return t.strftime('%H:%M:00')
            except ValueError:
                raise ValueError(f"Format time invalide: {value_str} (attendu: 'HH:MM:SS')")
    
    def _parse_str(self, value_str: str) -> str:
        """Parse une chaîne - DOIT avoir des guillemets"""
        if not self._has_quotes(value_str):
            raise ValueError(f"Les chaînes de caractères doivent être entre guillemets: {value_str} (ex: '{value_str}')")
        
        # Enlever les guillemets et retourner la valeur propre
        return self._remove_quotes(value_str)