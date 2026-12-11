# Journal taste: shares, trends, back-tested forecasts, editor event study.
#
# Inputs (all in data/journal-taste/, written by 03_build.py and 04_validation_sample.py):
#   jy_types.csv, jy_style.csv, jy_coverage.csv, validation_metrics.csv
#   plus data-raw/journal-taste/editors.csv
# Outputs (data/journal-taste/):
#   field_period_types.csv   field x period shares, raw and misclassification-corrected
#   field_year_types.csv     field x year raw shares (journal-years passing the coverage rule)
#   journal_recent.csv       journal x type shares, 2020-2026
#   style_trends.csv         field x period writing and production measures
#   trend_slopes.csv         field x type logit slope per decade, 2010-2025
#   forecasts.csv            field x type trend forecasts to 2030 with 80% intervals
#   backtest.csv             rolling-origin 5-year-ahead errors: trend vs naive
#   editor_events.csv        type-share change around editor transitions, with placebo percentile
#   excluded_journal_years.csv
#
# Run from the repository root:  Rscript data-raw/journal-taste/05_analysis.R
suppressPackageStartupMessages(library(data.table))
set.seed(20261210)

D   <- "data/journal-taste"
RAW <- "data-raw/journal-taste"
LAST_FULL <- 2025          # 2026 is a partial year: shown, never used to fit trends
MIN_COV   <- 0.5           # journal-year enters type shares only if >= 50% of research articles have an abstract
MIN_N     <- 10            # and at least 10 abstracts

ty  <- fread(file.path(D, "jy_types.csv"))
st  <- fread(file.path(D, "jy_style.csv"))
cv  <- fread(file.path(D, "jy_coverage.csv"))
val <- fread(file.path(D, "validation_metrics.csv"))
ed  <- fread(file.path(RAW, "editors.csv"))

TYPES <- c("lab_experiment", "field_experiment", "quasi_experiment", "structural", "archival", "survey",
           "qualitative", "analytical", "optimization", "simulation", "conceptual", "review",
           "ml_computational", "prescriptive", "methods", "descriptive", "replication", "new_phenomenon")
KEY <- c("lab_experiment", "field_experiment", "quasi_experiment", "archival", "survey", "qualitative",
         "analytical", "optimization", "conceptual", "ml_computational", "multi_method")

# ---- coverage rule -----------------------------------------------------------------------
ty <- merge(ty, cv[, .(journal, year, n_research)], by = c("journal", "year"))
ty[, coverage := fifelse(n_research > 0, n / n_research, 0)]
ty[, keep := coverage >= MIN_COV & n >= MIN_N]
fwrite(ty[keep == FALSE & year <= LAST_FULL, .(journal, field, year, n_research, n_abstract = n, coverage = round(coverage, 3))],
       file.path(D, "excluded_journal_years.csv"))
tk <- ty[keep == TRUE & field != "Practitioner"]

per <- function(y) cut(y, c(1999, 2004, 2009, 2014, 2019, 2024, 2026),
                       labels = c("2000-04", "2005-09", "2010-14", "2015-19", "2020-24", "2025-26"))

# ---- misclassification correction (Rogan-Gladen with held-out test metrics) ---------------
tv <- val[split == "test"]
tv[, sens := tp / (tp + fn)]
tv[, spec := tn / (tn + fp)]
rg <- function(p, s, q) {           # p observed share, s sensitivity, q specificity
  j <- s + q - 1
  out <- (p + q - 1) / j
  out[!is.finite(out) | j < 0.2] <- NA_real_   # correction undefined when the dictionary is near chance
  pmin(pmax(out, 0), 1)
}

# ---- field x period shares ---------------------------------------------------------------
long <- melt(tk, id.vars = c("journal", "field", "year", "n"), measure.vars = c(TYPES, "multi_method"),
             variable.name = "type", value.name = "count")
long[, period := per(year)]
fp <- long[, .(n = sum(n), count = sum(count), n_journals = uniqueN(journal)), by = .(field, period, type)]
fp[, share := count / n]
fp <- merge(fp, tv[, .(type, sens, spec)], by = "type", all.x = TRUE)
fp[, share_corrected := rg(share, sens, spec)]
fp[, `:=`(share = round(share, 4), share_corrected = round(share_corrected, 4), sens = NULL, spec = NULL)]
setorder(fp, field, type, period)
fwrite(fp, file.path(D, "field_period_types.csv"))

