"""Modèle User"""

class User:
    """Représente un utilisateur du système"""
    
    def __init__(self, username: str, password: str = None, user_id: int = None, role: str = 'user'):
        self._username = username
        self._password = password
        self._user_id = user_id
        self._role = role
    
    @property
    def username(self) -> str:
        return self._username
    
    @property
    def password(self) -> str:
        return self._password
    
    @property
    def user_id(self) -> int:
        return self._user_id
    
    @user_id.setter
    def user_id(self, value: int):
        self._user_id = value
    
    @property
    def role(self) -> str:
        return self._role
    
    @role.setter
    def role(self, value: str):
        self._role = value
    
    def __repr__(self):
        return f"User(username='{self._username}', role='{self._role}')"