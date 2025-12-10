"""Parser pour INSERT, UPDATE, DELETE"""

import re
from typing import Dict, Any, List
from error.exceptions import QueryError

class CRUDParser:
    """Parse les requêtes CRUD (INSERT, UPDATE, DELETE)"""
    
    def __init__(self, query: str):
        self._query = query.strip()
    
    def parse(self) -> Dict[str, Any]:
        """Route vers le bon parser"""
        first_word = self._query.split()[0].upper()
        
        if first_word == 'INSERT':
            return self._parse_insert()
        elif first_word == 'UPDATE':
            return self._parse_update()
        elif first_word == 'DELETE':
            return self._parse_delete()
        else:
            raise QueryError(f"Type CRUD non supporté: {first_word}")
    
    def _parse_insert(self) -> Dict[str, Any]:
        """Parse INSERT INTO table (...) VALUES (...)"""
        # Pattern: INSERT INTO table (col1, col2) VALUES (val1, val2), (val3, val4)
        match = re.match(
            r'INSERT\s+INTO\s+(\w+)\s*\((.+?)\)\s+VALUES\s+(.+)',
            self._query,
            re.IGNORECASE | re.DOTALL
        )
        
        if not match:
            raise QueryError("Syntaxe: INSERT INTO table (col1, col2) VALUES (val1, val2)")
        
        table_name = match.group(1)
        columns = [col.strip() for col in match.group(2).split(',')]
        values_str = match.group(3).strip()
        
        # Parser les tuples de valeurs
        data = []
        tuples = self._extract_value_tuples(values_str)
        
        for tuple_str in tuples:
            values = self._parse_values(tuple_str)
            if len(values) != len(columns):
                raise QueryError(f"Nombre de valeurs ({len(values)}) != nombre de colonnes ({len(columns)})")
            
            row = {col: val for col, val in zip(columns, values)}
            data.append(row)
        
        return {
            'type': 'INSERT',
            'table_name': table_name,
            'data': data
        }
    
    def _parse_update(self) -> Dict[str, Any]:
        """Parse UPDATE table SET col1=val1 WHERE ..."""
        # Extraire table, SET et WHERE
        match = re.match(
            r'UPDATE\s+(\w+)\s+SET\s+(.+?)(?:\s+WHERE\s+(.+))?$',
            self._query,
            re.IGNORECASE | re.DOTALL
        )
        
        if not match:
            raise QueryError("Syntaxe: UPDATE table SET col1=val1 WHERE condition")
        
        table_name = match.group(1)
        set_clause = match.group(2)
        where_clause = match.group(3)
        
        # Parser les assignations
        assignments = []
        for assignment in self._split_assignments(set_clause):
            assign_match = re.match(r'(\w+)\s*=\s*(.+)', assignment.strip())
            if assign_match:
                assignments.append({
                    'column': assign_match.group(1),
                    'value': assign_match.group(2).strip()  # Garde la valeur brute (avec guillemets si présents)
                })
        
        result = {
            'type': 'UPDATE',
            'table_name': table_name,
            'assignments': assignments
        }
        
        if where_clause:
            from .select_parser import SelectParser
            parser = SelectParser('SELECT')
            result['where'] = parser._parse_condition(where_clause)
        return result
    
    def _parse_delete(self) -> Dict[str, Any]:
        """Parse DELETE FROM table WHERE ..."""
        match = re.match(
            r'DELETE\s+FROM\s+(\w+)(?:\s+WHERE\s+(.+))?$',
            self._query,
            re.IGNORECASE
        )
        
        if not match:
            raise QueryError("Syntaxe: DELETE FROM table WHERE condition")
        
        table_name = match.group(1)
        where_clause = match.group(2)
        
        result = {
            'type': 'DELETE',
            'table_name': table_name,
            'requires_confirmation': where_clause is None
        }
        
        if where_clause:
            from .select_parser import SelectParser
            parser = SelectParser('SELECT')
            result['where'] = parser._parse_condition(where_clause)
        
        return result
    
    def _extract_value_tuples(self, values_str: str) -> List[str]:
        """Extrait les tuples de valeurs en gérant les guillemets et parenthèses"""
        tuples = []
        current = ''
        depth = 0
        in_quotes = False
        quote_char = None
        
        for char in values_str:
            if char in ['"', "'"]:
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
                current += char
            elif not in_quotes:
                if char == '(':
                    depth += 1
                    if depth > 1:
                        current += char
                elif char == ')':
                    depth -= 1
                    if depth == 0:
                        tuples.append(current.strip())
                        current = ''
                    else:
                        current += char
                elif char == ',' and depth == 0:
                    # Virgule entre tuples, on ignore
                    continue
                else:
                    current += char
            else:
                current += char
        
        return tuples
    
    def _split_assignments(self, set_clause: str) -> List[str]:
        """Sépare les assignations en gérant les guillemets"""
        assignments = []
        current = ''
        in_quotes = False
        quote_char = None
        
        for char in set_clause:
            if char in ['"', "'"]:
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
                current += char
            elif char == ',' and not in_quotes:
                assignments.append(current.strip())
                current = ''
            else:
                current += char
        
        if current.strip():
            assignments.append(current.strip())
        
        return assignments
    
    def _parse_values(self, values_str: str) -> List[str]:
        """Parse une liste de valeurs et retourne les valeurs brutes (avec guillemets préservés)"""
        values = []
        current = ''
        in_quotes = False
        quote_char = None
        
        for char in values_str:
            if char in ['"', "'"]:
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
                current += char
            elif char == ',' and not in_quotes:
                value = current.strip()
                if value:
                    values.append(value)  # Garde la valeur brute (ex: 'Alice', 42, TRUE)
                current = ''
            else:
                current += char
        
        # Dernière valeur
        if current.strip():
            values.append(current.strip())
        
        return values