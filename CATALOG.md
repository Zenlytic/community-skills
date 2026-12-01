# Skill Catalog

The authoritative index of skills in this library. Zoë reads this file to discover what's
available; **keep it in sync when adding, renaming, or removing a skill.**

| Skill | Path | What it does |
|-------|------|--------------|
| `artifact-sql-aliasing` | [`skills/artifact-sql-aliasing/SKILL.md`](skills/artifact-sql-aliasing/SKILL.md) | When writing or editing SQL inside a dashboard, report, chart, or other artifact: aliasing, CTE, and styling rules that keep queries valid under the strict SQL parser. |
| `data-viz-standards` | [`skills/data-viz-standards/SKILL.md`](skills/data-viz-standards/SKILL.md) | Standards for any chart, dashboard, diagram, or HTML report Zoë produces: picks the chart type from the analysis intent, derives an accessible palette (including from a brand color), and applies storytelling and layout rules. |
| `self-diagnosis` | [`skills/self-diagnosis/SKILL.md`](skills/self-diagnosis/SKILL.md) | Forensically diagnoses why Zoë chose, missed, or misapplied a skill, metric, measure, or field definition in an earlier turn, and identifies how to prevent recurrence. |
| _(template)_ | [`skills/_template/SKILL.md`](skills/_template/SKILL.md) | Starting point for a new skill — copy, rename, fill in. Not a real skill; keep `enabled: false`. |

<!--
When you add a skill, append a row above in the form:

| `skill-name` | [`skills/skill-name/SKILL.md`](skills/skill-name/SKILL.md) | One-line summary of when Zoë should use it. |

Keep the table alphabetical by skill name (the template row stays at the bottom).
-->
