"""Modèle Role et gestion des permissions"""

import pandas as pd
from typing import Set, List
from error.exceptions import PermissionDeniedError, RoleNotFoundError

class Permission:
    """Représente une permission"""
    
    # Types de privilèges
    SELECT = 'SELECT'
    INSERT = 'INSERT'
    UPDATE = 'UPDATE'
    DELETE = 'DELETE'
    CREATE = 'CREATE'
    DROP = 'DROP'
    ALTER = 'ALTER'
    GRANT = 'GRANT'
    ALL = 'ALL'
    
    VALID_PRIVILEGES = {SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, GRANT, ALL}
    
    def __init__(self, privilege: str, object_type: str, object_name: str):
        if privilege.upper() not in self.VALID_PRIVILEGES:
            raise ValueError(f"Privilège invalide: {privilege}")
        
        self.privilege = privilege.upper()
        self.object_type = object_type.upper()
        self.object_name = object_name
    
    def matches(self, privilege: str, object_type: str, object_name: str) -> bool:
        """Vérifie si cette permission correspond à la demande"""
        if self.privilege == self.ALL:
            return (self.object_type == object_type.upper() and 
                   (self.object_name == object_name or self.object_name == '*'))
        
        return (self.privilege == privilege.upper() and
                self.object_type == object_type.upper() and
                (self.object_name == object_name or self.object_name == '*'))
    
    def __repr__(self):
        return f"{self.privilege} ON {self.object_type} {self.object_name}"


class Role:
    """Représente un rôle avec ses permissions"""
    
    # Rôles système
    ADMIN = 'admin'
    USER = 'user'
    READONLY = 'readonly'
    
    def __init__(self, name: str, description: str = '', is_system: bool = False):
        self.name = name.lower()
        self.description = description
        self.is_system = is_system
        self.permissions: Set[str] = set()
    
    def add_permission(self, privilege: str, object_type: str, object_name: str):
        """Ajoute une permission"""
        perm_str = f"{privilege.upper()}:{object_type.upper()}:{object_name}"
        self.permissions.add(perm_str)
    
    def remove_permission(self, privilege: str, object_type: str, object_name: str):
        """Retire une permission"""
        perm_str = f"{privilege.upper()}:{object_type.upper()}:{object_name}"
        self.permissions.discard(perm_str)
    
    def has_permission(self, privilege: str, object_type: str, object_name: str) -> bool:
        """Vérifie si le rôle a une permission"""
        # Vérifier permission exacte
        perm_str = f"{privilege.upper()}:{object_type.upper()}:{object_name}"
        if perm_str in self.permissions:
            return True
        
        # Vérifier avec wildcard
        wildcard_str = f"{privilege.upper()}:{object_type.upper()}:*"
        if wildcard_str in self.permissions:
            return True
        
        # Vérifier ALL
        all_str = f"ALL:{object_type.upper()}:{object_name}"
        if all_str in self.permissions:
            return True
        
        all_wildcard = f"ALL:{object_type.upper()}:*"
        if all_wildcard in self.permissions:
            return True
        
        return False


