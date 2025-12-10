"""Gestion du prompt interactif"""

from prompt_toolkit import prompt as pt_prompt
from prompt_toolkit.styles import Style

class Prompt:
    """Gère l'affichage et la saisie du prompt"""
    
    INCOMPLETE_PREFIX = ">>> "
    
    def __init__(self, session):
        self._session = session
        self._style = Style.from_dict({
            'prompt': 'ansiblue bold',
            'input': 'ansiwhite'
        })
        
        self._input_buffer = ""
        self._default_prefix = self._build_prefix()
        self._current_prefix = self._default_prefix
        self._is_complete = True
        self._delimiter = ';'
    
    def _build_prefix(self) -> str:
        """Construit le préfixe du prompt"""
        return f"[{self._session.user.username}@{self._session.database}] > "
    
    def update(self):
        """Met à jour le prompt"""
        self._default_prefix = self._build_prefix()
        if self._is_complete:
            self._current_prefix = self._default_prefix
    
    def input(self) -> list:
        """Lit l'entrée utilisateur et retourne les requêtes complètes"""
        try:
            # Lire une ligne
            line = pt_prompt(
                [('class:prompt', self._current_prefix), ('class:input', '')],
                style=self._style
            )
            
            # Ajouter au buffer
            if self._input_buffer:
                self._input_buffer += " " + line.strip()
            else:
                self._input_buffer = line.strip()
            
            # Vérifier si la requête est complète
            if self._delimiter in self._input_buffer:
                # Découper sur les délimiteurs
                parts = self._input_buffer.split(self._delimiter)
                queries = [q.strip() for q in parts[:-1] if q.strip()]
                
                # Garder le reste dans le buffer
                self._input_buffer = parts[-1].strip()
                
                # Mettre à jour l'état
                if self._input_buffer:
                    self._is_complete = False
                    self._current_prefix = self.INCOMPLETE_PREFIX
                else:
                    self._is_complete = True
                    self._current_prefix = self._default_prefix
                
                return queries
            else:
                # Requête incomplète
                self._is_complete = False
                self._current_prefix = self.INCOMPLETE_PREFIX
                return None
        
        except EOFError:
            # Ctrl+D pressé
            self._session.state = False
            return None