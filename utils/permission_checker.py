"""Vérification des permissions"""

from error.exceptions import PermissionDeniedError

class PermissionChecker:
    """Vérifie les permissions des utilisateurs"""
    
    def __init__(self, role_manager):
        self._role_manager = role_manager
    
    def check_permission(self, username: str, privilege: str, object_type: str, object_name: str):
        """Vérifie si un utilisateur a une permission
        
        Lance une exception PermissionDeniedError si la permission est refusée
        """
        # Vérifier si l'utilisateur a la permission
        if not self._role_manager.has_permission(username, privilege, object_type, object_name):
            raise PermissionDeniedError(username, privilege, object_type, object_name)
    
    def has_permission(self, username: str, privilege: str, object_type: str, object_name: str) -> bool:
        """Vérifie si un utilisateur a une permission (retourne un booléen)"""
        return self._role_manager.has_permission(username, privilege, object_type, object_name)