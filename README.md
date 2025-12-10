# 🗄️ SGBDR - Système de Gestion de Base de Données Relationnel

Un SGBDR complet en Python avec gestion des permissions, des rôles, et des contraintes.

## 🚀 Fonctionnalités

### Gestion des Données
- ✅ **CREATE/DROP DATABASE** - Création et suppression de bases de données
- ✅ **CREATE/DROP TABLE** - Création et suppression de tables
- ✅ **INSERT** - Insertion de données (simple et multiple)
- ✅ **SELECT** - Requêtes avec JOINs, sous-requêtes, agrégations
- ✅ **UPDATE** - Mise à jour de données avec conditions
- ✅ **DELETE** - Suppression de données avec conditions
- ✅ **ALTER TABLE** - Modification de structure (colonnes, contraintes)

### Contraintes
- ✅ **PRIMARY KEY** - Clés primaires (simple et composées)
- ✅ **UNIQUE** - Unicité des valeurs
- ✅ **NOT NULL** - Valeurs obligatoires (dans columns.csv avec contraintes virtuelles)
- ✅ **CHECK** - Contraintes personnalisées
- ✅ **AUTO_INCREMENT** - Incrémentation automatique

### JOINs
- ✅ **INNER JOIN** - Jointure interne
- ✅ **LEFT JOIN** - Jointure gauche
- ✅ **RIGHT JOIN** - Jointure droite
- ✅ **FULL OUTER JOIN** - Jointure externe complète
- ✅ **CROSS JOIN** - Produit cartésien
- ✅ **NATURAL JOIN** - Jointure naturelle

### Sécurité et Permissions
- ✅ **CREATE USER** - Création d'utilisateurs
- ✅ **CREATE/DROP ROLE** - Gestion des rôles
- ✅ **GRANT/REVOKE** - Attribution et révocation de permissions
- ✅ **Authentification bcrypt** - Mots de passe hashés
- ✅ **Système de permissions granulaire** - SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, GRANT

### Fonctionnalités Avancées
- ✅ **Sous-requêtes** - Dans FROM, WHERE, SELECT
- ✅ **Fonctions d'agrégation** - COUNT, SUM, AVG, MIN, MAX
- ✅ **GROUP BY / HAVING** - Regroupement et filtrage
- ✅ **ORDER BY** - Tri (ASC/DESC)
- ✅ **LIMIT / OFFSET** - Pagination
- ✅ **Séquences** - Gestion automatique des auto-incréments

## 📋 Installation

### Prérequis
- Python 3.8+
- pip

### Étapes d'installation

1. **Cloner ou télécharger le projet**
```bash
cd sgbdr
```

2. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

3. **Initialiser le SGBDR**
```bash
python initialize.py
```

Cela créera :
- La structure des dossiers (`root/data/`, `root/metadata/`)
- Les tables système
- Les rôles par défaut (admin, user, readonly)
- L'utilisateur admin (login: `admin`, password: `admin`)
- La base de données par défaut

4. **Lancer le SGBDR**
```bash
python main.py
```

## 🎯 Guide de Démarrage Rapide

### Première connexion
```bash
python main.py
```
```
Nom d'utilisateur: admin
Mot de passe: admin
```

### Créer une base de données
```sql
CREATE DATABASE ma_base;
USE ma_base;
```

### Créer une table
```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR NOT NULL,
    email VARCHAR UNIQUE,
    age INT,
    created_at DATETIME DEFAULT '2024-01-01 00:00:00'
);
```

### Insérer des données
```sql
-- Insertion simple
INSERT INTO users (username, email, age) VALUES ('alice', 'alice@example.com', 25);

-- Insertion multiple
INSERT INTO users (username, email, age) VALUES 
    ('bob', 'bob@example.com', 30),
    ('charlie', 'charlie@example.com', 28);
```

### Requêtes SELECT
```sql
-- Simple
SELECT * FROM users;

-- Avec condition
SELECT username, age FROM users WHERE age > 25;

-- Avec tri
SELECT * FROM users ORDER BY age DESC;

-- Avec limite
SELECT * FROM users LIMIT 2 OFFSET 1;
```

### UPDATE et DELETE
```sql
-- Mise à jour
UPDATE users SET age = 26 WHERE username = 'alice';

-- Suppression
DELETE FROM users WHERE age < 20;
```

## 🔐 Gestion des Permissions

### Créer un utilisateur
```sql
CREATE USER john IDENTIFIED BY 'password123';
```

### Créer un rôle personnalisé
```sql
CREATE ROLE developer DESCRIPTION 'Développeur avec accès limité';
```

### Accorder des permissions
```sql
-- Donner des permissions à un rôle
GRANT SELECT, INSERT ON TABLE users TO developer;

-- Assigner un rôle à un utilisateur
GRANT developer TO john;
```

### Révoquer des permissions
```sql
-- Retirer des permissions d'un rôle
REVOKE INSERT ON TABLE users FROM developer;

-- Retirer un rôle d'un utilisateur
REVOKE developer FROM john;
```

### Voir les rôles
```sql
-- Liste tous les rôles
SHOW ROLES;

-- Détails d'un rôle
SHOW ROLES developer;
```

## 🛠️ Commandes ALTER TABLE

### Ajouter une colonne
```sql
ALTER TABLE users ADD COLUMN phone VARCHAR;
```

### Supprimer une colonne
```sql
ALTER TABLE users DROP COLUMN phone;
```

### Renommer une colonne
```sql
ALTER TABLE users RENAME COLUMN username TO login;
```

### Modifier une colonne
```sql
ALTER TABLE users MODIFY COLUMN age INT NOT NULL;
```

