"""Moteur principal du SGBDR"""

import pandas as pd
from typing import Dict, Any
from config import Config
from models.metadata import Metadata
from models.database import Database
from models.role import RoleManager
from models.table import Table
from operations.crud_operations import CRUDOperations
from operations.alter_operations import AlterOperations
from operations.constraint_manager import ConstraintManager
from operations.sequence_manager import SequenceManager
from operations.select_executor import SelectExecutor
from utils.permission_checker import PermissionChecker
from error.exceptions import *
from tabulate import tabulate

class Engine:
    """Moteur principal du SGBDR"""
    
    def __init__(self, session):
        self._session = session
        self._config = session.config
        self._metadata = None
        self._current_database = None
        self._role_manager = None
        self._permission_checker = None
        self._crud_ops = None
        self._alter_ops = None
        self._constraint_manager = None
        self._sequence_manager = None
        self._select_executor = None
        
        self._load()
    
    def _load(self):
        """Charge les métadonnées et initialise les composants"""
        # Charger les métadonnées
        self._metadata = Metadata(self._config.metadata_path)
        
        # Initialiser les managers
        self._role_manager = RoleManager(self._metadata)
        self._permission_checker = PermissionChecker(self._role_manager)
        self._constraint_manager = ConstraintManager(self)
        self._sequence_manager = SequenceManager(self._metadata)
        
        # Initialiser les opérations
        self._crud_ops = CRUDOperations(self)
        self._alter_ops = AlterOperations(self)
        self._select_executor = SelectExecutor(self)
        
        # Charger la base de données
        self.switch_database(self._session.database)
    
    def switch_database(self, database_name: str):
        """Change de base de données"""
        db_row = self._metadata.databases.data[
            self._metadata.databases.data['name'] == database_name
        ]
        
        if db_row.empty:
            raise DatabaseNotFoundError(database_name)
        
        db_id = int(db_row.iloc[0]['db_id'])
        self._current_database = Database.load(
            self._config.data_path,
            db_id,
            self._metadata,
            self._session.user.username
        )
        
        print(f"✅ Base de données changée: {database_name}")
    
    @property
    def metadata(self):
        return self._metadata
    
    @property
    def current_database(self):
        return self._current_database
    
    @property
    def role_manager(self):
        return self._role_manager
    
    @property
    def constraint_manager(self):
        return self._constraint_manager
    
    @property
    def sequence_manager(self):
        return self._sequence_manager
    
    def save(self):
        """Sauvegarde les métadonnées et données"""
        self._metadata.save()
        if self._current_database:
            for table in self._current_database.tables:
                table.save(self._config.data_path)
    
    def check_permission(self, privilege: str, object_type: str, object_name: str):
        """Vérifie les permissions"""
        self._permission_checker.check_permission(
            self._session.user.username,
            privilege,
            object_type,
            object_name
        )
    
    def get_next_sequence_value(self, table_id: int) -> int:
        """Obtient la prochaine valeur de séquence pour une table système"""
        seq = self._metadata.sequences.data[
            self._metadata.sequences.data['table_id'] == table_id
        ]
        
        if seq.empty:
            return 1
        
        current = int(seq.iloc[0]['current_value'])
        
        # Mettre à jour
        self._metadata.sequences.data.loc[
            self._metadata.sequences.data['table_id'] == table_id,
            'current_value'
        ] = current + 1
        
        return current
    
    # ==================== OPÉRATIONS CRUD ====================
    
    def insert(self, parsed: Dict[str, Any]):
        """INSERT"""
        self._crud_ops.insert(parsed)
    
    def update(self, parsed: Dict[str, Any]):
        """UPDATE"""
        self._crud_ops.update(parsed)
    
    def delete(self, parsed: Dict[str, Any]):
        """DELETE"""
        self._crud_ops.delete(parsed)
    
    def select(self, parsed: Dict[str, Any]):
        """SELECT"""
        table_name = parsed.get('from', {}).get('name')
        if table_name:
            self.check_permission('SELECT', 'TABLE', table_name)
        
        result = self._select_executor.execute(parsed)
        print(tabulate(result, headers='keys', tablefmt='psql', showindex=False))
    
    # ==================== DDL ====================
    
    def create_database(self, parsed: Dict[str, Any]):
        """CREATE DATABASE"""
        self.check_permission('CREATE', 'DATABASE', parsed['database_name'])
        
        db_name = parsed['database_name']
        
        # Vérifier que la base n'existe pas
        if not self._metadata.databases.data[
            self._metadata.databases.data['name'] == db_name
        ].empty:
            raise Exception(f"La base de données '{db_name}' existe déjà")
        
        # Créer
        db_id = self.get_next_sequence_value(1)
        
        new_db = pd.DataFrame([{
            'db_id': db_id,
            'name': db_name,
            'owner': self._session.user.username,
            'created_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
        }])
        
        self._metadata.databases.data = pd.concat(
            [self._metadata.databases.data, new_db],
            ignore_index=True
        )
        
        print(f"✅ Base de données '{db_name}' créée")
    
    def create_table(self, parsed: Dict[str, Any]):
        """CREATE TABLE"""
        self.check_permission('CREATE', 'TABLE', parsed['table_name'])
        
        table_name = parsed['table_name']
        
        # Vérifier que la table n'existe pas
        if self._current_database.get_table(table_name):
            raise Exception(f"La table '{table_name}' existe déjà")
        
        # Obtenir IDs
        table_id = self.get_next_sequence_value(2)
        
        # Préparer les colonnes
        columns_data = []
        for col in parsed['columns']:
            col_id = self.get_next_sequence_value(3)
            columns_data.append({
                'column_id': col_id,
                'table_id': table_id,
                'name': col['name'],
                'type': col['type'],
                'auto_increment': col.get('auto_increment', False),
                'not_null': col.get('not_null', False),
                'default': col.get('default')
            })
        
        columns_df = pd.DataFrame(columns_data)
        
        # Préparer les contraintes
        constraints_data = []
        for constraint in parsed['constraints']:
            constraint_id = self.get_next_sequence_value(5)
            cprefix = "pk" if constraint['type'].upper() == 'PRIMARY KEY' else constraint['type'].lower()
            constraints_data.append({
                'constraint_id': constraint_id,
                'table_id': table_id,
                'name': f"{cprefix}_{table_id}_{constraint_id}",
                'column': ','.join(constraint['columns']),
                'type': constraint['type'],
                'expression': constraint.get('expression')
            })
        
        constraints_df = pd.DataFrame(constraints_data) if constraints_data else pd.DataFrame(columns=['constraint_id', 'table_id', 'name' 'column', 'type', 'expression'])
        # Créer la table
        table = Table(
            table_id=table_id,
            name=table_name,
            db_id=self._current_database.db_id,
            columns=columns_df,
            constraints=constraints_df,
            data=pd.DataFrame(columns=columns_df["name"])
        )
        
        # Ajouter aux métadonnées
        new_table_meta = pd.DataFrame([{
            'table_id': table_id,
            'name': table_name,
            'db_id': self._current_database.db_id,
            'owner': self._session.user.username,
            'created_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
        }])
        
        self._metadata.tables.data = pd.concat(
            [self._metadata.tables.data, new_table_meta],
            ignore_index=True
        )
        
        self._metadata.columns.data = pd.concat(
            [self._metadata.columns.data, columns_df],
            ignore_index=True
        )
        
        if not constraints_df.empty:
            self._metadata.constraints.data = pd.concat(
                [self._metadata.constraints.data, constraints_df],
                ignore_index=True
            )
        
        # Créer les séquences pour auto-increment
        for _, col in columns_df.iterrows():
            if col['auto_increment']:
                self._sequence_manager.create_sequence(table_id, col['column_id'])
        
        # Ajouter à la base courante
        self._current_database.add_table(table)
        table.save(self._config.data_path)
        
        print(f"✅ Table '{table_name}' créée")
    
    def create_user(self, parsed: Dict[str, Any]):
        """CREATE USER"""
        # Seuls les admins peuvent créer des utilisateurs
        if not self._role_manager.has_permission(
            self._session.user.username, 'CREATE', 'DATABASE', '*'
        ):
            raise PermissionDeniedError(
                self._session.user.username, 'CREATE USER', 'SYSTEM', 'users'
            )
        
        username = parsed['username']
        password = parsed['password']
        
        # Vérifier que l'utilisateur n'existe pas
        if not self._metadata.users.data[
            self._metadata.users.data['username'] == username
        ].empty:
            raise Exception(f"L'utilisateur '{username}' existe déjà")
        
        # Hash du mot de passe
        if self._config.hash_passwords:
            from utils.authenticator import Authenticator
            hashed_password = Authenticator.hash_password(password)
        else:
            hashed_password = password
        
        # Créer
        user_id = self.get_next_sequence_value(6)
        
        new_user = pd.DataFrame([{
            'user_id': user_id,
            'username': username,
            'password': hashed_password,
            'role': 'user'
        }])
        
        self._metadata.users.data = pd.concat(
            [self._metadata.users.data, new_user],
            ignore_index=True
        )
        
        # Assigner le rôle user par défaut
        self._role_manager.assign_role_to_user(username, 'user')
        
        print(f"✅ Utilisateur '{username}' créé")
    
    def alter_table(self, parsed: Dict[str, Any]):
        """ALTER TABLE"""
        self._alter_ops.alter_table(parsed)
    
    # ==================== ROLES ====================
    
    def create_role(self, parsed: Dict[str, Any]):
        """CREATE ROLE"""
        if not self._role_manager.has_permission(
            self._session.user.username, 'CREATE', 'DATABASE', '*'
        ):
            raise PermissionDeniedError(
                self._session.user.username, 'CREATE ROLE', 'SYSTEM', 'roles'
            )
        
        self._role_manager.create_role(
            parsed['role_name'],
            parsed.get('description', '')
        )
        
        print(f"✅ Rôle '{parsed['role_name']}' créé")
    
    def drop_role(self, parsed: Dict[str, Any]):
        """DROP ROLE"""
        if not self._role_manager.has_permission(
            self._session.user.username, 'DROP', 'DATABASE', '*'
        ):
            raise PermissionDeniedError(
                self._session.user.username, 'DROP ROLE', 'SYSTEM', 'roles'
            )
        
        self._role_manager.drop_role(parsed['role_name'])
        
        print(f"✅ Rôle '{parsed['role_name']}' supprimé")
    
    def grant(self, parsed: Dict[str, Any]):
        """GRANT"""
        if not self._role_manager.has_permission(
            self._session.user.username, 'GRANT', 'DATABASE', '*'
        ):
            raise PermissionDeniedError(
                self._session.user.username, 'GRANT', 'SYSTEM', 'permissions'
            )
        
        if parsed['grant_type'] == 'ROLE':
            self._role_manager.assign_role_to_user(
                parsed['username'],
                parsed['role_name']
            )
            print(f"✅ Rôle '{parsed['role_name']}' assigné à '{parsed['username']}'")
        
        elif parsed['grant_type'] == 'PERMISSION':
            for privilege in parsed['privileges']:
                self._role_manager.grant_permission(
                    parsed['role_name'],
                    privilege,
                    parsed['object_type'],
                    parsed['object_name']
                )
            print(f"✅ Permissions accordées au rôle '{parsed['role_name']}'")
    
    def revoke(self, parsed: Dict[str, Any]):
        """REVOKE"""
        if not self._role_manager.has_permission(
            self._session.user.username, 'GRANT', 'DATABASE', '*'
        ):
            raise PermissionDeniedError(
                self._session.user.username, 'REVOKE', 'SYSTEM', 'permissions'
            )
        
        if parsed['revoke_type'] == 'ROLE':
            self._role_manager.revoke_role_from_user(
                parsed['username'],
                parsed['role_name']
            )
            print(f"✅ Rôle '{parsed['role_name']}' révoqué de '{parsed['username']}'")
        
        elif parsed['revoke_type'] == 'PERMISSION':
            for privilege in parsed['privileges']:
                self._role_manager.revoke_permission(
                    parsed['role_name'],
                    privilege,
                    parsed['object_type'],
                    parsed['object_name']
                )
            print(f"✅ Permissions révoquées du rôle '{parsed['role_name']}'")
    
    # ==================== AFFICHAGE ====================
    
    def show_databases(self):
        """SHOW DATABASES"""
        print("\n=== Bases de données ===")
        # for _, db in self._metadata.databases.data.iterrows():
        #     marker = " 👈" if db['name'] == self._session.database else ""
        #     print(f"  📁 {db['name']}{marker} (propriétaire: {db['owner']})")
        # print()
        if self._metadata.databases.data.empty:
            print("  Aucune base de données\n")
            return
        print(tabulate(self._metadata.databases.data[['name', 'owner', 'created_at']], headers=['Nom', 'Propriétaire', 'Créée le'], tablefmt='psql', showindex=False))

    def show_tables(self):
        """SHOW TABLES"""
        if not self._current_database:
            print("❌ Aucune base de données sélectionnée")
            return
        
        print(f"=== Tables de '{self._session.database}' ===")
        # for table in self._current_database.tables:
        #     print(f"  📊 {table.name} ({len(table.data)} lignes)")
        # print()
        tables = self._metadata.tables.data.loc[self._metadata.tables.data["db_id"] == self._current_database.db_id]
        if tables.empty:
            print("  Aucune table\n")
            return
        print(tabulate(tables[['name', 'owner', 'created_at']], headers=['Nom', 'Propriétaire', 'Créée le'], tablefmt='psql', showindex=False))

    def describe_table(self, table_name: str):
        """DESCRIBE table"""
        table = self._current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        print(f"=== Table: {table_name} ===")
        print(f"Lignes: {len(table.data)}\n")
        
        print("Colonnes:")
        table_cols = self.metadata.columns.data[
            self.metadata.columns.data['table_id'] == table.table_id
        ]

        if table_cols.empty:
            print("  Aucune colonne\n")
        else:
            cols_display = []
            for _, col in table_cols.iterrows():
                attrs = []
                if col['not_null']:
                    attrs.append('NOT NULL')
                if col['auto_increment']:
                    attrs.append('AUTO INCREMENT')
                if pd.notna(col['default']):
                    attrs.append(f"DEFAULT {col['default']}")
                
                attrs_str = f" ({', '.join(attrs)})" if attrs else ""
                cols_display.append({
                    'Nom': col['name'],
                    'Type': col['type'],
                    'Attributs': attrs_str
                })
            print(tabulate(cols_display, headers='keys', tablefmt='psql', showindex=False))
        
        if not table.constraints.empty:
            print("\nContraintes:")
            for _, constraint in table.constraints.iterrows():
                constraint_name = constraint.get('name', 'N/A')
                columns = constraint['column']
                constraint_type = constraint['type']
                expression = constraint.get('expression', '')
                
                # Format de base
                constraint_str = f"  • {constraint_type} ({columns})"
                
                # Ajouter l'expression pour CHECK
                if constraint_type == 'CHECK' and expression:
                    constraint_str += f" → {expression}"
                
                # Ajouter le nom de la contrainte
                constraint_str += f"  [nom: {constraint_name}]"
                
                print(constraint_str)
        print()
    
    def show_roles(self, role_name: str = None):
        """SHOW ROLES"""
        if role_name:
            role = self._role_manager.get_role(role_name)
            print(f"=== Rôle: {role.name} ===")
            print(f"Description: {role.description}")
            print(f"Système: {'Oui' if role.is_system else 'Non'}")
            print(f"\nPermissions ({len(role.permissions)}):")
            for perm in sorted(role.permissions):
                print(f"  • {perm}")
        else:
            print("\n=== Rôles ===")
            for role in self._role_manager.list_roles():
                marker = " [SYSTÈME]" if role.is_system else ""
                print(f"  📋 {role.name}{marker} - {len(role.permissions)} permissions")
        print()


    def drop_database(self, parsed: Dict[str, Any]):
        """DROP DATABASE"""
        db_name = parsed['database_name']
        
        # Vérifier les permissions
        self.check_permission('DROP', 'DATABASE', db_name)
        
        # Vérifier que la base existe
        db_row = self._metadata.databases.data[
            self._metadata.databases.data['name'] == db_name
        ]
        
        if db_row.empty:
            raise DatabaseNotFoundError(db_name)
        
        db_id = int(db_row.iloc[0]['db_id'])
        
        # Empêcher la suppression de la base courante
        if db_name == self._session.database:
            raise Exception("Impossible de supprimer la base de données courante. Utilisez USE pour changer de base.")
        
        # Supprimer toutes les tables de cette base
        tables_to_delete = self._metadata.tables.data[
            self._metadata.tables.data['db_id'] == db_id
        ]['table_id'].tolist()
        
        for table_id in tables_to_delete:
            # Supprimer le fichier de données
            import os
            data_file = os.path.join(self._config.data_path, f"{table_id}.csv")
            if os.path.exists(data_file):
                os.remove(data_file)
            
            # Supprimer les métadonnées associées
            self._metadata.columns.data = self._metadata.columns.data[
                self._metadata.columns.data['table_id'] != table_id
            ]
            self._metadata.constraints.data = self._metadata.constraints.data[
                self._metadata.constraints.data['table_id'] != table_id
            ]
            self._metadata.sequences.data = self._metadata.sequences.data[
                self._metadata.sequences.data['table_id'] != table_id
            ]
        
        # Supprimer les tables
        self._metadata.tables.data = self._metadata.tables.data[
            self._metadata.tables.data['db_id'] != db_id
        ]
        
        # Supprimer la base
        self._metadata.databases.data = self._metadata.databases.data[
            self._metadata.databases.data['db_id'] != db_id
        ]
        
        print(f"✅ Base de données '{db_name}' et toutes ses tables supprimées")

    def drop_table(self, parsed: Dict[str, Any]):
        """DROP TABLE"""
        table_name = parsed['table_name']
        
        # Vérifier les permissions
        self.check_permission('DROP', 'TABLE', table_name)
        
        # Récupérer la table
        table = self._current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        table_id = table.table_id
        
        # Supprimer le fichier de données
        import os
        data_file = os.path.join(self._config.data_path, f"{table_id}.csv")
        if os.path.exists(data_file):
            os.remove(data_file)
        
        # Supprimer des métadonnées
        self._metadata.tables.data = self._metadata.tables.data[
            self._metadata.tables.data['table_id'] != table_id
        ]
        
        self._metadata.columns.data = self._metadata.columns.data[
            self._metadata.columns.data['table_id'] != table_id
        ]
        
        self._metadata.constraints.data = self._metadata.constraints.data[
            self._metadata.constraints.data['table_id'] != table_id
        ]
        
        self._metadata.sequences.data = self._metadata.sequences.data[
            self._metadata.sequences.data['table_id'] != table_id
        ]
        
        # Retirer de la base courante
        self._current_database.remove_table(table_name)
        
        print(f"✅ Table '{table_name}' supprimée")


    def show_constraints(self, table_name: str):
        """SHOW CONSTRAINTS FROM table"""
        table = self._current_database.get_table(table_name)
        if not table:
            raise TableNotFoundError(table_name)
        
        print(f"=== Contraintes de '{table_name}' ===\n")
        
        if table.constraints.empty:
            print("  Aucune contrainte\n")
            return
        
        for _, constraint in table.constraints.iterrows():
            constraint_id = constraint['constraint_id']
            constraint_name = constraint['name']
            constraint_type = constraint['type']
            columns = constraint['column']
            expression = constraint.get('expression', '')
            
            print(f"Nom: {constraint_name}")
            print(f"  Type: {constraint_type}")
            print(f"  Colonnes: {columns}")
            if expression:
                print(f"  Expression: {expression}")
            print()