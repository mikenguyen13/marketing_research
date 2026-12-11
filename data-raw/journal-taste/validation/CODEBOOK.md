# Codebook: paper types from title and abstract

Code each paper from its title and abstract only. Assign every type that the
abstract shows the paper uses as a substantial part of its evidence or argument
(multi-label). Do not guess from the journal or topic. If the abstract does not
say how the evidence was produced, assign no data type.

| code | assign when the paper... |
|---|---|
| analytical | builds and solves a formal economic or game-theoretic model (equilibrium, optimal contract, mechanism, signaling, principal-agent, stylized model with propositions) |
| optimization | develops or analyzes an optimization model, algorithm, heuristic, approximation, or decision policy (OR/OM style), including bandit/learning algorithms with regret bounds |
| simulation | uses simulation or agent-based/computational models as main evidence |
| conceptual | develops theory, a framework, typology or propositions without its own data or formal model |
| review | reviews or synthesizes a literature, including meta-analysis and bibliometric reviews |
| lab_experiment | reports controlled experiments with participants (lab, online panel, MTurk/Prolific, vignette/scenario), typically "Studies 1-N" |
| field_experiment | randomizes a treatment in a natural setting (field experiment, RCT, A/B test) |
| quasi_experiment | claims causal identification from observational data via DiD, IV, RDD, synthetic control, natural experiment, exogenous shock, matching aimed at causal effects |
| structural | estimates a structural econometric model (demand system, dynamic discrete choice, BLP) usually with counterfactual simulations |
| archival | analyzes observational/secondary data (firm, market, transaction, filings, panel, scanner data) with regressions or event studies; assign together with quasi_experiment or structural when those apply |
| survey | collects survey/questionnaire data from respondents (including SEM/PLS on survey data and scale development) |
| qualitative | uses interviews, ethnography, case studies, grounded theory, process studies, or other interpretive/qualitative analysis |
| ml_computational | uses machine learning, NLP/text analysis, LLMs, computer vision, or similar computational methods as a substantial tool |
| design_science | designs and evaluates an IT artifact or system (design-science research) |
| methods | proposes a new method, estimator, measure, or methodological procedure as a main contribution |
| descriptive | presents documentation of facts, patterns, or a new measure as the main contribution without a causal claim |
| prescriptive | derives what a decision maker should do (optimal policy, allocation, price, schedule), from a model or from estimates fed into an optimization (decision-support system); includes normative recommendations stated as results |
| new_phenomenon | is organized around a new or emerging practice, role, technology, organizational form or market (what is it, does it matter, when), e.g. a paper defining growth departments and testing their performance effects |
| replication | replicates or reproduces prior findings, or is a many-analysts/reproducibility study |

Output one CSV row per paper: `id,types,primary` where `types` is a
semicolon-separated list of codes (may be empty) and `primary` is the single code
that best describes the paper's main design (or `none`).