### Renommer une table
```sql
ALTER TABLE users RENAME TO members;
```

### Ajouter une contrainte
```sql
ALTER TABLE users ADD CONSTRAINT UNIQUE (email);
ALTER TABLE users ADD CONSTRAINT CHECK (age >= 18);
```

### Supprimer une contrainte
```sql
ALTER TABLE users DROP CONSTRAINT unique_100_1;
```

## 🔗 JOINs Avancés

### INNER JOIN
```sql
CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    product VARCHAR,
    amount FLOAT
);

SELECT users.username, orders.product, orders.amount
FROM users
INNER JOIN orders ON users.id = orders.user_id;
```

### LEFT JOIN
```sql
SELECT users.username, orders.product
FROM users
LEFT JOIN orders ON users.id = orders.user_id;
```

### NATURAL JOIN
```sql
SELECT * FROM users NATURAL JOIN orders;
```

## 📊 Agrégations et Groupements
```sql
-- Compter
SELECT COUNT(*) FROM users;

-- Grouper
SELECT age, COUNT(*) as count 
FROM users 
GROUP BY age;

-- Avec HAVING
SELECT age, COUNT(*) as count 
FROM users 
GROUP BY age 
HAVING count > 1;
```

## 🗂️ Structure du Projet
```
sgbdr/
├── config.yaml              # Configuration
├── main.py                  # Point d'entrée
├── initialize.py            # Script d'initialisation
├── config.py                # Classe Config
├── core/                    # Cœur du système
│   ├── session.py           # Gestion des sessions
│   ├── prompt.py            # Interface utilisateur
│   ├── query.py             # Exécution des requêtes
│   ├── engine.py            # Moteur principal
│   └── initializer.py       # Initialisation système
├── models/                  # Modèles de données
│   ├── user.py              # Utilisateur
│   ├── role.py              # Rôles et permissions
│   ├── database.py          # Base de données
│   ├── table.py             # Table
│   └── metadata.py          # Métadonnées
├── operations/              # Opérations CRUD/DDL
│   ├── crud_operations.py   # INSERT, UPDATE, DELETE
│   ├── alter_operations.py  # ALTER TABLE
│   ├── constraint_manager.py # Gestion des contraintes
│   ├── sequence_manager.py  # Gestion des séquences
│   └── select_executor.py   # Exécution SELECT
├── parsers/                 # Parsers SQL
│   ├── parser.py            # Parser principal
│   ├── select_parser.py     # Parser SELECT
│   ├── crud_parser.py       # Parser CRUD
│   ├── ddl_parser.py        # Parser DDL
│   └── role_parser.py       # Parser GRANT/REVOKE
├── utils/                   # Utilitaires
│   ├── authenticator.py     # Authentification
│   ├── permission_checker.py # Vérification permissions
│   ├── type_validator.py    # Validation des types
│   └── value_parser.py      # Parsing des valeurs
└── error/                   # Exceptions
    └── exceptions.py        # Exceptions personnalisées
```

## ⚙️ Configuration (config.yaml)
```yaml
storage:
  root_path: "./root"
  data_dir: "data"
  metadata_dir: "metadata"

database:
  default: "default_db"

user:
  default: "admin"

security:
  hash_passwords: true
  password_min_length: 6

system:
  auto_save: true
  show_query_time: false
```

## 📝 Types de Données Supportés

| Type SQL | Alias | Type Python | Exemple |
|----------|-------|-------------|---------|
| INT | INTEGER, BIGINT, SMALLINT | int | 42 |
| FLOAT | DOUBLE, REAL, DECIMAL | float | 3.14 |
| STR | TEXT, VARCHAR, CHAR | str | 'hello' |
| BOOL | BOOLEAN | bool | TRUE |
| DATETIME | TIMESTAMP | str | '2024-01-01 12:00:00' |
| DATE | - | str | '2024-01-01' |
| TIME | - | str | '12:00:00' |

## 🚨 Gestion des Erreurs

Le SGBDR gère les erreurs suivantes :
- `QueryError` - Erreur de syntaxe SQL
- `DatabaseNotFoundError` - Base de données introuvable
- `TableNotFoundError` - Table introuvable
- `ColumnNotFoundError` - Colonne introuvable
- `ConstraintViolationError` - Violation de contrainte
- `PermissionDeniedError` - Permission refusée
- `TypeMismatchError` - Type incompatible
- `AuthenticationError` - Authentification échouée
- `RoleNotFoundError` - Rôle introuvable
- `AlterError` - Erreur ALTER TABLE

## 🔍 Commandes Utiles
```sql
-- Lister les bases de données
SHOW DATABASES;

-- Lister les tables
SHOW TABLES;

-- Décrire une table
DESCRIBE users;
DESC users;

-- Changer de base
USE ma_base;

-- Nettoyer l'écran
CLEAR;

-- Quitter
EXIT;
QUIT;
```

## 📦 Stockage

- **Format** : CSV (UTF-8)
- **Métadonnées** : `root/metadata/*.csv`
- **Données** : `root/data/{table_id}.csv`
- **Manipulation** : pandas DataFrame

## 🎓 Exemples Complets

Voir le fichier `examples.sql` pour des exemples détaillés.

## 🐛 Dépannage

### Erreur d'authentification
```
Solution: Vérifiez username/password ou réinitialisez avec initialize.py
```

### Permission refusée
```
Solution: Utilisez GRANT pour accorder les permissions nécessaires
```

### Table introuvable
```
Solution: Vérifiez que vous êtes dans la bonne base avec USE database_name
```

## 📄 Licence

Ce projet est un exercice académique. Libre d'utilisation.

## 👨‍💻 Auteur

Projet SGBDR - 2024