# balanced panel: journals that pass the coverage rule in at least 20 of the 26 years 2000-2025,
# so that period-to-period changes are not driven by journals entering or leaving the sample
bal_j <- tk[year %between% c(2000, LAST_FULL), .(yrs = uniqueN(year)), by = journal][yrs >= 20, journal]
fpb <- long[journal %in% bal_j, .(n = sum(n), count = sum(count), n_journals = uniqueN(journal),
                                  journals = paste(sort(unique(journal)), collapse = " ")), by = .(field, period, type)]
fpb[, share := round(count / n, 4)]
setorder(fpb, field, type, period)
fwrite(fpb, file.path(D, "field_period_types_balanced.csv"))

fy <- long[, .(n = sum(n), count = sum(count)), by = .(field, year, type)]
fy[, share := round(count / n, 4)]
fwrite(fy, file.path(D, "field_year_types.csv"))

jr <- long[year >= 2020, .(n = sum(n), count = sum(count)), by = .(journal, field, type)]
jr[, share := round(count / n, 4)]
fwrite(jr, file.path(D, "journal_recent.csv"))

# ---- writing and production norms --------------------------------------------------------
st[, period := per(year)]
num <- setdiff(names(st), c("journal", "field", "year", "period", "n_articles", "n_lab_with_count"))
st[, (num) := lapply(.SD, as.numeric), .SDcols = num]
sw <- st[field != "Practitioner" & year <= 2026,
         c(list(n_articles = sum(n_articles)),
           lapply(.SD, function(x) round(weighted.mean(x, n_articles, na.rm = TRUE), 3))),
         by = .(field, period), .SDcols = num]
setorder(sw, field, period)
fwrite(sw, file.path(D, "style_trends.csv"))

# ---- trend slopes 2010-2025 (quasibinomial, journal fixed effects) ------------------------
slope_one <- function(d) {
  if (sum(d$count) < 20 || uniqueN(d$journal) < 1) return(NULL)
  f <- if (uniqueN(d$journal) > 1) cbind(count, n - count) ~ I((year - 2017) / 10) + factor(journal)
       else cbind(count, n - count) ~ I((year - 2017) / 10)
  m <- try(glm(f, family = quasibinomial, data = d), silent = TRUE)
  if (inherits(m, "try-error")) return(NULL)
  b <- coef(summary(m))[2, ]
  data.table(logit_slope_decade = round(b[1], 3), se = round(b[2], 3), t = round(b[3], 2),
             share_2010_14 = round(sum(d$count[d$year <= 2014]) / sum(d$n[d$year <= 2014]), 4),
             share_2020_24 = round(sum(d$count[d$year %between% c(2020, 2024)]) / sum(d$n[d$year %between% c(2020, 2024)]), 4))
}
sl <- long[year %between% c(2010, LAST_FULL), slope_one(.SD), by = .(field, type)]
sl[, pp_change := round(100 * (share_2020_24 - share_2010_14), 1)]
fwrite(sl, file.path(D, "trend_slopes.csv"))

# ---- forecasts: logit-linear trend on field aggregate, 2014-2025, to 2030 ------------------
agg <- long[, .(n = sum(n), count = sum(count)), by = .(field, type, year)]
fit_fc <- function(d, from, to, h_years) {
  d <- d[year %between% c(from, to)]
  if (nrow(d) < 6 || sum(d$count) < 10) return(NULL)
  m <- glm(cbind(count, n - count) ~ year, family = quasibinomial, data = d)
  phi <- max(1, summary(m)$dispersion)
  nd <- data.table(year = h_years)
  pr <- predict(m, nd, type = "link", se.fit = TRUE)
  # 80% interval for the share in a future year: trend uncertainty plus year-to-year overdispersion
  n_bar <- mean(tail(d$n, 3))
  p_hat <- plogis(pr$fit)
  v_year <- phi / (n_bar * p_hat * (1 - p_hat))     # binomial-scale variance on the logit scale, inflated by phi
  sd_tot <- sqrt(pr$se.fit^2 + v_year)
  data.table(year = h_years, fc = p_hat, lo80 = plogis(pr$fit - 1.2816 * sd_tot), hi80 = plogis(pr$fit + 1.2816 * sd_tot))
}
fc <- agg[type %in% KEY, fit_fc(.SD, 2014, LAST_FULL, 2026:2030), by = .(field, type)]
last <- agg[type %in% KEY & year %between% c(LAST_FULL - 2, LAST_FULL), .(share_2023_25 = sum(count) / sum(n)), by = .(field, type)]
fc <- merge(fc, last, by = c("field", "type"))
fc[, c("fc", "lo80", "hi80", "share_2023_25") := lapply(.SD, round, 4), .SDcols = c("fc", "lo80", "hi80", "share_2023_25")]
fwrite(fc, file.path(D, "forecasts.csv"))

