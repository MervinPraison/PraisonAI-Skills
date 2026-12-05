# Analysis brief

Use the same brief for each pass. Keep the source read-only and pass only the data the role needs.

| Field | What to record |
| --- | --- |
| Question and output | What decision or comparison the result should support |
| Input and grain | File, sheet, or query revision, time window, and what each row represents |
| Scope and units | Included records, time zone where material, units, and keys for grouping or joining |
| Metric rules | Formula, denominator, duplicate handling, missing values, and treatment of zero |
| Evidence | Row counts, calculation steps, and where the result can be reproduced |

## Role outputs

- **Profiler** returns key and row counts, quality issues, affected metrics, and any decision needed before calculation.
- **Analyst** returns the results, units, filter counts, formulas, and limitations.
- **Reviewer** returns independently calculated values, the method used, the differences found on comparison, and the specific correction or open question for each one.
