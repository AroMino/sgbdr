"""Gestion des requêtes SQL"""

from parsers.parser import Parser
from error.exceptions import QueryError

class Query:
    """Représente une requête SQL"""
    
    # Requêtes qui nécessitent une sauvegarde
    SAVE_REQUIRED = {
        'CREATE DATABASE', 'CREATE TABLE', 'CREATE USER', 'CREATE ROLE',
        'INSERT', 'UPDATE', 'DELETE',
        'ALTER TABLE', 'DROP TABLE', 'DROP DATABASE', 'DROP ROLE',
        'GRANT', 'REVOKE'
    }
    
    def __init__(self, session, query_str: str):
        self._session = session
        self._query_str = query_str.strip()
        self._parsed = None
    
    @property
    def query_str(self) -> str:
        return self._query_str
    
    @property
    def parsed(self) -> dict:
        return self._parsed
    
    def parse(self):
        """Parse la requête"""
        try:
            parser = Parser(self._query_str)
            self._parsed = parser.parse()
        except Exception as e:
            raise QueryError(f"Erreur de syntaxe: {e}")
    
    def requires_save(self) -> bool:
        """Vérifie si la requête nécessite une sauvegarde"""
        return self._parsed and self._parsed.get('type') in self.SAVE_REQUIRED
    
    def execute(self):
        """Exécute la requête"""
        if not self._parsed:
            raise QueryError("La requête n'a pas été parsée")
        
        query_type = self._parsed.get('type')
        engine = self._session.engine
        if query_type == 'EXIT':
            self._session.state = False
        
        elif query_type == 'CLEAR':
            import os
            os.system('clear' if os.name != 'nt' else 'cls')
        
        elif query_type == 'USE':
            self._session.database = self._parsed['database_name']
        
        elif query_type == 'SELECT':
            engine.select(self._parsed)
        
        elif query_type == 'INSERT':
            engine.insert(self._parsed)
        
        elif query_type == 'UPDATE':
            engine.update(self._parsed)
        
        elif query_type == 'DELETE':
            engine.delete(self._parsed)
        
        elif query_type == 'CREATE DATABASE':
            engine.create_database(self._parsed)
        
        elif query_type == 'CREATE TABLE':
            engine.create_table(self._parsed)
        
        elif query_type == 'CREATE USER':
            engine.create_user(self._parsed)
        
        elif query_type == 'CREATE ROLE':
            engine.create_role(self._parsed)
        
        elif query_type == 'DROP ROLE':
            engine.drop_role(self._parsed)
        
        elif query_type == 'DROP DATABASE':
            engine.drop_database(self._parsed)
        
        elif query_type == 'DROP TABLE':
            engine.drop_table(self._parsed)
        
        elif query_type == 'ALTER TABLE':
            engine.alter_table(self._parsed)
        
        elif query_type == 'GRANT':
            engine.grant(self._parsed)
        
        elif query_type == 'REVOKE':
            engine.revoke(self._parsed)
        
        elif query_type == 'SHOW DATABASES':
            engine.show_databases()
        
        elif query_type == 'SHOW TABLES':
            engine.show_tables()
        
        elif query_type == 'SHOW ROLES':
            engine.show_roles(self._parsed.get('role_name'))

        elif query_type == 'SHOW CONSTRAINTS':
            engine.show_constraints(self._parsed['table_name'])
        
        elif query_type == 'DESCRIBE':
            engine.describe_table(self._parsed['table_name'])
        
        else:
            raise QueryError(f"Type de requête non supporté: {query_type}")