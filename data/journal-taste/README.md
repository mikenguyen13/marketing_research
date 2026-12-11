# Journal taste data

Aggregates behind the chapter "How Journal Taste Moves" (`42c-journal-taste.qmd`).
Everything here is derived. No abstracts or other copyrighted text are stored in the
repository: the article-level cache lives in `data-raw/journal-taste/cache/`, which is
git-ignored and is rebuilt by the scripts.

## Pipeline

Run from `data-raw/journal-taste/` unless noted (Python 3.9+, standard library only):

1. `python 01_pull_openalex.py`: article metadata and abstracts from OpenAlex for the
   54 journals in `journals.csv` (UTD24, FT50 2016, and the three FT50 2026 additions), 2000 to 2026.
2. `python 02_backfill_abstracts.py`: missing abstracts from Crossref and Semantic Scholar.
3. `python 03_build.py`: classifies every research article with `taxonomy.py` and writes
   `jy_types.csv`, `jy_style.csv`, `jy_coverage.csv`.
4. `python 04_validation_sample.py score`: scores the classifier against the hand codes in
   `validation/codes_*.csv` and writes `validation_metrics.csv` and `validation_reliability.csv`.
   (`draw` creates a new sample. The 2026 sample, seed 20261210, is the fixed benchmark.)
5. From the repository root: `Rscript data-raw/journal-taste/05_analysis.R` (needs `data.table`).

## Files

| File | Unit | Content |
|---|---|---|
| `jy_types.csv` | journal x year | counts of research articles with an abstract (`n`) and of each type, design family, multi-method and primary design |
| `jy_style.csv` | journal x year | authors, solo share, references, pages, title and abstract length, non-US share, studies per lab paper, shares of abstracts with writing markers |
| `jy_coverage.csv` | journal x year | all works, non-research items, research articles, abstract source (OpenAlex, Crossref, Semantic Scholar, none) |
| `excluded_journal_years.csv` | journal x year | journal-years left out of type shares (abstract coverage below 50% or fewer than 10 abstracts) |
| `field_period_types.csv` | field x period x type | raw share and Rogan-Gladen corrected share (held-out error rates) |
| `field_period_types_balanced.csv` | field x period x type | shares for journals that pass the coverage rule in at least 20 of 26 years |
| `field_year_types.csv` | field x year x type | raw yearly shares |
| `journal_recent.csv` | journal x type | shares 2020 to 2026 |
| `style_trends.csv` | field x period | article-weighted writing and production measures |
| `trend_slopes.csv` | field x type | quasibinomial logit slope per decade with journal fixed effects, 2010 to 2025 |
| `forecasts.csv` | field x type x year | logit-linear trend forecasts 2026 to 2030 (shown for reference, see back-test) |
| `backtest.csv`, `backtest_summary.csv` | origin x field x type | 5-year-ahead errors of trend, damped trend and naive forecasts |
| `forecast_2030.csv` | field x type | published forecast: damped trend with an 80% range from back-test errors |
| `predictions_registered_2026.csv` | field x type | frozen copy of the 2026 forecasts, never overwritten, to be scored against 2028 to 2030 |
| `editor_events.csv` | transition x type | field-adjusted change around each editor-in-chief transition |
| `editor_pooled_test.csv` | type | transition years vs other years, permutation p-value |
| `validation_metrics.csv` | split x type | precision, recall, F1, FPR on the dev and held-out test halves |
| `validation_reliability.csv` | type | agreement and Cohen's kappa between two coders on 120 abstracts |

## Caveats

- Types are measured from titles and abstracts. Abstracts advertise, and advertising norms change.
- Archival research is undercounted (recall about 0.5 on the held-out set). Conceptual,
  review and methods papers are measured poorly. "New phenomenon" is not reliable (kappa 0).
- The hand codes were produced by language-model coders working blind from a written
  codebook (`data-raw/journal-taste/validation/CODEBOOK.md`), with a second coder on one
  quarter of the sample. A human recode of a subsample is the natural next check.
- Editor terms in `data-raw/journal-taste/editors.csv` mostly come from published term
  ranges, not from the date the editor began handling new submissions.
