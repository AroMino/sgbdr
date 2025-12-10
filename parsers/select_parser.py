"""Parser pour les requêtes SELECT - Compatible PostgreSQL"""

import re
from typing import Dict, Any, List, Optional, Tuple
from error.exceptions import QueryError


class SelectParser:
    """
    Parser SQL pour les requêtes SELECT.
    Compatible avec la syntaxe PostgreSQL et gère les erreurs de syntaxe.
    """

    def __init__(self, query: str):
        """Initialise le parser avec la requête SQL"""
        self._query = query.strip().rstrip(';')
        if not self._query:
            raise QueryError("Requête vide")
        if not self._query.upper().startswith("SELECT"):
            raise QueryError("La requête doit commencer par SELECT")

    def parse(self) -> Dict[str, Any]:
        """Parse la requête SELECT complète"""
        try:
            result = {
                "type": "SELECT",
                "columns": [],
                "from": None,
                "joins": [],
                "where": None,
                "group_by": [],
                "having": None,
                "order_by": [],
                "limit": None,
                "offset": None
            }

            # Validation des parenthèses et quotes
            self._validate_syntax()

            # Découper en clauses
            clauses = self._split_clauses()

            # Parse SELECT (obligatoire)
            if "SELECT" not in clauses:
                raise QueryError("Clause SELECT manquante")
            if not clauses["SELECT"].strip():
                raise QueryError("Clause SELECT vide - vous devez spécifier au moins une colonne ou *")
            result["columns"] = self._parse_select_columns(clauses["SELECT"])

            # Parse FROM
            if "FROM" in clauses:
                from_and_joins = self._extract_from_and_joins(clauses["FROM"])
                result["from"] = self._parse_from_clause(from_and_joins["from"])
                result["joins"] = [self._parse_single_join(j) for j in from_and_joins["joins"] if j.strip()]

            # Validation: JOIN sans FROM
            if result["joins"] and not result["from"]:
                raise QueryError("JOIN trouvé sans clause FROM")

            # Parse WHERE
            if "WHERE" in clauses:
                result["where"] = self._parse_condition(clauses["WHERE"])

            # Parse GROUP BY
            if "GROUP BY" in clauses:
                if not clauses["GROUP BY"].strip():
                    raise QueryError("Clause GROUP BY vide")
                result["group_by"] = self._parse_column_list(clauses["GROUP BY"])

            # Parse HAVING
            if "HAVING" in clauses:
                if not result["group_by"]:
                    raise QueryError("HAVING sans GROUP BY n'est pas autorisé")
                if not clauses["HAVING"].strip():
                    raise QueryError("Clause HAVING vide")
                result["having"] = self._parse_condition(clauses["HAVING"])

            # Parse ORDER BY
            if "ORDER BY" in clauses:
                if not clauses["ORDER BY"].strip():
                    raise QueryError("Clause ORDER BY vide")
                result["order_by"] = self._parse_order_by(clauses["ORDER BY"])

            # Parse LIMIT
            if "LIMIT" in clauses:
                result["limit"] = self._parse_limit(clauses["LIMIT"])

            # Parse OFFSET
            if "OFFSET" in clauses:
                if not result["limit"]:
                    raise QueryError("OFFSET sans LIMIT n'est pas autorisé")
                result["offset"] = self._parse_offset(clauses["OFFSET"])

            return result

        except QueryError:
            raise
        except Exception as e:
            raise QueryError(f"Erreur de parsing SELECT: {e}")

    def _validate_syntax(self):
        """Valide la syntaxe de base (parenthèses, quotes)"""
        level = 0
        in_quote = False
        quote_char = None
        for i, ch in enumerate(self._query):
            if ch in ["'", '"']:
                if not in_quote:
                    in_quote = True
                    quote_char = ch
                elif ch == quote_char and (i == 0 or self._query[i-1] != '\\'):
                    in_quote = False
                    quote_char = None
            elif not in_quote:
                if ch == '(':
                    level += 1
                elif ch == ')':
                    level -= 1
                    if level < 0:
                        raise QueryError("Parenthèse fermante ')' sans ouvrante")
        if level > 0:
            raise QueryError(f"Parenthèse(s) ouvrante(s) non fermée(s) ({level} manquante(s))")
        if in_quote:
            raise QueryError(f"Quote {quote_char} non fermée")

    def _split_clauses(self) -> Dict[str, str]:
        """Découpe la requête en clauses principales (sans normaliser les espaces)"""
        query = self._query
        keywords = ["SELECT", "FROM", "WHERE", "GROUP BY", "HAVING", "ORDER BY", "LIMIT", "OFFSET"]
        positions = []
        i = 0
        paren_level = 0
        in_quote = False
        quote_char = None

        while i < len(query):
            ch = query[i]
            if ch in ["'", '"']:
                if not in_quote:
                    in_quote = True
                    quote_char = ch
                elif ch == quote_char and (i == 0 or query[i-1] != '\\'):
                    in_quote = False
                    quote_char = None
            elif not in_quote:
                if ch == '(':
                    paren_level += 1
                elif ch == ')':
                    paren_level -= 1
                elif paren_level == 0:
                    for kw in keywords:
                        kw_len = len(kw)
                        if i + kw_len <= len(query) and query[i:i+kw_len].upper() == kw:
                            before_ok = i == 0 or query[i-1] not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_'
                            after_ok = i + kw_len >= len(query) or query[i+kw_len] not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_'
                            if before_ok and after_ok:
                                positions.append((i, kw))
                                i += kw_len - 1
                                break
            i += 1

        positions.sort(key=lambda x: x[0])
        clauses = {}

        for idx, (pos, kw) in enumerate(positions):
            next_pos = positions[idx + 1][0] if idx + 1 < len(positions) else len(query)
            content = query[pos + len(kw):next_pos].strip()
            clauses[kw] = content

        return clauses

    def _extract_from_and_joins(self, from_clause: str) -> Dict[str, Any]:
        """Sépare FROM et les JOINs sans normaliser les espaces"""
        content = from_clause.strip()
        if not content:
            raise QueryError("Clause FROM vide")

        join_pattern = r'(?i)\b(NATURAL\s+)?(INNER\s+|LEFT\s+OUTER\s+|LEFT\s+|RIGHT\s+OUTER\s+|RIGHT\s+|FULL\s+OUTER\s+|FULL\s+|CROSS\s+)?JOIN\b'
        match = re.search(join_pattern, content)
        if not match:
            return {"from": content, "joins": []}

        from_part = content[:match.start()].strip()
        if not from_part:
            raise QueryError("Clause FROM vide avant le premier JOIN")

        joins_part = content[match.start():]
        joins = []
        current = []
        i = 0
        paren_level = 0
        in_quote = False
        quote_char = None

        while i < len(joins_part):
            ch = joins_part[i]
            if ch in ["'", '"']:
                if not in_quote:
                    in_quote = True
                    quote_char = ch
                elif ch == quote_char and (i == 0 or joins_part[i-1] != '\\'):
                    in_quote = False
                    quote_char = None
                current.append(ch)
            elif not in_quote:
                if ch == '(':
                    paren_level += 1
                    current.append(ch)
                elif ch == ')':
                    paren_level -= 1
                    current.append(ch)
                elif paren_level == 0:
                    m = re.match(join_pattern, joins_part[i:])
                    if m and (i == 0 or not joins_part[i-1].isalnum()):
                        if current:
                            joins.append(''.join(current).strip())
                            current = []
                        current.extend(joins_part[i:i+len(m.group(0))])
                        i += len(m.group(0)) - 1
                    else:
                        current.append(ch)
                else:
                    current.append(ch)
            else:
                current.append(ch)
            i += 1

        if current:
            joins.append(''.join(current).strip())

        return {"from": from_part, "joins": [j for j in joins if j]}

    def _parse_select_columns(self, columns_str: str) -> List[Dict[str, Any]]:
        columns_str = columns_str.strip()
        if columns_str == "*":
            return [{"type": "all", "expression": "*", "alias": None}]

        parts = self._split_sql_parts(columns_str)
        if not parts:
            raise QueryError("Aucune colonne spécifiée dans SELECT")

        columns = []
        for part in parts:
            part = part.strip()
            if not part:
                raise QueryError("Colonne vide dans SELECT (vérifiez les virgules)")
            columns.append(self._parse_column_expression(part))
        return columns

    def _parse_column_expression(self, expr: str) -> Dict[str, Any]:
        expr = expr.strip()
        agg_match = re.match(r'(COUNT|SUM|AVG|MIN|MAX|GROUP_CONCAT)\s*\((.+)\)(?:\s+(?:AS\s+)?(\w+))?$',
                            expr, re.IGNORECASE)
        if agg_match:
            func, arg, alias = agg_match.groups()
            return {
                "type": "aggregate",
                "function": func.upper(),
                "expression": arg.strip(),
                "alias": alias or f"{func}({arg.strip()})"
                # "alias": alias or f"{func.lower()}_{arg.strip().replace(' ', '_')}"
            }

        as_match = re.search(r'\s+AS\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*$', expr, re.IGNORECASE)
        if as_match:
            alias = as_match.group(1)
            expression = expr[:as_match.start()].strip()
            if not expression:
                raise QueryError(f"Expression vide avant AS '{alias}'")
            return {"type": "column", "expression": expression, "alias": alias}

        tokens = expr.split()
        if len(tokens) >= 2 and not expr.endswith(')'):
            potential_alias = tokens[-1]
            if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', potential_alias):
                expression = ' '.join(tokens[:-1]).strip()
                if expression and expression.upper() not in ['ORDER', 'GROUP', 'BY']:
                    return {"type": "column", "expression": expression, "alias": potential_alias}

        return {"type": "column", "expression": expr, "alias": None}

    def _parse_from_clause(self, from_str: str) -> Dict[str, Any]:
        from_str = from_str.strip()
        if not from_str:
            raise QueryError("Clause FROM vide")

        if from_str.startswith('('):
            try:
                subquery, remaining = self._extract_parenthesized(from_str)
            except QueryError:
                raise
            except Exception as e:
                raise QueryError(f"Erreur dans sous-requête FROM: {e}")

            remaining = remaining.strip()
            alias_match = re.match(r'^\s*(?:AS\s+)?([a-zA-Z_][a-zA-Z0-9_]*)', remaining, re.IGNORECASE)
            if not alias_match:
                raise QueryError("Sous-requête dans FROM doit avoir un alias")
            alias = alias_match.group(1)
            after = remaining[alias_match.end():].strip()
            if after:
                valid_next = ['WHERE', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS', 'NATURAL',
                              'GROUP', 'HAVING', 'ORDER', 'LIMIT', 'OFFSET']
                if not any(after.upper().startswith(kw) for kw in valid_next):
                    raise QueryError(f"Syntaxe invalide après alias: '{after}'")

            subparser = SelectParser(subquery)
            parsed_subquery = subparser.parse()
            return {"type": "subquery", "query": parsed_subquery, "alias": alias}

        parts = from_str.split()
        if not parts:
            raise QueryError("Clause FROM vide")

        table_name = parts[0]
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            raise QueryError(f"Nom de table invalide: '{table_name}'")

        if len(parts) == 1:
            return {"type": "table", "name": table_name, "alias": None}

        if parts[1].upper() == "AS":
            if len(parts) < 3:
                raise QueryError("AS trouvé mais alias manquant")
            alias = parts[2]
        else:
            alias = parts[1]

        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', alias):
            raise QueryError(f"Alias invalide: '{alias}'")

        return {"type": "table", "name": table_name, "alias": alias}

    def _parse_single_join(self, join_str: str) -> Dict[str, Any]:
        join_str = join_str.strip()
        if not join_str:
            raise QueryError("JOIN vide")

        join_type = "INNER"
        is_natural = False

        if join_str.upper().startswith("NATURAL"):
            is_natural = True
            join_str = join_str[7:].strip()

        for jt in ["LEFT OUTER", "RIGHT OUTER", "FULL OUTER", "LEFT", "RIGHT", "FULL", "INNER", "CROSS"]:
            if join_str.upper().startswith(jt + " "):
                join_type = jt
                join_str = join_str[len(jt):].strip()
                break

        if not join_str.upper().startswith("JOIN"):
            raise QueryError(f"Mot-clé JOIN manquant après '{join_type}'")
        join_str = join_str[4:].strip()

        if not join_str:
            raise QueryError(f"Table manquante après {join_type} JOIN")

        if is_natural:
            table = self._parse_from_clause(join_str)
            return {"type": join_type, "natural": True, "table": table, "on": None}

        if join_type == "CROSS":
            table = self._parse_from_clause(join_str)
            return {"type": join_type, "natural": False, "table": table, "on": None}

        on_match = re.search(r'\s+ON\s+', join_str, re.IGNORECASE)
        if not on_match:
            raise QueryError(f"{join_type} JOIN nécessite une clause ON")

        table_part = join_str[:on_match.start()].strip()
        on_part = join_str[on_match.end():].strip()

        if not table_part or not on_part:
            raise QueryError(f"Table ou condition ON manquante dans {join_type} JOIN")

        table = self._parse_from_clause(table_part)
        condition = self._parse_condition(on_part)

        return {"type": join_type, "natural": False, "table": table, "on": condition}

    def _parse_condition(self, cond_str: str) -> Dict[str, Any]:
        cond_str = cond_str.strip()
        if not cond_str:
            raise QueryError("Condition vide")

        logical_ops = self._find_logical_operators(cond_str)
        if logical_ops:
            or_ops = [op for op in logical_ops if op[1].upper() == "OR"]
            and_ops = [op for op in logical_ops if op[1].upper() == "AND"]

            if or_ops:
                pos, op = or_ops[0]
                left = cond_str[:pos].strip()
                right = cond_str[pos + len(op):].strip()
                if not left or not right:
                    raise QueryError("Opérande manquante autour de OR")
                return {"type": "logical", "operator": "OR",
                        "left": self._parse_condition(left),
                        "right": self._parse_condition(right)}

            if and_ops:
                pos, op = and_ops[0]
                left = cond_str[:pos].strip()
                right = cond_str[pos + len(op):].strip()
                if not left or not right:
                    raise QueryError("Opérande manquante autour de AND")
                return {"type": "logical", "operator": "AND",
                        "left": self._parse_condition(left),
                        "right": self._parse_condition(right)}

        if cond_str.startswith('(') and cond_str.endswith(')'):
            inner = cond_str[1:-1].strip()
            if inner:
                return self._parse_condition(inner)

        # CORRECTION: Chercher les opérateurs même sans espaces
        # Ordre important: les opérateurs longs d'abord pour éviter les faux positifs
        for op in ["IS NOT NULL", "IS NULL"]:
            # Ces opérateurs nécessitent des espaces
            pattern = r'\s+' + re.escape(op) + r'\s*$'
            match = re.search(pattern, cond_str, re.IGNORECASE)
            if match:
                left = cond_str[:match.start()].strip()
                if not left:
                    raise QueryError(f"Opérande gauche manquante avant {op}")
                return {"type": "comparison", "operator": op.upper(), "left": left, "right": None}
        
        # Pour les opérateurs binaires, accepter avec ou sans espaces
        # Chercher manuellement en évitant les parenthèses et quotes
        for op in [">=", "<=", "<>", "!=", "=", ">", "<"]:
            i = 0
            paren_level = 0
            in_quote = False
            quote_char = None
            
            while i < len(cond_str):
                ch = cond_str[i]
                if ch in ["'", '"']:
                    if not in_quote:
                        in_quote = True
                        quote_char = ch
                    elif ch == quote_char and (i == 0 or cond_str[i-1] != '\\'):
                        in_quote = False
                        quote_char = None
                elif not in_quote:
                    if ch == '(':
                        paren_level += 1
                    elif ch == ')':
                        paren_level -= 1
                    elif paren_level == 0:
                        # Vérifier si l'opérateur commence ici
                        if cond_str[i:i+len(op)] == op:
                            # Il faut au moins un caractère à gauche
                            if i > 0:
                                left = cond_str[:i].strip()
                                right = cond_str[i+len(op):].strip()
                                if left and right:
                                    return {"type": "comparison", "operator": op.upper(), "left": left, "right": right}
                i += 1
        
        # Opérateurs avec mots-clés (nécessitent des espaces)
        for op in ["LIKE", "IN"]:
            pattern = r'\s+' + re.escape(op) + r'\s+'
            match = re.search(pattern, cond_str, re.IGNORECASE)
            if match:
                left = cond_str[:match.start()].strip()
                right = cond_str[match.end():].strip()
                if not left:
                    raise QueryError(f"Opérande gauche manquante avant {op}")
                if not right:
                    raise QueryError(f"Opérande droite manquante après {op}")
                return {"type": "comparison", "operator": op.upper(), "left": left, "right": right}

        return {"type": "expression", "value": cond_str}

    def _find_logical_operators(self, cond_str: str) -> List[Tuple[int, str]]:
        operators = []
        i = 0
        paren_level = 0
        in_quote = False
        quote_char = None
        while i < len(cond_str):
            ch = cond_str[i]
            if ch in ["'", '"']:
                if not in_quote:
                    in_quote = True
                    quote_char = ch
                elif ch == quote_char and (i == 0 or cond_str[i-1] != '\\'):
                    in_quote = False
                    quote_char = None
            elif not in_quote:
                if ch == '(':
                    paren_level += 1
                elif ch == ')':
                    paren_level -= 1
                elif paren_level == 0:
                    for op in ["AND", "OR"]:
                        op_len = len(op)
                        if i + op_len <= len(cond_str):
                            before_ok = i == 0 or not cond_str[i-1].isalnum()
                            after_ok = i + op_len >= len(cond_str) or not cond_str[i+op_len].isalnum()
                            if before_ok and after_ok and cond_str[i:i+op_len].upper() == op:
                                operators.append((i, op))
                                break
            i += 1
        return operators

    def _parse_column_list(self, col_list_str: str) -> List[str]:
        parts = self._split_sql_parts(col_list_str)
        columns = [p.strip() for p in parts if p.strip()]
        if not columns:
            raise QueryError("Liste de colonnes vide")
        return columns

    def _parse_order_by(self, order_str: str) -> List[Dict[str, Any]]:
        parts = self._split_sql_parts(order_str)
        result = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if part.upper().endswith(" DESC"):
                col = part[:-5].strip()
                direction = "DESC"
            elif part.upper().endswith(" ASC"):
                col = part[:-4].strip()
                direction = "ASC"
            else:
                col = part
                direction = "ASC"
            if not col:
                raise QueryError("Colonne manquante dans ORDER BY")
            result.append({"column": col, "direction": direction})
        return result

    def _parse_limit(self, limit_str: str) -> int:
        limit_str = limit_str.strip()
        if not limit_str.isdigit():
            raise QueryError(f"LIMIT invalide: '{limit_str}'")
        val = int(limit_str)
        if val < 0:
            raise QueryError("LIMIT doit être positif")
        return val

    def _parse_offset(self, offset_str: str) -> int:
        offset_str = offset_str.strip()
        if not offset_str.isdigit():
            raise QueryError(f"OFFSET invalide: '{offset_str}'")
        val = int(offset_str)
        if val < 0:
            raise QueryError("OFFSET doit être positif")
        return val

    def _extract_parenthesized(self, text: str) -> Tuple[str, str]:
        if not text.startswith('('):
            raise QueryError("Sous-requête doit commencer par '('")
        level = 0
        in_quote = False
        quote_char = None
        i = 0
        while i < len(text):
            ch = text[i]
            if ch in ["'", '"']:
                if not in_quote:
                    in_quote = True
                    quote_char = ch
                elif ch == quote_char and (i == 0 or text[i-1] != '\\'):
                    in_quote = False
                    quote_char = None
            elif not in_quote:
                if ch == '(':
                    level += 1
                elif ch == ')':
                    level -= 1
                    if level == 0:
                        return text[1:i], text[i+1:]
            i += 1
        raise QueryError("Parenthèse non fermée dans sous-requête")

    def _split_sql_parts(self, s: str) -> List[str]:
        parts = []
        current = []
        in_quote = False
        quote_char = None
        paren_level = 0
        for i, ch in enumerate(s):
            if ch in ["'", '"']:
                if not in_quote:
                    in_quote = True
                    quote_char = ch
                elif ch == quote_char and (i == 0 or s[i-1] != '\\'):
                    in_quote = False
                    quote_char = None
                current.append(ch)
            elif not in_quote:
                if ch == '(':
                    paren_level += 1
                    current.append(ch)
                elif ch == ')':
                    paren_level -= 1
                    current.append(ch)
                elif ch == ',' and paren_level == 0:
                    part = ''.join(current).strip()
                    if part:
                        parts.append(part)
                    current = []
                else:
                    current.append(ch)
            else:
                current.append(ch)
        if current:
            part = ''.join(current).strip()
            if part:
                parts.append(part)
        return parts