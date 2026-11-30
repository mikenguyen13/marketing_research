# field-dynamics data

Inputs for `42b-field-dynamics.qmd`.

- `top4_keyword_counts.csv`: yearly counts of research articles (with an indexed
  abstract) in *Journal of Marketing*, *Journal of Marketing Research*, *Marketing
  Science*, and *Journal of Consumer Research*, 2000–2025, in total and whose title or
  abstract matches each term group listed in the chapter's figure caption. Source:
  OpenAlex `group_by=publication_year` queries, run 2026-11-29.
- `labor_*.csv`: aggregated tables of the 2020–2026 marketing academic job-market
  cycles (postings, interview slates, candidate profiles, placements, offers, tenure
  requirements). They aggregate a non-public, field-internal compilation of
  self-reported records. Only aggregates are stored here: no person or school names,
  cells with fewer than five observations suppressed. The record-level data are not
  part of this repository and must not be added to it.
