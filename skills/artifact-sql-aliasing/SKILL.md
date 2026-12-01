---
name: artifact-sql-aliasing
description: Use when writing or editing any SQL inside a dashboard, report, chart, or other artifact on this data model, especially raw SQL with CTEs, joins, subqueries or short table aliases (r, p, o, l, f), or when a user reports "column X does not exist", "R.RETURNS does not exist", or errors that only appear when "Enable SQL permissions enforcement for admins" is on. Gives the aliasing, CTE and SQL styling rules that keep artifact queries valid under the strict SQL parser used for explore users.
---

# Artifact SQL aliasing and styling

## Why this matters

When SQL permissions enforcement is on (explore users, Zoe chat for non-admins, and admins with
"Enable SQL permissions enforcement for admins"), every query goes through a strict SQL parser. If
one alias is bound to two different things in the same query, the parser resolves a column against the
wrong one and fails with `The column R.RETURNS does not exist or you do not have access to it`.

The same SQL runs fine when enforcement is off, so the bug stays hidden from admins and breaks every
explore user. Every artifact query must be written to pass the parser.

Confirmed failure (a product performance dashboard): a CTE read the refunds table as `r`
(`FROM ${T_REFUNDS} r`), then the outer query joined that CTE as `LEFT JOIN rets r`
and selected `r.returns`. The parser resolved `r.returns` against the physical refunds table, which has
no `RETURNS` column. Renaming the column did not help (`r.refund_amt` failed the same way). Only giving
the two references different aliases fixed it.

## Aliasing rules

Rule 1 is the confirmed cause of the failure and is mandatory. Rules 2 to 7 are conventions that make rule 1
violations impossible to write by accident; follow them for all new SQL.

1. **One alias, one meaning, per query.** Never reuse an alias for a physical table inside a CTE and again
   in the outer query, or in a different CTE of the same statement. A statement includes every fragment
   concatenated into it (for example shared CTE helpers built in JS).
2. **Never alias a CTE.** Reference a CTE by its own name: `FROM rets`, `LEFT JOIN rets ON rets.period = per.period`,
   `SELECT rets.returns`. Name CTEs descriptively and uniquely (`refund_totals`, not `r`).
3. **Physical tables get a `t_` prefix and a meaningful name**: `t_ord` (orders), `t_ord_facts` (order facts),
   `t_line` (line items), `t_ref` (refunds), `t_prod` (products). Single-letter aliases are forbidden.
4. **Subqueries get an `sq_` prefix**: `(SELECT ... ) sq_period`. Do not reuse the alias of a table that
   appears elsewhere in the statement (a period subquery named `p` while products are also `p` is a collision).
5. **Distinct aliases per scope.** If two CTEs read the same table, give each read its own alias
   (`t_line_gross`, `t_line_refund`).
6. **Output column aliases must not match any table, CTE or subquery alias**, and avoid naming a CTE
   output column after a measure word (`returns`, `orders`) when the same word is used as an alias anywhere.
   Prefer descriptive snake_case in CTEs (`refund_amount`, `gross_amount`) and rename to the artifact's
   expected column in the final SELECT (`refund_amount AS RETURNS`).
7. **Qualify every column** with its table, CTE or subquery name. No bare column names in joins.

## SQL styling for artifacts

- Use the workspace's warehouse dialect (the examples here are Snowflake). Fully qualified, double-quoted,
  upper-case physical names: `"<SCHEMA_NAME>"."<TABLE_NAME>"`, for example `"ANALYTICS"."REFUNDS"`.
  Keep schema and table names as JS constants (`T_REFUNDS`) and put the alias at the use site: `${T_REFUNDS} t_ref`.
- Upper-case keywords. One CTE per logical step, named for what it holds. Final SELECT last.
- Final SELECT returns upper-case column names (`WEEK_START`, `GROSS`, `RETURNS`). The JSX reads them
  verbatim, because column names are case-sensitive.
- Aggregate the many side (line items, refunds, discounts) in its own CTE keyed by order or period before
  joining. Never join line items and refunds directly and sum, as the join fans out.
- Reuse governed definitions where they exist (check `search_fields` first and build on the field's `sql`).
  Core metrics (for example revenue, discounts, returns, AOV) follow the workspace definitions. Do not invent variants.
- Date windows go in CTE `WHERE` or `JOIN ... ON` clauses with explicit casts (`::date`). Dates are
  interpolated from JS state only after validation (`isDate`).

## Correct pattern

```sql
WITH refund_totals AS (
  SELECT sq_win.period AS period, SUM(t_ref."AMOUNT") AS refund_amount
  FROM "ANALYTICS"."REFUNDS" t_ref
  JOIN "ANALYTICS"."ORDER_LINE_ITEMS" t_line ON t_line."LINE_ITEM_ID" = t_ref."LINE_ITEM_ID"
  JOIN filtered_orders ON filtered_orders.order_id = t_line."ORDER_ID"
  JOIN win sq_win ON t_ref."REFUNDED_AT"::date BETWEEN sq_win.s AND sq_win.e
  WHERE LOWER(COALESCE(t_ref."REFUND_STATUS", '')) <> 'cancelled'
  GROUP BY 1
)
SELECT sq_period.period AS PERIOD, COALESCE(refund_totals.refund_amount, 0) AS RETURNS
FROM (SELECT 'current' AS period UNION ALL SELECT 'prior') sq_period
LEFT JOIN refund_totals ON refund_totals.period = sq_period.period
```

Wrong (do not write): `FROM ${T_REFUNDS} r ...` in a CTE, then `LEFT JOIN rets r ...` and `r.returns` outside.

## Workflow when creating or editing an artifact

1. Search `search_fields` first. Prefer governed measures and fields. Raw physical SQL is only for logic
   the model cannot express.
2. Write each query following the rules above.
3. Run every query through `sql_query` before embedding it. Do this with the exact SQL the artifact will
   send. If enforcement is on, a parser failure surfaces here. If it is off, a pass proves nothing about
   aliasing, so step 4 is required.
4. Lint the source: `python /data_model/skills/artifact-sql-aliasing/scripts/lint_sql_aliases.py /mnt/data/source/<file>.jsx`.
   Fix every ERROR and re-run until it prints `OK`. Fix WARN items in any SQL you write or touch. The linter checks each function's SQL on
   its own. Also check by eye that fragments concatenated into one query (shared CTE helpers) do not reuse
   each other's aliases.
5. Never swallow a parser error by turning enforcement off or switching to a different query path. Fix the aliasing.
6. When editing an existing artifact, run the linter on the existing SQL first. Old queries may already
   contain collisions.

## Resources

- `/data_model/skills/artifact-sql-aliasing/scripts/lint_sql_aliases.py` reports ERROR for an alias bound to
  more than one source (exit 1) and WARN for CTEs referenced through an alias or aliases shorter than 3 characters.
