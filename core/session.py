"""Gestion des sessions utilisateur"""

from models.user import User
from core.engine import Engine
from core.prompt import Prompt
from core.query import Query
from config import Config
from utils.authenticator import Authenticator

class Session:
    """Représente une session utilisateur"""
    
    def __init__(self, user: User, database_name: str = None):
        self._user = user
        self._config = Config()
        self._database = database_name or self._config.default_database
        self._state = True
        
        # Authentifier l'utilisateur
        auth = Authenticator(self._config)
        if not auth.authenticate(user):
            raise PermissionError(f"Authentification échouée pour '{user.username}'")
        
        # Charger le rôle de l'utilisateur
        self._user = auth.get_user_with_role(user.username)
        
        # Initialiser l'engine
        self._engine = Engine(self)
        
        print(f"\n👋 Bienvenue {self._user.username} ({self._user.role})")
        print(f"📁 Base de données: {self._database}\n")
    
    @property
    def user(self) -> User:
        return self._user
    
    @property
    def database(self) -> str:
        return self._database
    
    @database.setter
    def database(self, value: str):
        self._engine.switch_database(value)
        self._database = value
    
    @property
    def engine(self) -> Engine:
        return self._engine
    
    @property
    def config(self) -> Config:
        return self._config
    
    @property
    def state(self) -> bool:
        return self._state
    
    @state.setter
    def state(self, value: bool):
        self._state = value
    
    def run(self):
        """Lance la boucle principale de la session"""
        prompt = Prompt(self)
        
        while self._state:
            try:
                # Mettre à jour le prompt
                prompt.update()
                
                # Lire les requêtes
                queries = prompt.input()
                
                if queries:
                    for query_str in queries:
                        if query_str.strip():
                            self._execute_query(query_str)
            
            except KeyboardInterrupt:
                print("\n⚠️  Utilisez EXIT pour quitter")
            
            except Exception as e:
                print(f"❌ Erreur: {e}")
        
        print("\n👋 Session terminée")
    
    def _execute_query(self, query_str: str):
        """Exécute une requête"""
        import time
        
        try:
            start_time = time.time()
            
            query = Query(self, query_str)
            query.parse()
            query.execute()
            
            if self._config.auto_save and query.requires_save():
                self._engine.save()
            
            if self._config.show_query_time:
                elapsed = (time.time() - start_time) * 1000
                print(f"⏱️  Temps d'exécution: {elapsed:.2f}ms")
        
        except Exception as e:
            print(f"❌ {e}")