# ---- back-test: rolling origins, 10-year window, 5-year horizon ---------------------------
bt <- rbindlist(lapply(2012:(LAST_FULL - 5), function(o) {
  agg[type %in% KEY, {
    f <- fit_fc(.SD, o - 9, o, o + 5)
    act <- .SD[year == o + 5]
    naive <- .SD[year %between% c(o - 2, o), sum(count) / sum(n)]
    if (is.null(f) || nrow(act) == 0) NULL else
      data.table(origin = o, actual = act$count / act$n, trend = f$fc, naive = naive,
                 covered80 = act$count / act$n >= f$lo80 & act$count / act$n <= f$hi80)
  }, by = .(field, type)]
}))
bt[, damped := naive + 0.5 * (trend - naive)]
bt[, `:=`(err_trend = abs(trend - actual), err_naive = abs(naive - actual), err_damped = abs(damped - actual))]
fwrite(bt[, lapply(.SD, function(x) if (is.numeric(x)) round(x, 4) else x)], file.path(D, "backtest.csv"))
cat("\nBack-test (5-year horizon), mean absolute error in percentage points:\n")
bts <- bt[, .(cases = .N, mae_trend = round(100 * mean(err_trend), 2), mae_damped = round(100 * mean(err_damped), 2),
              mae_naive = round(100 * mean(err_naive), 2), trend_wins = round(mean(err_trend < err_naive), 3),
              damped_wins = round(mean(err_damped < err_naive), 3), cover80_model = round(mean(covered80), 3))]
print(bts)
btt <- bt[, .(cases = .N, mae_trend = round(100 * mean(err_trend), 2), mae_damped = round(100 * mean(err_damped), 2),
              mae_naive = round(100 * mean(err_naive), 2), q80_naive_err = round(100 * quantile(err_naive, 0.8), 2)), by = type]
print(btt)
fwrite(rbind(cbind(type = "ALL", bts[, .(cases, mae_trend, mae_damped, mae_naive)]), btt[, .(type, cases, mae_trend, mae_damped, mae_naive)]),
       file.path(D, "backtest_summary.csv"))

# Published forecast: naive anchor (2023-25 share), damped-trend point, and an 80% band from the
# empirical 80th percentile of 5-year naive errors for that type in the back-test (calibrated by construction).
q80 <- bt[, .(q80 = quantile(err_naive, 0.8)), by = type]
f30 <- merge(fc[year == 2030, .(field, type, trend_2030 = fc)], last, by = c("field", "type"))
f30 <- merge(f30, q80, by = "type")
f30[, damped_2030 := share_2023_25 + 0.5 * (trend_2030 - share_2023_25)]
f30[, `:=`(lo80 = pmax(0, damped_2030 - q80), hi80 = pmin(1, damped_2030 + q80))]
f30[, c("trend_2030", "share_2023_25", "damped_2030", "lo80", "hi80", "q80") :=
      lapply(.SD, round, 4), .SDcols = c("trend_2030", "share_2023_25", "damped_2030", "lo80", "hi80", "q80")]
