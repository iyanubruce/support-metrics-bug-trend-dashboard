# Resume / LinkedIn Copy

## Resume project entry

**Support Metrics & Bug Trend SQL Dashboard** — Public GitHub portfolio project
- Analyzed 100,000 technical IT support tickets (Kaggle, CC BY 4.0) in SQLite/PostgreSQL; wrote six SQL analyses covering FRT (avg/median/P90/SLA attainment), CSAT by issue type and product area, top recurring bug tags, monthly trends, and a transparent Bug Priority Index.
- Built a Looker Studio-ready reporting package (ticket-level and normalized tag sources, calculated fields, dashboard spec) plus a self-contained interactive HTML dashboard verified against SQL outputs.
- Wrote a 1-page Monthly Product Feedback Brief prioritizing the top 3 bug clusters with evidence, engineering asks, support actions, and documented methodology/limitations (including a seeded FRT model because raw data lacked reply timestamps).

## LinkedIn / portfolio blurb

I built a Support Metrics & Bug Trend SQL Dashboard on 100,000 technical IT support tickets. It uses SQLite/PostgreSQL window functions, CTEs, conditional aggregation, and a normalized tag model to compute First Response Time, per-priority SLA attainment, CSAT by category, and recurring bug tags, then ranks the top bugs with a transparent composite priority index. The repo ships the SQL, exported results, a Looker Studio data package + spec, an interactive dashboard preview, and a one-page monthly product feedback brief for Engineering.

## Short bullet variants

- Wrote SQL (window functions, CTEs, conditional aggregation) over 100k support tickets to quantify FRT/SLA, CSAT by category, and recurring bug tags.
- Built a Looker Studio-ready dashboard package and one-page Monthly Product Feedback Brief ranking the top 3 bugs for engineering.
- Documented data gaps transparently: derived a seeded FRT model and normalized symptom tags with integrity checks and methodology notes.
