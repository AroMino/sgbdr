-- ============================================
-- EXEMPLES DE REQUÊTES SGBDR
-- ============================================

-- --------------------------------------------
-- 1. CRÉATION DE BASE ET TABLES
-- --------------------------------------------

-- Créer une nouvelle base
CREATE DATABASE entreprise;
USE entreprise;

-- Créer une table employés
CREATE TABLE employes (
    id INT AUTO INCREMENT PRIMARY KEY,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    email TEXT UNIQUE,
    salaire FLOAT,
    age INT,
    departement TEXT,
    date_embauche DATE
);

-- Créer une table départements
CREATE TABLE departements (
    id INT AUTO INCREMENT PRIMARY KEY,
    nom TEXT NOT NULL UNIQUE,
    budget FLOAT,
    responsable TEXT
);

-- Créer une table projets
CREATE TABLE projets (
    id INT AUTO INCREMENT PRIMARY KEY,
    nom TEXT NOT NULL,
    employe_id INT,
    date_debut DATE,
    date_fin DATE,
    statut TEXT
);

-- --------------------------------------------
-- 2. INSERTION DE DONNÉES
-- --------------------------------------------

-- Insérer des départements
INSERT INTO departements (nom, budget, responsable) VALUES
    ('Informatique', 500000.0, 'Alice Martin'),
    ('Marketing', 300000.0, 'Bob Dupont'),
    ('RH', 200000.0, 'Charlie Bernard');

-- Insérer des employés
INSERT INTO employes (nom, prenom, email, salaire, age, departement, date_embauche) VALUES
    ('Martin', 'Alice', 'alice.martin@entreprise.com', 75000.0, 35, 'Informatique', '2020-01-15'),
    ('Dupont', 'Bob', 'bob.dupont@entreprise.com', 65000.0, 42, 'Marketing', '2018-03-20'),
    ('Bernard', 'Charlie', 'charlie.bernard@entreprise.com', 55000.0, 38, 'RH', '2019-06-10'),
    ('Dubois', 'David', 'david.dubois@entreprise.com', 70000.0, 29, 'Informatique', '2021-02-01'),
    ('Lambert', 'Eve', 'eve.lambert@entreprise.com', 60000.0, 31, 'Marketing', '2020-07-15'),
    ('Moreau', 'Frank', 'frank.moreau@entreprise.com', 50000.0, 26, 'Informatique', '2022-01-10');

-- Insérer des projets
INSERT INTO projets (nom, employe_id, date_debut, date_fin, statut) VALUES
    ('Site Web', 1, '2024-01-01', '2024-06-30', 'En cours'),
    ('Campagne Pub', 2, '2024-02-01', '2024-04-30', 'Terminé'),
    ('Recrutement', 3, '2024-03-01', '2024-12-31', 'En cours'),
    ('Application Mobile', 4, '2024-01-15', '2024-08-31', 'En cours'),
    ('Étude de Marché', 5, '2024-02-15', '2024-05-31', 'En cours');

-- --------------------------------------------
-- 3. REQUÊTES SELECT SIMPLES
-- --------------------------------------------

-- Tous les employés
SELECT * FROM employes;

-- Employés du département Informatique
SELECT nom, prenom, salaire FROM employes WHERE departement = 'Informatique';

-- Employés avec salaire > 60000
SELECT nom, prenom, salaire FROM employes WHERE salaire > 60000;

-- Employés triés par salaire décroissant
SELECT nom, prenom, salaire FROM employes ORDER BY salaire DESC;

-- Les 3 premiers employés
SELECT * FROM employes LIMIT 3;

-- Employés de 30 à 40 ans
SELECT nom, prenom, age FROM employes WHERE age >= 30 AND age <= 40;

-- --------------------------------------------
-- 4. FONCTIONS D'AGRÉGATION
-- --------------------------------------------

-- Nombre total d'employés
SELECT COUNT(*) FROM employes;

-- Salaire moyen
SELECT AVG(salaire) FROM employes;

-- Salaire minimum et maximum
SELECT MIN(salaire), MAX(salaire) FROM employes;

-- Somme des salaires par département
SELECT departement, SUM(salaire) as masse_salariale 
FROM employes 
GROUP BY departement;

-- Nombre d'employés par département
SELECT departement, COUNT(*) as effectif 
FROM employes 
GROUP BY departement;

-- Départements avec plus de 2 employés
SELECT departement, COUNT(*) as effectif 
FROM employes 
GROUP BY departement 
HAVING effectif > 2;

-- --------------------------------------------
-- 5. JOINTURES
-- --------------------------------------------

-- Employés avec leurs projets (INNER JOIN)
SELECT employes.nom, employes.prenom, projets.nom as projet, projets.statut
FROM employes
INNER JOIN projets ON employes.id = projets.employe_id;

