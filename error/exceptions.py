"""Exceptions personnalisées pour le SGBDR"""

class QueryError(Exception):
    """Erreur de syntaxe ou d'exécution de requête"""
    
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)
    
    def __str__(self):
        return f"QueryError: {self.message}"


class DatabaseNotFoundError(Exception):
    """Base de données introuvable"""
    
    def __init__(self, database_name: str):
        self.database_name = database_name
        self.message = f"Base de données '{database_name}' introuvable"
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class TableNotFoundError(Exception):
    """Table introuvable"""
    
    def __init__(self, table_name: str):
        self.table_name = table_name
        self.message = f"Table '{table_name}' introuvable"
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class ColumnNotFoundError(Exception):
    """Colonne introuvable"""
    
    def __init__(self, column_name: str, table_name: str = None):
        self.column_name = column_name
        self.table_name = table_name
        
        if table_name:
            self.message = f"Colonne '{column_name}' introuvable dans la table '{table_name}'"
        else:
            self.message = f"Colonne '{column_name}' introuvable"
        
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class ConstraintViolationError(Exception):
    """Violation de contrainte"""
    
    def __init__(self, constraint_type: str, message: str = None):
        self.constraint_type = constraint_type
        
        if message:
            self.message = f"Violation de contrainte {constraint_type}: {message}"
        else:
            self.message = f"Violation de contrainte {constraint_type}"
        
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class PermissionDeniedError(Exception):
    """Permission refusée"""
    
    def __init__(self, username: str, privilege: str, object_type: str, object_name: str, message: str = None):
        self.username = username
        self.privilege = privilege
        self.object_type = object_type
        self.object_name = object_name
        
        if message:
            self.message = message
        else:
            self.message = (
                f"Permission refusée: l'utilisateur '{username}' "
                f"n'a pas le privilège '{privilege}' sur {object_type} '{object_name}'"
            )
        
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class TypeMismatchError(Exception):
    """Type de données incompatible"""
    
    def __init__(self, column_name: str, expected_type: str, value: any):
        self.column_name = column_name
        self.expected_type = expected_type
        self.value = value
        
        self.message = (
            f"Type incompatible pour la colonne '{column_name}': "
            f"attendu '{expected_type}', reçu '{type(value).__name__}' (valeur: {value})"
        )
        
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class AuthenticationError(Exception):
    """Erreur d'authentification"""
    
    def __init__(self, message: str):
        self.message = f"Authentification échouée: {message}"
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class RoleNotFoundError(Exception):
    """Rôle introuvable"""
    
    def __init__(self, role_name: str):
        self.role_name = role_name
        self.message = f"Rôle '{role_name}' introuvable"
        super().__init__(self.message)
    
    def __str__(self):
        return self.message


class AlterError(Exception):
    """Erreur lors d'une opération ALTER"""
    
    def __init__(self, message: str):
        self.message = f"Erreur ALTER: {message}"
        super().__init__(self.message)
    
    def __str__(self):
        return self.message