class RoleManager:
    """Gestionnaire des rôles"""
    
    def __init__(self, metadata):
        self._metadata = metadata
        self._roles = {}
        self._user_roles = {}
        self._load_roles()
    
    def _load_roles(self):
        """Charge les rôles depuis les métadonnées"""
        # Charger les rôles
        if hasattr(self._metadata, 'roles') and not self._metadata.roles.data.empty:
            for _, row in self._metadata.roles.data.iterrows():
                role = Role(row['name'], row.get('description', ''), row.get('is_system', False))
                self._roles[role.name] = role
        
        # Charger les permissions
        if hasattr(self._metadata, 'role_permissions') and not self._metadata.role_permissions.data.empty:
            for _, row in self._metadata.role_permissions.data.iterrows():
                role_name = row['role_name']
                if role_name in self._roles:
                    self._roles[role_name].add_permission(
                        row['privilege'],
                        row['object_type'],
                        row['object_name']
                    )
        
        # Charger les assignations utilisateur-rôle
        if hasattr(self._metadata, 'user_roles') and not self._metadata.user_roles.data.empty:
            for _, row in self._metadata.user_roles.data.iterrows():
                username = row['username']
                role_name = row['role_name']
                if username not in self._user_roles:
                    self._user_roles[username] = set()
                self._user_roles[username].add(role_name)
    
    def create_role(self, name: str, description: str = '') -> Role:
        """Crée un nouveau rôle"""
        if name in self._roles:
            raise ValueError(f"Le rôle '{name}' existe déjà")
        
        role = Role(name, description, is_system=False)
        self._roles[name] = role
        
        # Ajouter aux métadonnées
        new_role = pd.DataFrame([{
            'name': name,
            'description': description,
            'is_system': False
        }])
        self._metadata.roles.data = pd.concat([self._metadata.roles.data, new_role], ignore_index=True)
        
        return role
    
    def drop_role(self, name: str):
        """Supprime un rôle"""
        if name not in self._roles:
            raise RoleNotFoundError(name)
        
        role = self._roles[name]
        if role.is_system:
            raise PermissionDeniedError(
                'system', 'DROP', 'ROLE', name,
                "Les rôles système ne peuvent pas être supprimés"
            )
        
        # Retirer des métadonnées
        self._metadata.roles.data = self._metadata.roles.data[
            self._metadata.roles.data['name'] != name
        ]
        
        # Retirer les permissions
        self._metadata.role_permissions.data = self._metadata.role_permissions.data[
            self._metadata.role_permissions.data['role_name'] != name
        ]
        
        # Retirer des utilisateurs
        self._metadata.user_roles.data = self._metadata.user_roles.data[
            self._metadata.user_roles.data['role_name'] != name
        ]
        
        for username in list(self._user_roles.keys()):
            self._user_roles[username].discard(name)
        
        del self._roles[name]
    
    def grant_permission(self, role_name: str, privilege: str, object_type: str, object_name: str):
        """Accorde une permission à un rôle"""
        if role_name not in self._roles:
            raise RoleNotFoundError(role_name)
        
        role = self._roles[role_name]
        role.add_permission(privilege, object_type, object_name)
        
        # Ajouter aux métadonnées
        new_perm = pd.DataFrame([{
            'role_name': role_name,
            'privilege': privilege.upper(),
            'object_type': object_type.upper(),
            'object_name': object_name
        }])
        self._metadata.role_permissions.data = pd.concat(
            [self._metadata.role_permissions.data, new_perm], 
            ignore_index=True
        )
    
    def revoke_permission(self, role_name: str, privilege: str, object_type: str, object_name: str):
        """Révoque une permission d'un rôle"""
        if role_name not in self._roles:
            raise RoleNotFoundError(role_name)
        
        role = self._roles[role_name]
        role.remove_permission(privilege, object_type, object_name)
        
        # Retirer des métadonnées
        self._metadata.role_permissions.data = self._metadata.role_permissions.data[
            ~((self._metadata.role_permissions.data['role_name'] == role_name) &
              (self._metadata.role_permissions.data['privilege'] == privilege.upper()) &
              (self._metadata.role_permissions.data['object_type'] == object_type.upper()) &
              (self._metadata.role_permissions.data['object_name'] == object_name))
        ]
    
    def assign_role_to_user(self, username: str, role_name: str):
        """Assigne un rôle à un utilisateur"""
        if role_name not in self._roles:
            raise RoleNotFoundError(role_name)
        
        if username not in self._user_roles:
            self._user_roles[username] = set()
        
        self._user_roles[username].add(role_name)
        
        # Ajouter aux métadonnées
        new_assignment = pd.DataFrame([{
            'username': username,
            'role_name': role_name
        }])
        self._metadata.user_roles.data = pd.concat(
            [self._metadata.user_roles.data, new_assignment],
            ignore_index=True
        )
    
    def revoke_role_from_user(self, username: str, role_name: str):
        """Révoque un rôle d'un utilisateur"""
        if username in self._user_roles:
            self._user_roles[username].discard(role_name)
        
        # Retirer des métadonnées
        self._metadata.user_roles.data = self._metadata.user_roles.data[
            ~((self._metadata.user_roles.data['username'] == username) &
              (self._metadata.user_roles.data['role_name'] == role_name))
        ]
    
    def has_permission(self, username: str, privilege: str, object_type: str, object_name: str) -> bool:
        """Vérifie si un utilisateur a une permission"""
        if username not in self._user_roles:
            return False
        
        for role_name in self._user_roles[username]:
            if role_name in self._roles:
                if self._roles[role_name].has_permission(privilege, object_type, object_name):
                    return True
        
        return False
    
    def get_user_roles(self, username: str) -> List[str]:
        """Retourne les rôles d'un utilisateur"""
        return list(self._user_roles.get(username, set()))
    
    def get_role(self, name: str) -> Role:
        """Retourne un rôle"""
        if name not in self._roles:
            raise RoleNotFoundError(name)
        return self._roles[name]
    
    def list_roles(self) -> List[Role]:
        """Liste tous les rôles"""
        return list(self._roles.values())