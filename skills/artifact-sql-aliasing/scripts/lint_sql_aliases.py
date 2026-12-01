#!/usr/bin/env python3
"""Lint artifact SQL for alias collisions that break under SQL permission enforcement.

Usage: python /data_model/skills/artifact-sql-aliasing/scripts/lint_sql_aliases.py /mnt/data/source/dashboard.jsx

Each top-level `function` / `const` block is treated as one SQL scope. Within a block, every
FROM/JOIN binding and every `) alias` subquery binding is recorded.
ERROR (exit 1): the same alias is bound to more than one source (e.g. `${T_REFUNDS} r` and `rets r`).
  This is the confirmed cause of "column R.RETURNS does not exist" under SQL permission enforcement.
WARN (style convention, exit 0): a CTE referenced through an alias instead of its own name, or an
  alias shorter than 3 characters (single letters are how collisions happen).
Shared fragments (e.g. a BASE_CTE helper embedded in several queries) are linted as their own block,
so also keep aliases unique ACROSS fragments that get concatenated into one query.
"""
import re, sys

KW = {"ON", "WHERE", "LEFT", "RIGHT", "INNER", "FULL", "CROSS", "JOIN", "GROUP", "ORDER", "LIMIT",
      "UNION", "SELECT", "FROM", "AND", "OR", "USING", "LATERAL", "AS", "HAVING", "QUALIFY"}

src = open(sys.argv[1]).read()
blocks = re.split(r"(?m)^(?=(?:function|const)\s)", src)
cte_re = re.compile(r"(?:\bWITH\s+|,\s*)(\w+)\s+AS\s*\(", re.I)
bind_re = re.compile(r"\b(?:FROM|JOIN)\s+([\w\.\"\$\{\}]+)(?:\s+(?:AS\s+)?(\w+))?", re.I)
sub_re = re.compile(r"\)\s+(?:AS\s+)?([A-Za-z_]\w*)(?=\s*(?:\n|,|\)|$|\bON\b|\bLEFT\b|\bJOIN\b|\bWHERE\b|\bGROUP\b|\bORDER\b|\bFULL\b|\bINNER\b|\bCROSS\b))", re.I)
problems = 0
warnings = 0
for blk in blocks:
    if not re.search(r"\b(?:FROM|JOIN)\b", blk, re.I):
        continue
    name = re.match(r"(?:function|const)\s+(\w+)", blk)
    name = name.group(1) if name else "<top>"
    ctes = {m.group(1).lower() for m in cte_re.finditer(blk)}
    binds = {}
    for m in bind_re.finditer(blk):
        source, alias = m.group(1), m.group(2)
        if alias and alias.upper() not in KW:
            binds.setdefault(alias.lower(), set()).add(source)
            if source.lower() in ctes:
                warnings += 1
                print(f"WARN  [{name}] CTE '{source}' is referenced through alias '{alias}'. Reference it by its own name.")
    for m in sub_re.finditer(blk):
        alias = m.group(1)
        if alias.upper() not in KW:
            binds.setdefault(alias.lower(), set()).add("<subquery>")
    for alias, sources in binds.items():
        if len(sources) > 1:
            problems += 1
            print(f"ERROR [{name}] alias '{alias}' is bound to multiple sources: {sorted(sources)}")
        if len(alias) < 3:
            warnings += 1
            print(f"WARN  [{name}] alias '{alias}' is too short. Use a descriptive 3+ character alias (t_ prefix for tables, sq_ for subqueries).")
print(f"{problems} error(s), {warnings} style warning(s)")
if not problems: print("OK: no alias collisions found")
sys.exit(1 if problems else 0)
