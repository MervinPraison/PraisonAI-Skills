# Data analysis skills

Use [Analyze data with agents](../skills/analyze-data-with-agents/SKILL.md) when a decision depends on a metric you want checked. The workflow splits the work into profiling, calculation, and independent verification. It also works as sequential passes in assistants without subagents. Try the [synthetic orders exercise](../skills/analyze-data-with-agents/references/worked-example.md) to see how duplicates, missing amounts, and actual zeros change what can be reported.

From this checkout, install the starter in PraisonAI with `praisonai skills install ./skills/analyze-data-with-agents` and check it with `praisonai skills reload`. Other assistants can use the entire folder through their [native installation path](install.md).

| What you need | Upstream skills |
| --- | --- |
| Explore files and check data before modeling | [CSV Workbench](../upstreams/csv-workbench.json), [pandas](../upstreams/pandas-pro.json), [Polars](../upstreams/polars.json), and [Exploratory Data Analysis](../upstreams/exploratory-data-analysis.json) |
| Write SQL or plan an analytical data model | [DuckDB SQL](../upstreams/motherduck-duckdb-sql.json), [MotherDuck Data Modeling](../upstreams/motherduck-model-data.json), [ClickHouse](../upstreams/clickhouse-best-practices.json), [Kusto Query Language](../upstreams/kql.json), and [BigQuery Pipeline Audit](../upstreams/bigquery-pipeline-audit.json) |
| Make an analysis repeatable | [Jupyter](../upstreams/jupyter.json) and [marimo](../upstreams/marimo-notebook.json) |
| Design or evaluate an experiment | [A/B Testing](../upstreams/ab-testing.json) |
| Present and review results | [Plotly](../upstreams/visualization.json), [Dashboard Specification](../upstreams/dashboard-specification.json), [Tableau Visualization Critique](../upstreams/viz-critique-pro-studio.json), and [Data Narrative Builder](../upstreams/data-narrative-builder.json) |
| Deliver results in Excel | [Excel Workbook Authoring](../upstreams/xlsx-author.json) |

For a pinned upstream skill, follow the [review and staging steps](upstream-skills.md). Its manifest links to the exact publisher revision and license evidence. Library-specific skills assume the relevant package is available to your assistant. CSV Workbench's source example uses `/mnt/data`. The Tableau critique can work from a supplied screenshot, and Excel workbook authoring uses `openpyxl` to write a file. Query drafting and code review can use supplied schemas and code. Live warehouse actions require an already authorized connection.

The current Anthropic data plugin and dbt Labs skills use host-specific metadata or dependencies beyond an individual portable skill folder. Use their published native routes if you need those workflows. [Anthropic data plugin](https://github.com/anthropics/knowledge-work-plugins/tree/main/data) · [dbt Labs skills](https://github.com/dbt-labs/dbt-agent-skills)
