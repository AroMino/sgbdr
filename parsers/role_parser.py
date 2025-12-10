"""Parser pour GRANT et REVOKE"""

import re
from typing import Dict, Any, List
from error.exceptions import QueryError

class RoleParser:
    """Parse les requêtes GRANT et REVOKE"""
    
    def __init__(self, query: str):
        self._query = query.strip()
    
    def parse(self) -> Dict[str, Any]:
        """Route vers le bon parser"""
        first_word = self._query.split()[0].upper()
        
        if first_word == 'GRANT':
            return self._parse_grant()
        elif first_word == 'REVOKE':
            return self._parse_revoke()
        else:
            raise QueryError(f"Commande non supportée: {first_word}")
    
    def _parse_grant(self) -> Dict[str, Any]:
        """Parse GRANT
        
        Formats supportés:
        1. GRANT role_name TO username
        2. GRANT privilege1, privilege2 ON object_type object_name TO role_name
        3. GRANT ALL ON object_type object_name TO role_name
        """
        
        # Format 1: GRANT role_name TO username (assigner un rôle à un utilisateur)
        role_assignment_match = re.match(
            r'GRANT\s+(\w+)\s+TO\s+(\w+)',
            self._query,
            re.IGNORECASE
        )
        
        if role_assignment_match:
            return {
                'type': 'GRANT',
                'grant_type': 'ROLE',
                'role_name': role_assignment_match.group(1),
                'username': role_assignment_match.group(2)
            }
        
        # Format 2 & 3: GRANT privileges ON object TO role (donner des permissions à un rôle)
        permission_match = re.match(
            r'GRANT\s+(.+?)\s+ON\s+(TABLE|DATABASE)\s+(.+?)\s+TO\s+(\w+)',
            self._query,
            re.IGNORECASE
        )
        
        if permission_match:
            privileges_str = permission_match.group(1).strip()
            object_type = permission_match.group(2).upper()
            object_name = permission_match.group(3).strip()
            role_name = permission_match.group(4)
            
            # Parser les privilèges
            if privileges_str.upper() == 'ALL' or privileges_str.upper() == 'ALL PRIVILEGES':
                privileges = ['ALL']
            else:
                privileges = [priv.strip().upper() for priv in privileges_str.split(',')]
            
            # Valider les privilèges
            valid_privileges = {'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER', 'GRANT', 'ALL'}
            for priv in privileges:
                if priv not in valid_privileges:
                    raise QueryError(f"Privilège invalide: {priv}")
            
            return {
                'type': 'GRANT',
                'grant_type': 'PERMISSION',
                'privileges': privileges,
                'object_type': object_type,
                'object_name': object_name,
                'role_name': role_name
            }
        
        raise QueryError(
            "Syntaxe: GRANT role_name TO username "
            "OU GRANT privilege1, privilege2 ON TABLE|DATABASE object_name TO role_name"
        )
    
    def _parse_revoke(self) -> Dict[str, Any]:
        """Parse REVOKE
        
        Formats supportés:
        1. REVOKE role_name FROM username
        2. REVOKE privilege1, privilege2 ON object_type object_name FROM role_name
        3. REVOKE ALL ON object_type object_name FROM role_name
        """
        
        # Format 1: REVOKE role_name FROM username (révoquer un rôle d'un utilisateur)
        role_revocation_match = re.match(
            r'REVOKE\s+(\w+)\s+FROM\s+(\w+)',
            self._query,
            re.IGNORECASE
        )
        
        if role_revocation_match:
            return {
                'type': 'REVOKE',
                'revoke_type': 'ROLE',
                'role_name': role_revocation_match.group(1),
                'username': role_revocation_match.group(2)
            }
        
        # Format 2 & 3: REVOKE privileges ON object FROM role (retirer des permissions d'un rôle)
        permission_match = re.match(
            r'REVOKE\s+(.+?)\s+ON\s+(TABLE|DATABASE)\s+(.+?)\s+FROM\s+(\w+)',
            self._query,
            re.IGNORECASE
        )
        
        if permission_match:
            privileges_str = permission_match.group(1).strip()
            object_type = permission_match.group(2).upper()
            object_name = permission_match.group(3).strip()
            role_name = permission_match.group(4)
            
            # Parser les privilèges
            if privileges_str.upper() == 'ALL' or privileges_str.upper() == 'ALL PRIVILEGES':
                privileges = ['ALL']
            else:
                privileges = [priv.strip().upper() for priv in privileges_str.split(',')]
            
            # Valider les privilèges
            valid_privileges = {'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER', 'GRANT', 'ALL'}
            for priv in privileges:
                if priv not in valid_privileges:
                    raise QueryError(f"Privilège invalide: {priv}")
            
            return {
                'type': 'REVOKE',
                'revoke_type': 'PERMISSION',
                'privileges': privileges,
                'object_type': object_type,
                'object_name': object_name,
                'role_name': role_name
            }
        
        raise QueryError(
            "Syntaxe: REVOKE role_name FROM username "
            "OU REVOKE privilege1, privilege2 ON TABLE|DATABASE object_name FROM role_name"
        )