#!/usr/bin/env python3
"""Script d'initialisation du SGBDR"""

from core.initializer import SGBDRInitializer
from config import Config

def main():
    """Initialise le SGBDR"""
    print("=" * 60)
    print("🗄️  INITIALISATION DU SGBDR")
    print("=" * 60)
    print()
    
    try:
        # Charger la configuration
        config = Config()
        
        # Confirmer
        response = input("⚠️  Cette opération va créer/écraser les fichiers système. Continuer ? (oui/non): ")
        if response.lower() not in ['oui', 'yes', 'o', 'y']:
            print("❌ Initialisation annulée")
            return
        
        # Initialiser
        initializer = SGBDRInitializer(config)
        initializer.initialize()
        
        print()
        print("=" * 60)
        print("✅ SGBDR INITIALISÉ AVEC SUCCÈS !")
        print("=" * 60)
        print()
        print("📌 Informations importantes:")
        print(f"   • Répertoire racine: {config.root_path}")
        print(f"   • Base de données par défaut: {config.default_database}")
        print(f"   • Utilisateur admin créé")
        print(f"     - Login: admin")
        print(f"     - Mot de passe: admin")
        print()
        print("🚀 Pour démarrer le SGBDR:")
        print("   python main.py")
        print()
        
    except Exception as e:
        print(f"\n❌ Erreur lors de l'initialisation: {e}")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())