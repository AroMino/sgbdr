"""Exécuteur de requêtes SELECT - Version avec DEBUG complet"""

import pandas as pd
import re
from typing import Dict, Any, List, Tuple, Optional
from error.exceptions import QueryError
from models.table import Table


class SelectExecutor:
    """Exécute les requêtes SELECT avec support complet des alias et sous-requêtes"""

    def __init__(self, engine):
        self._engine = engine

    def execute(self, parsed: Dict[str, Any]) -> pd.DataFrame:
        """Exécute un SELECT"""
        try:
            print("\n" + "="*80)
            print("DÉBUT EXÉCUTION SELECT")
            print("="*80)
            
            # === 1. FROM + alias_map ===
            print("\n[ÉTAPE 1] FROM")
            result_table, alias_map = self._resolve_from(parsed['from'])
            print(f"  → Table chargée: {result_table.name or 'subquery'}")
            print(f"  → Alias: {result_table.alias}")
            print(f"  → Shape: {result_table.data.shape}")
            print(f"  → Colonnes: {list(result_table.data.columns)}")
            print(f"  → Alias map: {alias_map}")

            # === 2. JOINs ===
            if parsed['joins']:
                print(f"\n[ÉTAPE 2] JOINS ({len(parsed['joins'])} join(s))")
                for i, join in enumerate(parsed['joins']):
                    print(f"\n  JOIN #{i+1}: {join['type']}")
                    right_table, right_map = self._resolve_from(join['table'])
                    result_table, alias_map = self._apply_join(result_table, right_table, join, alias_map)
                    print(f"  → Shape après JOIN: {result_table.data.shape}")
                    print(f"  → Colonnes: {list(result_table.data.columns)}")

            # === 3. WHERE ===
            if parsed['where']:
                print(f"\n[ÉTAPE 3] WHERE")
                print(f"  → Condition: {parsed['where']}")
                print(f"  → Shape avant WHERE: {result_table.data.shape}")
                print(f"  → Colonnes disponibles: {list(result_table.data.columns)}")
                print(f"  → Alias map: {alias_map}")
                
                # Afficher quelques lignes avant filtrage
                print(f"\n  → Premières lignes AVANT WHERE:")
                print(result_table.data.head(3).to_string())
                
                mask = self._evaluate_condition(result_table.data, parsed['where'], alias_map)
                print(f"\n  → Mask type: {type(mask)}")
                print(f"  → Mask shape: {mask.shape if hasattr(mask, 'shape') else 'N/A'}")
                print(f"  → Mask values (premiers): {mask.head(10).tolist() if hasattr(mask, 'head') else mask}")
                print(f"  → Nombre de True: {mask.sum() if hasattr(mask, 'sum') else 'N/A'}")
                
                result_table.data = result_table.data[mask].reset_index(drop=True)
                print(f"  → Shape APRÈS WHERE: {result_table.data.shape}")
                
                # Afficher quelques lignes après filtrage
                print(f"\n  → Premières lignes APRÈS WHERE:")
                print(result_table.data.head(3).to_string())
            else:
                print(f"\n[ÉTAPE 3] WHERE - Pas de condition WHERE")

            # === 4. GROUP BY + agrégats ===
            agg_map = {}
            has_aggregate = any(c["type"] == "aggregate" for c in parsed["columns"])
            if has_aggregate:
                print(f"\n[ÉTAPE 4] GROUP BY + AGRÉGATS")
                result_table, agg_map = self._apply_group_by(result_table, parsed["group_by"], parsed["columns"], alias_map=alias_map)
                alias_map.update(agg_map)
                print(f"  → Shape après GROUP BY: {result_table.data.shape}")
            else:
                print(f"\n[ÉTAPE 4] GROUP BY - Pas d'agrégats")

            # === 5. SELECT (après GROUP BY si agrégats) ===
            select_map = {}
            if not has_aggregate:
                print(f"\n[ÉTAPE 5] SELECT")
                print(f"  → Colonnes demandées: {parsed['columns']}")
                print(f"  → Shape avant SELECT: {result_table.data.shape}")
                print(f"  → Colonnes avant SELECT: {list(result_table.data.columns)}")
                
                result_table, select_map = self._apply_select(result_table, parsed['columns'], alias_map)
                
                print(f"  → Shape après SELECT: {result_table.data.shape}")
                print(f"  → Colonnes après SELECT: {list(result_table.data.columns)}")
                alias_map.update(select_map)

            # === 6. HAVING ===
            if parsed['having']:
                print(f"\n[ÉTAPE 6] HAVING")
                mask = self._evaluate_condition(result_table.data, parsed['having'], alias_map)
                result_table.data = result_table.data[mask].reset_index(drop=True)
                print(f"  → Shape après HAVING: {result_table.data.shape}")

            # === 7. ORDER BY ===
            if parsed['order_by']:
                print(f"\n[ÉTAPE 7] ORDER BY")
                result_table = self._apply_order_by(result_table, parsed['order_by'], alias_map)

            # === 8. LIMIT / OFFSET ===
            if parsed['limit']:
                print(f"\n[ÉTAPE 8] LIMIT/OFFSET")
                offset = parsed.get('offset', 0)
                print(f"  → LIMIT: {parsed['limit']}, OFFSET: {offset}")
                result_table.data = result_table.data.iloc[offset:offset + parsed['limit']].reset_index(drop=True)
                print(f"  → Shape après LIMIT: {result_table.data.shape}")

            # === 9. Nettoyage final ===
            print(f"\n[ÉTAPE 9] NETTOYAGE FINAL")
            print(f"  → Colonnes avant nettoyage: {list(result_table.data.columns)}")
            result_df = self._clean_column_prefixes(result_table.data.copy())
            print(f"  → Colonnes après nettoyage: {list(result_df.columns)}")
            print(f"  → Shape finale: {result_df.shape}")

            # Affichage
            print("\n" + "="*80)
            print("RÉSULTAT FINAL")
            print("="*80)
            if result_df.empty:
                print("\n(0 ligne)\n")
            else:
                print(f"\n{len(result_df)} ligne(s)\n")

            return result_df

        except QueryError:
            raise
        except Exception as e:
            import traceback
            print("\n" + "="*80)
            print("ERREUR DÉTECTÉE")
            print("="*80)
            print(traceback.format_exc())
            raise QueryError(f"Erreur lors de l'exécution du SELECT : {e}")

    def _resolve_from(self, from_clause: Dict[str, Any]) -> Tuple[Table, dict]:
        if from_clause['type'] == 'table':
            table_name = from_clause['name']
            alias = from_clause.get('alias') or table_name
            table = self._engine.current_database.get_table(table_name)
            if not table:
                raise QueryError(f"Table '{table_name}' introuvable")

            df = table.data.copy()
            old_cols = list(df.columns)

            print(f"    → Colonnes originales: {old_cols}")

            # PRÉFIXER systématiquement toutes les colonnes
            df.columns = [f"{alias}__{col}" for col in old_cols]

            print(f"    → Colonnes préfixées: {list(df.columns)}")

            # Carte : alias.col → alias__col ET col → alias__col
            alias_map = {}
            for col in old_cols:
                prefixed = f"{alias}__{col}"
                alias_map[f"{alias}.{col}"] = prefixed
                alias_map[col] = prefixed

            return Table(data=df, name=table_name, alias=alias), alias_map

        elif from_clause['type'] == 'subquery':
            sub_df = self.execute(from_clause['query'])
            alias = from_clause.get('alias')
            if not alias:
                raise QueryError("Sous-requête dans FROM doit avoir un alias (AS ...)")

            old_cols = list(sub_df.columns)
            sub_df.columns = [f"{alias}__{col}" for col in old_cols]

            alias_map = {}
            for old in old_cols:
                prefixed = f"{alias}__{old}"
                alias_map[old] = prefixed
                alias_map[f"{alias}.{old}"] = prefixed

            return Table(data=sub_df, name=None, alias=alias), alias_map

        raise QueryError(f"Type FROM non supporté : {from_clause['type']}")

    def _apply_join(self, left_table: Table, right_table: Table, join_spec: Dict[str, Any], left_alias_map: dict) -> Tuple[Table, dict]:
        join_type = join_spec['type'].upper()
        condition = join_spec.get('on')
        is_natural = join_spec.get('natural', False)

        left_df = left_table.data.copy()
        right_df = right_table.data.copy()

        left_alias = left_table.alias or left_table.name
        right_alias = join_spec['table'].get('alias') or join_spec['table']['name']

        left_cols_original = [col.split('__')[-1] for col in left_df.columns]
        right_cols_original = [col.split('__')[-1] for col in right_df.columns]

        if is_natural:
            common_names = [c for c in left_cols_original if c in right_cols_original]
            
            if not common_names:
                result = pd.merge(left_df.assign(key=1), right_df.assign(key=1), on='key').drop('key', axis=1)
            else:
                common_left = [f"{left_alias}__{c}" for c in common_names]
                common_right = [f"{right_alias}__{c}" for c in common_names]
                
                how = {'LEFT': 'left', 'RIGHT': 'right', 'FULL': 'outer'}.get(join_type, 'inner')
                result = pd.merge(left_df, right_df, left_on=common_left, right_on=common_right, how=how, suffixes=('', '_dup'))
                
                for c in common_names:
                    right_col = f"{right_alias}__{c}"
                    if right_col in result.columns:
                        result = result.drop(columns=[right_col])
                
                result = result.loc[:, ~result.columns.str.endswith('_dup')]
        
        elif join_type == 'CROSS':
            result = pd.merge(left_df.assign(key=1), right_df.assign(key=1), on='key').drop('key', axis=1)
        
        elif condition:
            temp_alias_map = {}
            
            for col in left_df.columns:
                original = col.split('__')[-1]
                temp_alias_map[f"{left_alias}.{original}"] = col
                if original not in right_cols_original:
                    temp_alias_map[original] = col
            
            for col in right_df.columns:
                original = col.split('__')[-1]
                temp_alias_map[f"{right_alias}.{original}"] = col
                if original not in left_cols_original:
                    temp_alias_map[original] = col
            
            left_cond_str = condition['left']
            right_cond_str = condition['right']
            
            left_join_col = temp_alias_map.get(left_cond_str)
            right_join_col = temp_alias_map.get(right_cond_str)
            
            if not left_join_col:
                combined_cols = list(left_df.columns) + list(right_df.columns)
                virtual_df = pd.DataFrame(columns=combined_cols)
                left_join_col = self._resolve_name(left_cond_str, virtual_df, temp_alias_map)
            
            if not right_join_col:
                combined_cols = list(left_df.columns) + list(right_df.columns)
                virtual_df = pd.DataFrame(columns=combined_cols)
                right_join_col = self._resolve_name(right_cond_str, virtual_df, temp_alias_map)
            
            if not left_join_col or not right_join_col:
                raise QueryError(f"Colonnes de jointure introuvables: {condition['left']}, {condition['right']}")
            
            how = {'LEFT': 'left', 'RIGHT': 'right', 'FULL': 'outer', 'INNER': 'inner'}.get(join_type, 'inner')
            
            if condition['operator'] == '=':
                if left_join_col not in left_df.columns and left_join_col in right_df.columns:
                    left_join_col, right_join_col = right_join_col, left_join_col
                
                result = pd.merge(left_df, right_df, left_on=left_join_col, right_on=right_join_col, how=how, suffixes=('', '_dup'))
                result = result.loc[:, ~result.columns.str.endswith('_dup')]
            else:
                cross = pd.merge(left_df.assign(__key__=1), right_df.assign(__key__=1), on='__key__').drop('__key__', axis=1)
                try:
                    mask = self._evaluate_condition(cross, condition, temp_alias_map)
                    result = cross[mask].reset_index(drop=True)
                except Exception as e:
                    raise QueryError(f"Erreur lors de l'évaluation de la condition JOIN: {e}")
        
        else:
            result = pd.merge(left_df.assign(key=1), right_df.assign(key=1), on='key').drop('key', axis=1)

        full_alias_map = {}
        
        common_in_natural = []
        if is_natural:
            common_in_natural = [c for c in left_cols_original if c in right_cols_original]
        
        for col in result.columns:
            original = col.split('__')[-1]
            
            if col.startswith(f"{left_alias}__"):
                full_alias_map[f"{left_alias}.{original}"] = col
                if is_natural and original in common_in_natural:
                    full_alias_map[f"{right_alias}.{original}"] = col
            elif col.startswith(f"{right_alias}__"):
                full_alias_map[f"{right_alias}.{original}"] = col
            
            if original not in left_cols_original or original not in right_cols_original:
                full_alias_map[original] = col
            elif is_natural and original in common_in_natural:
                full_alias_map[original] = col
        
        return Table(data=result, name=None, alias=None), full_alias_map

    def _evaluate_condition(self, df: pd.DataFrame, condition: Dict, alias_map: dict = None) -> pd.Series:
        print(f"    [_evaluate_condition]")
        print(f"      → Type condition: {condition.get('type')}")
        print(f"      → DataFrame shape: {df.shape}")
        print(f"      → Colonnes disponibles: {list(df.columns)}")
        
        if df.empty:
            return pd.Series([], dtype=bool)

        ctype = condition.get('type')
        if ctype == 'logical':
            left = self._evaluate_condition(df, condition['left'], alias_map)
            right = self._evaluate_condition(df, condition['right'], alias_map)
            op = condition['operator'].upper()
            return left & right if op == 'AND' else left | right

        elif ctype == 'comparison':
            left_expr = condition['left']
            op = condition['operator'].upper()
            
            print(f"      → Comparaison: '{left_expr}' {op} '{condition.get('right')}'")

            if op in ['IS NULL', 'IS NOT NULL']:
                val = self._evaluate_expr(df, left_expr, alias_map)
                return pd.isna(val) if op == 'IS NULL' else pd.notna(val)

            right_expr = condition.get('right')
            left_val = self._evaluate_expr(df, left_expr, alias_map)
            right_val = self._evaluate_expr(df, right_expr, alias_map)
            
            print(f"      → Left val type: {type(left_val)}, shape: {left_val.shape if hasattr(left_val, 'shape') else 'N/A'}")
            print(f"      → Left val (premiers): {left_val.head().tolist() if hasattr(left_val, 'head') else left_val}")
            print(f"      → Right val type: {type(right_val)}, shape: {right_val.shape if hasattr(right_val, 'shape') else 'N/A'}")
            print(f"      → Right val (premiers): {right_val.head().tolist() if hasattr(right_val, 'head') else right_val}")

            if op == '=': 
                result = left_val == right_val
            elif op in ['!=', '<>']: 
                result = left_val != right_val
            elif op == '>': 
                result = left_val > right_val
            elif op == '<': 
                result = left_val < right_val
            elif op == '>=': 
                result = left_val >= right_val
            elif op == '<=': 
                result = left_val <= right_val
            elif op == 'LIKE':
                pattern = str(right_val.iloc[0]).replace('%', '.*').replace('_', '.')
                result = left_val.astype(str).str.match(f"^{pattern}$", na=False)
            elif op == 'IN':
                values = right_val.iloc[0] if isinstance(right_val.iloc[0], (list, tuple)) else [
                    v.strip().strip("'\"") for v in str(right_val.iloc[0]).strip('()').split(',')
                ]
                result = left_val.isin(values)
            else:
                result = pd.Series([True] * len(df))
            
            print(f"      → Résultat comparaison type: {type(result)}")
            print(f"      → Résultat (premiers): {result.head().tolist() if hasattr(result, 'head') else result}")
            return result

        return pd.Series([True] * len(df))

    def _evaluate_expr(self, df: pd.DataFrame, expr: Any, alias_map: dict = None) -> pd.Series:
        print(f"        [_evaluate_expr] Expression: '{expr}', Type: {type(expr)}")
        
        if expr is None:
            return pd.Series([None] * len(df))
        
        # Si c'est un int ou float Python natif, c'est un littéral
        if isinstance(expr, (int, float)) and not isinstance(expr, bool):
            return pd.Series([expr] * len(df))
        
        # Si c'est un bool Python natif
        if isinstance(expr, bool):
            return pd.Series([expr] * len(df))

        # Convertir en string pour analyse
        expr_str = str(expr).strip()
        
        # 1. NULL
        if expr_str.upper() == 'NULL':
            return pd.Series([None] * len(df))
        
        # 2. TRUE/FALSE
        if expr_str.upper() in ['TRUE', 'FALSE']:
            return pd.Series([expr_str.upper() == 'TRUE'] * len(df))
        
        # 3. Nombres entiers
        if re.match(r'^-?\d+$', expr_str):
            return pd.Series([int(expr_str)] * len(df))
        
        # 4. Nombres décimaux
        if re.match(r'^-?\d+\.\d+$', expr_str):
            return pd.Series([float(expr_str)] * len(df))
        
        # 5. Chaînes entre quotes (littéraux SQL)
        if expr_str.startswith(("'", '"')) and expr_str.endswith(("'", '"')):
            return pd.Series([expr_str[1:-1]] * len(df))
        
        # 6. Si ce n'est pas un littéral reconnu, c'est un nom de colonne
        resolved = self._resolve_name(expr_str, df, alias_map)
        print(f"        → Expression '{expr_str}' résolue en: '{resolved}'")
        
        if resolved:
            if resolved in df.columns:
                print(f"        → Colonne trouvée dans df, valeurs: {df[resolved].head().tolist()}")
                return df[resolved]
            else:
                print(f"        → ERREUR: Colonne résolue '{resolved}' pas dans df.columns!")
                print(f"        → Colonnes disponibles: {list(df.columns)}")

        raise QueryError(f"Expression invalide : '{expr}'")

    def _resolve_name(self, name: str, df: pd.DataFrame, alias_map: dict = None) -> Optional[str]:
        name = name.strip()
        print(f"          [_resolve_name] Résolution de: '{name}'")
        print(f"          → Colonnes df: {list(df.columns)}")
        print(f"          → Alias map keys: {list(alias_map.keys()) if alias_map else 'None'}")
        
        if not name:
            return None

        # 1. Nom exact
        if name in df.columns:
            print(f"          → Trouvé directement dans df.columns")
            return name

        # 2. Alias map
        if alias_map and name in alias_map:
            resolved = alias_map[name]
            print(f"          → Trouvé dans alias_map: '{name}' → '{resolved}'")
            if resolved in df.columns:
                return resolved
            else:
                print(f"          → ATTENTION: Résolu '{resolved}' mais pas dans df.columns!")

        # 3. Expression agrégat
        m = re.match(r'^(\w+)\s*\(\s*(.+?)\s*\)$', name, re.IGNORECASE)
        if m:
            func, inner = m.groups()
            key = f"{func.upper()}({inner})"
            key_ns = key.replace(" ", "")
            if alias_map:
                if key in alias_map and alias_map[key] in df.columns:
                    return alias_map[key]
                if key_ns in alias_map and alias_map[key_ns] in df.columns:
                    return alias_map[key_ns]
            for col in df.columns:
                if col.upper() in [key.upper(), key_ns.upper()]:
                    return col

        # 4. Préfixe implicite
        for col in df.columns:
            if col.endswith(f"__{name}"):
                print(f"          → Trouvé avec préfixe: '{col}'")
                return col

        print(f"          → PAS TROUVÉ!")
        return None

    def _apply_select(self, table: Table, columns: List[Dict], alias_map: dict) -> Tuple[Table, dict]:
        df = table.data.copy()
        print(f"    [_apply_select] df.shape initial: {df.shape}")
        print(f"    → df.columns: {list(df.columns)}")
        
        selected = {}
        select_alias_map = {}

        for col in columns:
            if col["type"] == "all":
                print(f"    → SELECT * détecté, retour de la table avec df")
                return Table(data=df, name=table.name, alias=table.alias), {}

            expr = col["expression"]
            alias = col.get("alias")

            if self._is_literal(expr):
                value = self._parse_literal(expr)
                final_name = alias or expr
                selected[final_name] = [value] * len(df)
            else:
                resolved = self._resolve_name(expr, df, alias_map)
                if not resolved:
                    raise QueryError(f"Colonne '{expr}' introuvable")
                
                if alias:
                    final_name = alias
                else:
                    if '.' in expr and not self._is_literal(expr):
                        final_name = resolved
                    else:
                        final_name = resolved.split('__')[-1]
                
                base_name = final_name
                counter = 1
                while final_name in selected:
                    final_name = f"{base_name}_{counter}"
                    counter += 1
                
                selected[final_name] = df[resolved]

            if alias:
                select_alias_map[expr.strip()] = final_name
                if col["type"] == "aggregate":
                    func_expr = f"{col['function'].upper()}({expr})"
                    select_alias_map[func_expr] = final_name
                    select_alias_map[func_expr.replace(" ", "")] = final_name
            select_alias_map[final_name] = final_name

        return Table(data=pd.DataFrame(selected)), select_alias_map

    def _apply_group_by(self, table: Table, group_cols: List[str], select_cols: List[Dict], alias_map: dict) -> Tuple[Table, dict]:
        df = table.data.copy()

        agg_cols = [c for c in select_cols if c["type"] == "aggregate"]
        plain_cols = [c for c in select_cols if c["type"] == "column" and c["expression"] != "*"]
        literal_cols = [c for c in plain_cols if self._is_literal(c["expression"])]
        column_refs = [c for c in plain_cols if not self._is_literal(c["expression"])]

        has_agg = bool(agg_cols)
        has_real_col = bool(column_refs)

        if has_agg and not has_real_col:
            row = {}
            for col in literal_cols:
                alias = col.get("alias") or col["expression"]
                row[alias] = self._parse_literal(col["expression"])
            for col in agg_cols:
                func = col["function"].upper()
                expr = col["expression"]
                alias = col.get("alias") or f"{func}({expr})"
                if expr == "*":
                    row[alias] = len(df) if func == "COUNT" else None
                else:
                    resolved = self._resolve_name(expr, df, alias_map)
                    if not resolved:
                        raise QueryError(f"Colonne '{expr}' introuvable")
                    data = df[resolved]
                    row[alias] = {
                        'COUNT': data.count(), 'SUM': data.sum(), 'AVG': data.mean(),
                        'MIN': data.min(), 'MAX': data.max()
                    }.get(func)
            return Table(data=pd.DataFrame([row])), {}

        if has_agg and has_real_col and not group_cols:
            raise QueryError("GROUP BY requis avec mélange colonnes/agrégats")

        if group_cols:
            resolved_group = []
            for col_expr in group_cols:
                resolved = self._resolve_name(col_expr, df, alias_map)
                if not resolved:
                    raise QueryError(f"Colonne GROUP BY '{col_expr}' introuvable")
                resolved_group.append(resolved)

            grouped = df.groupby(resolved_group, as_index=False)

            agg_dict = {}
            for col in agg_cols:
                func = col["function"].lower()
                if func == "avg":
                    func = "mean"
                expr = col["expression"]
                alias = col.get("alias") or f"{col['function'].upper()}({expr})"

                if expr == "*":
                    if col["function"].upper() != "COUNT":
                        raise QueryError("Seule COUNT(*) supportée")
                    temp = '__count_star__'
                    df[temp] = 1
                    agg_dict[alias] = (temp, 'sum')
                else:
                    resolved = self._resolve_name(expr, df, alias_map)
                    if not resolved:
                        raise QueryError(f"Colonne '{expr}' introuvable")
                    agg_dict[alias] = (resolved, func)

            result = grouped.agg(**agg_dict)
            result = result.drop(columns=[c for c in result.columns if c.startswith("__")], errors='ignore')
            result = result.reset_index(drop=True)

            final_data = {}
            for col in select_cols:
                if col["type"] == "all":
                    final_data.update({c: result[c] for c in result.columns})
                    break

                expr = col["expression"]
                alias = col.get("alias")

                if col["type"] == "aggregate":
                    func_expr = f"{col['function'].upper()}({expr})"
                    resolved = self._resolve_name(func_expr, result, alias_map) or \
                            self._resolve_name(func_expr.replace(" ", ""), result, alias_map)
                    if not resolved and alias and alias in result.columns:
                        resolved = alias
                    if not resolved:
                        raise QueryError(f"Colonne agrégée '{expr}' introuvable")
                    final_name = alias or resolved
                    final_data[final_name] = result[resolved]

                elif col["type"] == "column":
                    resolved = self._resolve_name(expr, result, alias_map)
                    if not resolved:
                        if alias and alias in result.columns:
                            resolved = alias
                        else:
                            raise QueryError(f"Colonne '{expr}' introuvable")
                    final_name = alias or resolved
                    final_data[final_name] = result[resolved]

                elif self._is_literal(expr):
                    value = self._parse_literal(expr)
                    final_name = alias or expr
                    final_data[final_name] = [value] * len(result)

            result = pd.DataFrame(final_data)

            agg_map = {}
            for col in agg_cols:
                func_expr = f"{col['function'].upper()}({col['expression']})"
                alias = col.get("alias") or func_expr
                agg_map[func_expr] = alias
                agg_map[func_expr.replace(" ", "")] = alias
                if col.get("alias"):
                    agg_map[col["alias"]] = alias

            return Table(data=result), agg_map

        return table, {}

    def _apply_order_by(self, table: Table, order_specs: List[Dict], alias_map: dict) -> Table:
        cols = []
        ascending = []
        for spec in order_specs:
            col_name = spec['column']
            resolved = self._resolve_name(col_name, table.data, alias_map)
            if not resolved:
                raise QueryError(f"Colonne ORDER BY '{col_name}' introuvable")
            cols.append(resolved)
            ascending.append(spec['direction'].upper() == 'ASC')
        sorted_df = table.data.sort_values(by=cols, ascending=ascending).reset_index(drop=True)
        return Table(data=sorted_df)

    def _clean_column_prefixes(self, df: pd.DataFrame) -> pd.DataFrame:
        clean = {}
        used = set()
        for col in df.columns:
            name = col
            
            for prefix in ['__L__', '__R__']:
                name = name.replace(prefix, '')
            
            if '__' in name:
                parts = name.split('__', 1)
                if len(parts) == 2:
                    name = parts[1]
            
            final = name
            i = 1
            while final in used:
                final = f"{name}_{i}"
                i += 1
            
            clean[col] = final
            used.add(final)
        
        return df.rename(columns=clean)

    def _is_literal(self, expr: str) -> bool:
        expr = expr.strip()
        return bool(
            re.match(r'^-?\d+(\.\d+)?', expr) or
            expr.upper() in ['TRUE', 'FALSE', 'NULL'] or
            (expr.startswith(("'", '"')) and expr.endswith(("'", '"')))
        )

    def _parse_literal(self, expr: str):
        expr = expr.strip()
        if expr.upper() == 'NULL':
            return None
        if expr.upper() in ['TRUE', 'FALSE']:
            return expr.upper() == 'TRUE'
        if re.match(r'^-?\d+', expr):
            return int(expr)
        if re.match(r'^-?\d+\.\d+', expr):
            return float(expr)
        if expr.startswith(("'", '"')) and expr.endswith(("'", '"')):
            return expr[1:-1]
        return expr

    def _resolve_column_name(self, df: pd.DataFrame, col_expr: str) -> Optional[str]:
        col_expr = col_expr.strip()
        if col_expr in df.columns:
            return col_expr
        for prefix in ['__L__', '__R__']:
            if f"{prefix}{col_expr}" in df.columns:
                return f"{prefix}{col_expr}"
        for col in df.columns:
            if col.endswith(f"__{col_expr}"):
                return col
        if '.' in col_expr:
            parts = col_expr.split('.', 1)
            if len(parts) == 2:
                qualifier, name = parts
                col = f"{qualifier}__{name}"
                if col in df.columns:
                    return col
        return None