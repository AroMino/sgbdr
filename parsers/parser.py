"""Parser principal - Router vers les parsers spécialisés"""

import re
from .select_parser import SelectParser
from .crud_parser import CRUDParser
from .ddl_parser import DDLParser
from .role_parser import RoleParser
from error.exceptions import QueryError

class Parser:
    """Parser principal qui route vers les parsers spécialisés"""
    
    # Mots-clés SQL
    KEYWORDS = {
        'SELECT', 'INSERT', 'UPDATE', 'DELETE',
        'CREATE', 'ALTER', 'DROP',
        'GRANT', 'REVOKE',
        'SHOW', 'DESCRIBE', 'DESC',
        'USE', 'EXIT', 'QUIT', 'CLEAR'
    }
    
    def __init__(self, query: str):
        self._query = query.strip()
        self._normalized = self._normalize_query()
    
    def _normalize_query(self) -> str:
        """Normalise la requête (retire espaces multiples, etc.)"""
        # Remplacer les espaces multiples par un seul
        normalized = re.sub(r'\s+', ' ', self._query)
        return normalized.strip()
    
    def parse(self) -> dict:
        """Parse la requête et retourne un dictionnaire structuré"""
        if not self._normalized:
            raise QueryError("Requête vide")
        
        # Détecter le type de requête
        first_word = self._normalized.split()[0].upper()
        
        # Commandes système
        if first_word in ['EXIT', 'QUIT']:
            return {'type': 'EXIT'}
        
        if first_word == 'CLEAR':
            return {'type': 'CLEAR'}
        
        if first_word == 'USE':
            return self._parse_use()
        
        if first_word == 'SHOW':
            return self._parse_show()
        
        if first_word in ['DESCRIBE', 'DESC']:
            return self._parse_describe()
        
        # SELECT
        if first_word == 'SELECT':
            parser = SelectParser(self._normalized)
            return parser.parse()
        
        # INSERT, UPDATE, DELETE
        if first_word in ['INSERT', 'UPDATE', 'DELETE']:
            parser = CRUDParser(self._normalized)
            return parser.parse()
        
        # CREATE, ALTER, DROP
        if first_word in ['CREATE', 'ALTER', 'DROP']:
            parser = DDLParser(self._normalized)
            return parser.parse()
        
        # GRANT, REVOKE
        if first_word in ['GRANT', 'REVOKE']:
            parser = RoleParser(self._normalized)
            return parser.parse()
        
        raise QueryError(f"Type de requête non reconnu: {first_word}")
    
    def _parse_use(self) -> dict:
        """Parse USE database"""
        match = re.match(r'USE\s+(\w+)', self._normalized, re.IGNORECASE)
        if not match:
            raise QueryError("Syntaxe: USE database_name")
        
        return {
            'type': 'USE',
            'database_name': match.group(1)
        }
    
    def _parse_show(self) -> dict:
        """Parse SHOW DATABASES/TABLES/ROLES"""
        match = re.match(r'SHOW\s+(\w+)(?:\s+(\w+))?', self._normalized, re.IGNORECASE)
        if not match:
            raise QueryError("Syntaxe: SHOW DATABASES|TABLES|ROLES [role_name]")
        
        show_type = match.group(1).upper()
        
        if show_type == 'DATABASES':
            return {'type': 'SHOW DATABASES'}
        
        elif show_type == 'TABLES':
            return {'type': 'SHOW TABLES'}
        
        elif show_type == 'ROLES':
            role_name = match.group(2)
            return {
                'type': 'SHOW ROLES',
                'role_name': role_name
            }
        
        else:
            raise QueryError(f"SHOW {show_type} non supporté")
    
    def _parse_describe(self) -> dict:
        """Parse DESCRIBE table"""
        match = re.match(r'(?:DESCRIBE|DESC)\s+(\w+)', self._normalized, re.IGNORECASE)
        if not match:
            raise QueryError("Syntaxe: DESCRIBE table_name")
        
        return {
            'type': 'DESCRIBE',
            'table_name': match.group(1)
        }
    
    def _parse_show(self) -> dict:
        """Parse SHOW DATABASES/TABLES/ROLES/CONSTRAINTS"""
        match = re.match(r'SHOW\s+(\w+)(?:\s+(?:FROM|FOR|IN)\s+(\w+))?', self._normalized, re.IGNORECASE)
        if not match:
            raise QueryError("Syntaxe: SHOW DATABASES|TABLES|ROLES|CONSTRAINTS [FROM table]")
        
        show_type = match.group(1).upper()
        target = match.group(2)
        
        if show_type == 'DATABASES':
            return {'type': 'SHOW DATABASES'}
        
        elif show_type == 'TABLES':
            return {'type': 'SHOW TABLES'}
        
        elif show_type == 'ROLES':
            return {'type': 'SHOW ROLES', 'role_name': target}
        
        elif show_type == 'CONSTRAINTS':
            if not target:
                raise QueryError("Syntaxe: SHOW CONSTRAINTS FROM table_name")
            return {'type': 'SHOW CONSTRAINTS', 'table_name': target}
        
        else:
            raise QueryError(f"SHOW {show_type} non supporté")