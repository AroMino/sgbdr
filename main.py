#!/usr/bin/env python3
"""Point d'entrée principal du SGBDR"""

from core.session import Session
from models.user import User
from core.initializer import SGBDRInitializer
from config import Config

def main():
    """Fonction principale"""
    try:
        # Initialiser le SGBDR si nécessaire
        config = Config()
        
        # Décommenter pour initialiser (première fois seulement)
        # initializer = SGBDRInitializer(config)
        # initializer.initialize()
        # print("✅ SGBDR initialisé avec succès")
        # return
        
        # Créer une session utilisateur
        print("=" * 50)
        print("🗄️  SGBDR - Système de Gestion de Base de Données")
        print("=" * 50)
        
        # Authentification
        # username = input("Nom d'utilisateur: ").strip()
        # password = input("Mot de passe: ").strip()
        username = 'admin'
        password = 'admin'
        user = User(username, password)
        
        # Démarrer la session
        session = Session(user)
        session.run()
        
    except KeyboardInterrupt:
        print("\n\n👋 Au revoir!")
    except Exception as e:
        print(f"❌ Erreur: {e}")

if __name__ == '__main__':
    main()