fwrite(f30, file.path(D, "forecast_2030.csv"))
# Registered predictions: written once and never overwritten, so later runs can score them.
REG <- file.path(D, "predictions_registered_2026.csv")
if (!file.exists(REG)) {
  fwrite(f30[field %in% c("Marketing", "Management", "Finance", "Accounting", "Information Systems", "Operations", "Economics")
             & type %in% c("lab_experiment", "field_experiment", "quasi_experiment", "archival", "qualitative", "analytical",
                           "optimization", "ml_computational", "multi_method"),
             .(registered = "2026-12-10", target_period = "2028-2030", field, type, baseline_2023_25 = share_2023_25,
               point = damped_2030, lo80, hi80)], REG)
}

# ---- editor transitions: transition years vs other years, net of same-field journals -------
# Most journals here change editor-in-chief every three years, so there are no long quiet spells to use
# as placebos. The test asks instead whether the change in a journal's type mix around a transition year
# is larger than the change around that journal's non-transition years, after removing the change that
# other journals in the same field saw over the same window (a field-year adjustment).
EV_TYPES <- c("lab_experiment", "field_experiment", "quasi_experiment", "archival", "survey", "analytical",
              "qualitative", "conceptual", "multi_method")
jl <- long[type %in% EV_TYPES, .(journal, field, year, type, n, count)]
yrs <- 2004:(LAST_FULL - 3)
diffs <- rbindlist(lapply(yrs, function(t) {
  pre <- jl[year %between% c(t - 2, t), .(cp = sum(count), np = sum(n), yp = uniqueN(year)), by = .(journal, field, type)]
  post <- jl[year %between% c(t + 1, t + 3), .(cq = sum(count), nq = sum(n), yq = uniqueN(year)), by = .(journal, field, type)]
  m <- merge(pre, post, by = c("journal", "field", "type"))[yp == 3 & yq == 3]
  m[, .(journal, field, type, t = t, d = cq / nq - cp / np)]
}))
diffs[, d_adj := d - (sum(d) - d) / pmax(.N - 1, 1), by = .(field, type, t)]   # minus mean of other journals in field
diffs[, n_field := .N, by = .(field, type, t)]
diffs <- diffs[n_field >= 2]
trans <- unique(ed[, .(journal, editor, t = start_year)])
ej <- unique(ed$journal)
dj <- diffs[journal %in% ej]
dj <- merge(dj, trans, by = c("journal", "t"), all.x = TRUE)
dj[, transition := !is.na(editor)]
evr <- dj[transition == TRUE, .(journal, editor, start_year = t, type, change_pp = round(100 * d, 2),
                                change_adj_pp = round(100 * d_adj, 2))]
evr <- merge(evr, dj[transition == FALSE, .(placebo_abs_median_pp = round(100 * median(abs(d_adj)), 2),
                                            n_placebo = .N), by = .(journal, type)], by = c("journal", "type"), all.x = TRUE)
evr[, pctile_abs := mapply(function(jj, kk, x) {
  pl <- dj[transition == FALSE & journal == jj & type == kk, abs(100 * d_adj)]
  if (length(pl) < 5) NA_real_ else round(mean(pl <= abs(x)), 3)
}, journal, type, change_adj_pp)]
fwrite(evr, file.path(D, "editor_events.csv"))
# pooled test: are |adjusted changes| larger in transition years? (permutation within journal x type)
obs <- dj[, .(m = mean(abs(d_adj[transition])) - mean(abs(d_adj[!transition]))), by = type]
perm <- replicate(2000, {
  dj[, tp := sample(transition), by = .(journal, type)]
  dj[, mean(abs(d_adj[tp])) - mean(abs(d_adj[!tp])), by = type]$V1
})
obs[, p_perm := rowMeans(abs(perm) >= abs(m))]
obs[, `:=`(diff_pp = round(100 * m, 2), m = NULL)]
obs <- merge(obs, dj[, .(n_transition_cells = sum(transition), n_other_cells = sum(!transition),
                         mean_abs_transition_pp = round(100 * mean(abs(d_adj[transition])), 2),
                         mean_abs_other_pp = round(100 * mean(abs(d_adj[!transition])), 2)), by = type], by = "type")
fwrite(obs, file.path(D, "editor_pooled_test.csv"))
cat("\nEditor transitions vs other years (field-adjusted |change|, pp):\n")
print(obs)
cat("\nwrote", D, "\n")
