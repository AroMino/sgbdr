# import os

# # Définir la structure de l'arborescence
# structure = {
#     "sgbdr": {
#         "config.yaml": None,
#         "main.py": None,
#         "initialize.py": None,
#         "config.py": None,
#         "core": {
#             "session.py": None,
#             "prompt.py": None,
#             "query.py": None,
#             "engine.py": None,
#             "initializer.py": None,
#         },
#         "models": {
#             "user.py": None,
#             "role.py": None,
#             "database.py": None,
#             "table.py": None,
#             "metadata.py": None,
#         },
#         "operations": {
#             "crud_operations.py": None,
#             "alter_operations.py": None,
#             "constraint_manager.py": None,
#             "sequence_manager.py": None,
#             "select_executor.py": None,
#         },
#         "parsers": {
#             "parser.py": None,
#             "select_parser.py": None,
#             "crud_parser.py": None,
#             "ddl_parser.py": None,
#             "role_parser.py": None,
#         },
#         "utils": {
#             "authenticator.py": None,
#             "permission_checker.py": None,
#             "type_validator.py": None,
#             "value_parser.py": None,
#         },
#         "error": {
#             "exceptions.py": None,
#         },
#     }
# }

# def create_structure(base_path, struct):
#     for name, content in struct.items():
#         path = os.path.join(base_path, name)
#         if content is None:
#             # Crée un fichier vide
#             with open(path, "w", encoding="utf-8") as f:
#                 pass
#         else:
#             # Crée un dossier
#             os.makedirs(path, exist_ok=True)
#             create_structure(path, content)

# # Créer l'arborescence à partir du dossier courant
# create_structure(".", structure)

# print("Arborescence 'sgbdr' créée avec succès !")
