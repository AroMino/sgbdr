"""Parser pour CREATE, ALTER, DROP"""

import re
from typing import Dict, Any, List
from error.exceptions import QueryError
from utils.type_validator import TypeValidator
from utils.value_parser import ValueParser

class DDLParser:
    """Parse les requêtes DDL (CREATE, ALTER, DROP)"""
    
    def __init__(self, query: str):
        self._query = query.strip()
        self._type_validator = TypeValidator()
        self._value_parser = ValueParser()
    
    def parse(self) -> Dict[str, Any]:
        """Route vers le bon parser"""
        match = re.match(r'(CREATE|ALTER|DROP)\s+(\w+)', self._query, re.IGNORECASE)
        if not match:
            raise QueryError("Syntaxe DDL invalide")
        
        command = match.group(1).upper()
        object_type = match.group(2).upper()
        
        if command == 'CREATE':
            if object_type == 'DATABASE':
                return self._parse_create_database()
            elif object_type == 'TABLE':
                return self._parse_create_table()
            elif object_type == 'USER':
                return self._parse_create_user()
            elif object_type == 'ROLE':
                return self._parse_create_role()
        
        elif command == 'ALTER':
            if object_type == 'TABLE':
                return self._parse_alter_table()
        
        elif command == 'DROP':
            if object_type == 'ROLE':
                return self._parse_drop_role()
            elif object_type == 'DATABASE':
                return self._parse_drop_database()
            elif object_type == 'TABLE':
                return self._parse_drop_table()
        
        raise QueryError(f"{command} {object_type} non supporté")
    
    def _parse_create_database(self) -> Dict[str, Any]:
        """Parse CREATE DATABASE"""
        match = re.match(r'CREATE\s+DATABASE\s+(\w+)', self._query, re.IGNORECASE)
        if not match:
            raise QueryError("Syntaxe: CREATE DATABASE database_name")
        
        return {
            'type': 'CREATE DATABASE',
            'database_name': match.group(1)
        }
    
    def _parse_create_table(self) -> Dict[str, Any]:
        """Parse CREATE TABLE"""
        match = re.match(
            r'CREATE\s+TABLE\s+(\w+)\s*\((.+)\)',
            self._query,
            re.IGNORECASE | re.DOTALL
        )
        
        if not match:
            raise QueryError("Syntaxe: CREATE TABLE table_name (col1 type, col2 type)")
        
        table_name = match.group(1)
        definitions = match.group(2)
        
        columns = []
        constraints = []
        
        # Séparer les définitions
        parts = self._split_definitions(definitions)
        
        for part in parts:
            part = part.strip()
            
            # Contrainte de table
            if part.upper().startswith(('PRIMARY KEY', 'UNIQUE', 'CHECK', 'FOREIGN KEY')):
                constraint = self._parse_table_constraint(part)
                constraints.append(constraint)
            else:
                # Définition de colonne
                column = self._parse_column_definition(part)
                
                # Extraire les contraintes inline (PRIMARY KEY)
                if column.get('primary_key'):
                    constraints.append({
                        'type': 'PRIMARY KEY',
                        'columns': [column['name']]
                    })
                    del column['primary_key']
                
                columns.append(column)
        
        return {
            'type': 'CREATE TABLE',
            'table_name': table_name,
            'columns': columns,
            'constraints': constraints
        }
    
    def _parse_column_definition(self, definition: str) -> Dict[str, Any]:
        """Parse une définition de colonne"""
        # Pattern: col_name type [AUTO_INCREMENT] [NOT NULL] [DEFAULT value] [PRIMARY KEY]
        parts = definition.split()
        
        if len(parts) < 2:
            raise QueryError(f"Définition de colonne invalide: {definition}")
        
        col_name = parts[0]
        col_type = parts[1].lower()
        
        # VALIDER LE TYPE DE COLONNE
        try:
            self._type_validator.validate_type_name(col_type)
        except ValueError as e:
            raise QueryError(str(e))
        
        column = {
            'name': col_name,
            'type': col_type,
            'auto_increment': False,
            'not_null': False,
            'default': None
        }
        
        definition_upper = definition.upper()
        
        # AUTO_INCREMENT
        if 'AUTO INCREMENT' in definition_upper or 'AUTO_INCREMENT' in definition_upper or 'AUTOINCREMENT' in definition_upper:
            column['auto_increment'] = True
        
        # NOT NULL
        if 'NOT NULL' in definition_upper:
            column['not_null'] = True
        
        # DEFAULT
        default_match = re.search(r'DEFAULT\s+(.+?)(?:\s+(?:PRIMARY\s+KEY|NOT\s+NULL)|$)', definition, re.IGNORECASE)
        if default_match:
            default_value = default_match.group(1).strip()
            
            # Enlever les virgules trailing si présentes
            if default_value.endswith(','):
                default_value = default_value[:-1].strip()
            
            # Valider et parser la valeur par défaut avec le type de la colonne
            try:
                # NULL
                if default_value.upper() == 'NULL':
                    column['default'] = None
                else:
                    # Parser avec ValueParser pour validation stricte
                    parsed_default = self._value_parser.parse(default_value, col_type)
                    column['default'] = parsed_default
            except ValueError as e:
                raise QueryError(f"Valeur par défaut invalide pour '{col_name}' ({col_type}): {str(e)}")
        
        # PRIMARY KEY inline
        if 'PRIMARY KEY' in definition_upper:
            column['primary_key'] = True
        
        return column
    
    def _parse_table_constraint(self, constraint: str) -> Dict[str, Any]:
        """Parse une contrainte de table"""
        constraint_upper = constraint.upper()
        
        # PRIMARY KEY (col1, col2)
        if constraint_upper.startswith('PRIMARY KEY'):
            match = re.match(r'PRIMARY\s+KEY\s*\((.+?)\)', constraint, re.IGNORECASE)
            if match:
                columns = [col.strip() for col in match.group(1).split(',')]
                return {
                    'type': 'PRIMARY KEY',
                    'columns': columns
                }
        
        # UNIQUE (col1, col2) ou UNIQUE KEY name (col1, col2)
        elif constraint_upper.startswith('UNIQUE'):
            match = re.match(r'UNIQUE(?:\s+KEY)?(?:\s+\w+)?\s*\((.+?)\)', constraint, re.IGNORECASE)
            if match:
                columns = [col.strip() for col in match.group(1).split(',')]
                return {
                    'type': 'UNIQUE',
                    'columns': columns
                }
        
        # CHECK (expression)
        elif constraint_upper.startswith('CHECK'):
            match = re.match(r'CHECK\s*\((.+?)\)', constraint, re.IGNORECASE | re.DOTALL)
            if match:
                return {
                    'type': 'CHECK',
                    'columns': [],
                    'expression': match.group(1).strip()
                }
        
        # FOREIGN KEY (col) REFERENCES table(col)
        elif constraint_upper.startswith('FOREIGN KEY'):
            match = re.match(
                r'FOREIGN\s+KEY\s*\((.+?)\)\s+REFERENCES\s+(\w+)\s*\((.+?)\)',
                constraint,
                re.IGNORECASE
            )
            if match:
                columns = [col.strip() for col in match.group(1).split(',')]
                ref_table = match.group(2)
                ref_columns = [col.strip() for col in match.group(3).split(',')]
                return {
                    'type': 'FOREIGN KEY',
                    'columns': columns,
                    'ref_table': ref_table,
                    'ref_columns': ref_columns
                }
        
        raise QueryError(f"Contrainte invalide: {constraint}")
    
    def _parse_create_user(self) -> Dict[str, Any]:
        """Parse CREATE USER"""
        match = re.match(
            r'CREATE\s+USER\s+(\w+)\s+(?:WITH\s+PASSWORD)\s+["\'](.+?)["\']',
            self._query,
            re.IGNORECASE
        )
        
        if not match:
            raise QueryError("Syntaxe: CREATE USER username WITH PASSWORD 'password'")
        
        return {
            'type': 'CREATE USER',
            'username': match.group(1),
            'password': match.group(2)
        }
    
    def _parse_create_role(self) -> Dict[str, Any]:
        """Parse CREATE ROLE"""
        match = re.match(
            r'CREATE\s+ROLE\s+(\w+)(?:\s+DESCRIPTION\s+["\'](.+?)["\'])?',
            self._query,
            re.IGNORECASE
        )
        
        if not match:
            raise QueryError("Syntaxe: CREATE ROLE role_name [DESCRIPTION 'desc']")
        
        return {
            'type': 'CREATE ROLE',
            'role_name': match.group(1),
            'description': match.group(2) or ''
        }
    
    def _parse_drop_role(self) -> Dict[str, Any]:
        """Parse DROP ROLE"""
        match = re.match(r'DROP\s+ROLE\s+(\w+)', self._query, re.IGNORECASE)
        
        if not match:
            raise QueryError("Syntaxe: DROP ROLE role_name")
        
        return {
            'type': 'DROP ROLE',
            'role_name': match.group(1)
        }
    
    def _parse_drop_database(self) -> Dict[str, Any]:
        """Parse DROP DATABASE"""
        match = re.match(r'DROP\s+DATABASE\s+(\w+)', self._query, re.IGNORECASE)
        
        if not match:
            raise QueryError("Syntaxe: DROP DATABASE database_name")
        
        return {
            'type': 'DROP DATABASE',
            'database_name': match.group(1)
        }
    
    def _parse_drop_table(self) -> Dict[str, Any]:
        """Parse DROP TABLE"""
        match = re.match(r'DROP\s+TABLE\s+(\w+)', self._query, re.IGNORECASE)
        
        if not match:
            raise QueryError("Syntaxe: DROP TABLE table_name")
        
        return {
            'type': 'DROP TABLE',
            'table_name': match.group(1)
        }
    
    def _parse_alter_table(self) -> Dict[str, Any]:
        """Parse ALTER TABLE"""
        # Pattern général: ALTER TABLE table_name action
        match = re.match(
            r'ALTER\s+TABLE\s+(\w+)\s+(.+)',
            self._query,
            re.IGNORECASE | re.DOTALL
        )
        
        if not match:
            raise QueryError("Syntaxe: ALTER TABLE table_name action")
        
        table_name = match.group(1)
        action_clause = match.group(2).strip()
        
        result = {
            'type': 'ALTER TABLE',
            'table_name': table_name
        }
        
        # ADD COLUMN
        if action_clause.upper().startswith('ADD COLUMN') or \
           (action_clause.upper().startswith('ADD ') and not action_clause.upper().startswith('ADD CONSTRAINT')):
            add_match = re.match(r'ADD(?:\s+COLUMN)?\s+(.+)', action_clause, re.IGNORECASE)
            if add_match:
                column_def = self._parse_column_definition(add_match.group(1))
                result['action'] = 'ADD COLUMN'
                result['column_def'] = column_def
                return result
        
        # DROP COLUMN
        elif action_clause.upper().startswith('DROP COLUMN') or \
             (action_clause.upper().startswith('DROP ') and not action_clause.upper().startswith('DROP CONSTRAINT')):
            drop_match = re.match(r'DROP(?:\s+COLUMN)?\s+(\w+)', action_clause, re.IGNORECASE)
            if drop_match:
                result['action'] = 'DROP COLUMN'
                result['column_name'] = drop_match.group(1)
                return result
        
        # RENAME COLUMN
        elif action_clause.upper().startswith('RENAME COLUMN'):
            rename_match = re.match(r'RENAME\s+COLUMN\s+(\w+)\s+TO\s+(\w+)', action_clause, re.IGNORECASE)
            if rename_match:
                result['action'] = 'RENAME COLUMN'
                result['old_name'] = rename_match.group(1)
                result['new_name'] = rename_match.group(2)
                return result
        
        # MODIFY COLUMN / ALTER COLUMN
        elif action_clause.upper().startswith('MODIFY COLUMN') or \
             action_clause.upper().startswith('MODIFY ') or \
             action_clause.upper().startswith('ALTER COLUMN'):
            modify_match = re.match(r'(?:MODIFY|ALTER)(?:\s+COLUMN)?\s+(.+)', action_clause, re.IGNORECASE)
            if modify_match:
                column_def = self._parse_column_definition(modify_match.group(1))
                result['action'] = 'MODIFY COLUMN'
                result['column_def'] = column_def
                return result
        
        # RENAME TO
        elif action_clause.upper().startswith('RENAME TO'):
            rename_match = re.match(r'RENAME\s+TO\s+(\w+)', action_clause, re.IGNORECASE)
            if rename_match:
                result['action'] = 'RENAME TO'
                result['new_name'] = rename_match.group(1)
                return result
        
        # ADD CONSTRAINT
        elif action_clause.upper().startswith('ADD CONSTRAINT'):
            constraint_match = re.match(r'ADD\s+CONSTRAINT\s+(.+)', action_clause, re.IGNORECASE)
            if constraint_match:
                constraint = self._parse_table_constraint(constraint_match.group(1))
                result['action'] = 'ADD CONSTRAINT'
                result['constraint'] = constraint
                return result
        
        # DROP CONSTRAINT
        elif action_clause.upper().startswith('DROP CONSTRAINT'):
            drop_match = re.match(r'DROP\s+CONSTRAINT\s+(\w+)', action_clause, re.IGNORECASE)
            if drop_match:
                result['action'] = 'DROP CONSTRAINT'
                result['constraint_name'] = drop_match.group(1)
                return result
        
        raise QueryError(f"Action ALTER TABLE non supportée: {action_clause}")
    
    def _split_definitions(self, definitions: str) -> List[str]:
        """Sépare les définitions de colonnes et contraintes en respectant les parenthèses"""
        parts = []
        current = ''
        depth = 0
        in_quotes = False
        quote_char = None
        
        for i, char in enumerate(definitions):
            # Gestion des guillemets
            if char in ['"', "'"]:
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
            
            # Gestion des parenthèses (seulement hors guillemets)
            if not in_quotes:
                if char == '(':
                    depth += 1
                elif char == ')':
                    depth -= 1
                elif char == ',' and depth == 0:
                    parts.append(current.strip())
                    current = ''
                    continue
            
            current += char
        
        if current.strip():
            parts.append(current.strip())
        
        return parts