-- Tous les employés et leurs projets s'ils en ont (LEFT JOIN)
SELECT employes.nom, employes.prenom, projets.nom as projet
FROM employes
LEFT JOIN projets ON employes.id = projets.employe_id;

-- NATURAL JOIN (sur colonnes communes)
-- Note: nécessite des colonnes avec les mêmes noms
SELECT * FROM employes NATURAL JOIN projets;

-- --------------------------------------------
-- 6. UPDATE
-- --------------------------------------------

-- Augmenter le salaire de 10% pour le département Informatique
UPDATE employes SET salaire = salaire * 1.1 WHERE departement = 'Informatique';

-- Changer le statut d'un projet
UPDATE projets SET statut = 'Terminé' WHERE nom = 'Site Web';

-- Mettre à jour plusieurs colonnes
UPDATE employes SET age = 36, salaire = 78000 WHERE nom = 'Martin';

-- --------------------------------------------
-- 7. DELETE
-- --------------------------------------------

-- Supprimer les projets terminés
DELETE FROM projets WHERE statut = 'Terminé';

-- Supprimer un employé spécifique
DELETE FROM employes WHERE id = 6;

-- Supprimer tous les employés d'un département (ATTENTION !)
-- DELETE FROM employes WHERE departement = 'RH';

-- --------------------------------------------
-- 8. ALTER TABLE
-- --------------------------------------------

-- Ajouter une colonne
ALTER TABLE employes ADD COLUMN telephone TEXT;

-- Supprimer une colonne
ALTER TABLE employes DROP COLUMN telephone;

-- Renommer une colonne
ALTER TABLE employes RENAME COLUMN email TO email_pro;

-- Modifier une colonne
ALTER TABLE employes MODIFY COLUMN age INT NOT NULL;

-- Renommer une table
ALTER TABLE employes RENAME TO employees;
ALTER TABLE employees RENAME TO employes;

-- Ajouter une contrainte UNIQUE
ALTER TABLE employes ADD CONSTRAINT UNIQUE (email_pro);

-- Ajouter une contrainte CHECK
ALTER TABLE employes ADD CONSTRAINT CHECK (salaire > 0);

-- --------------------------------------------
-- 9. GESTION DES UTILISATEURS ET RÔLES
-- --------------------------------------------

-- Créer un nouvel utilisateur
CREATE USER manager IDENTIFIED BY 'manager123';

-- Créer un rôle personnalisé
CREATE ROLE gestionnaire DESCRIPTION 'Gestionnaire de département';

-- Accorder des permissions au rôle
GRANT SELECT, INSERT, UPDATE ON TABLE employes TO gestionnaire;
GRANT SELECT ON TABLE departements TO gestionnaire;

-- Assigner le rôle à l'utilisateur
GRANT gestionnaire TO manager;

-- Voir tous les rôles
SHOW ROLES;

-- Voir les détails d'un rôle
SHOW ROLES gestionnaire;

-- Révoquer une permission
REVOKE INSERT ON TABLE employes FROM gestionnaire;

-- Révoquer un rôle
REVOKE gestionnaire FROM manager;

-- --------------------------------------------
-- 10. COMMANDES SYSTÈME
-- --------------------------------------------

-- Lister toutes les bases
SHOW DATABASES;

-- Changer de base
USE entreprise;

-- Lister les tables
SHOW TABLES;

-- Décrire une table
DESCRIBE employes;
DESC employes;

-- Nettoyer l'écran
CLEAR;

-- Quitter
EXIT;

-- --------------------------------------------
-- 11. EXEMPLES AVANCÉS
-- --------------------------------------------

-- Sous-requête dans WHERE
SELECT nom, prenom, salaire 
FROM employes 
WHERE salaire > (SELECT AVG(salaire) FROM employes);

-- Sous-requête dans FROM
SELECT dept, avg_salaire 
FROM (
    SELECT departement as dept, AVG(salaire) as avg_salaire 
    FROM employes 
    GROUP BY departement
) AS stats 
WHERE avg_salaire > 60000;

-- Jointure multiple
SELECT e.nom, e.prenom, p.nom as projet, d.nom as departement
FROM employes e
INNER JOIN projets p ON e.id = p.employe_id
INNER JOIN departements d ON e.departement = d.nom;

-- Recherche avec LIKE
SELECT * FROM employes WHERE email_pro LIKE '%martin%';

-- Recherche avec IN
SELECT * FROM employes WHERE departement IN ('Informatique', 'Marketing');

-- Vérification NULL
SELECT * FROM employes WHERE email_pro IS NOT NULL;

-- ORDER BY multiple
SELECT * FROM employes ORDER BY departement ASC, salaire DESC;

-- LIMIT avec OFFSET (pagination)
SELECT * FROM employes LIMIT 2 OFFSET 2;

-- ============================================
-- FIN DES EXEMPLES
-- ============================================