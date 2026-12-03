# My Professional Profile

> The agent reads this file on every run to search for and evaluate internships.
> Treat every fact below as the closed set of truth. Never invent skills, tools, employers, metrics or experience that are not listed here.

## Target Field & Roles
- Target area: Data Science / Machine Learning / Data Engineering, with a preference for finance and quantitative environments. Any role centred on working with data is acceptable, not only finance.
- Priority 1 (best fit):
  - Quantitative Developer / Quant Modelling Intern (implementation- and modelling-heavy)
  - Data Science Intern, Machine Learning Engineer Intern
  - Risk Modelling / Model Validation Intern (banks, fintech, asset managers)
- Priority 2 (good fit):
  - Data Engineer Intern, Data Analyst Intern with real coding (Python/SQL), AI/LLM Automation Intern, Analytics Engineer Intern
- Priority 3 (acceptable as a first experience):
  - Reporting/BI/automation roles (Power BI, Google Apps Script, etc.) if they involve data work and some programming
- Not interested: pure accounting, controlling, AML/KYC/compliance, sales, marketing, HR, or any role with no data or programming component.

## Current Status & Experience
- Education: 3rd-year Computational Engineering (Inżynieria Obliczeniowa) student at AGH University of Science and Technology, Kraków. Bachelor's expected March 2028, GPA 4.4/5.0.
- Relevant coursework: Linear Algebra, Calculus I & II, Differential Equations, Algorithms & Data Structures I & II, Numerical Methods, Statistical Data Analysis, Databases, Object-Oriented Programming, Parallel Programming, Data Visualization.
- Full coursework (maybe needed for CV tailoring in some cases, "relevant coursework" section is always more important): Physics I, Fundamentals of Computer Science, Algebra, Mathematical Analysis I, Fundamentals of programming, Computer Architectures, Algorithms and Data Sctructures I, Physics II, Operation System, Object-Oriented Programming, Mathemacital Analysis II, Fundamentals Of Databases, Differential equations and variantional calculus, Software design, Computer networks and systems administation, Algorithms and Data Structures II, Modern Materials, Numerical Methods, Programming of functional applications, Modern technologies, Mathematical modeling in science and technology, Statistycal Data Analysis, Computanional Geometry, Parallel and distributed procesing, Optimazation, Disrete modeling, Data vizualization
- Work experience: Independent Quantitative Researcher, Probabilistic Modelling (self-employed, remote, Sep 2024 – present). Independent research identifying systematic mispricings by estimating true outcome probabilities with my own framework, probability theory and statistical analysis. Realized 20% yield on PLN 500k+ turnover over 2+ years.
- Courses: Machine Learning Specialization (Stanford, Coursera), Introduction to Data Science with Python (University of Michigan), Financial Engineering and Risk Management (Columbia), Advanced SQL Bootcamp (Udemy).
- No formal internship or employment yet. I am looking for my first one.

## Projects

### AI-powered job search & CV tailoring framework
- **Tech stack:** Python 3.11, Google Gemini API (`google-genai` SDK), Pydantic v2 (Structured Outputs / JSON Schema validation), `python-jobspy`, pandas, Regex, CSV (`utf-8-sig`), JSON, REST APIs (`requests`, Discord Webhooks), LaTeX (`pdflatex` / TeX Live), Git, GitHub Actions (CI/CD, CRON, `workflow_dispatch`, GitOps), Linux/Bash, `python-dotenv`.
- **Architecture & multi-step AI pipeline:** Modular 7-module Python system automating end-to-end internship discovery, evaluation, persistence, alerting, and on-demand CV generation.
  1. *Query Planning:* Reads a Markdown candidate profile (`profile.md`) as a closed source of truth and uses a Gemini LLM planner with Pydantic-enforced structured outputs (`SearchPlan`) to generate targeted job-board queries across role families and locations.
  2. *Multi-board Data Collection:* Scrapes fresh listings and full job descriptions from LinkedIn, Indeed, and Google Jobs via `python-jobspy` and `pandas`, normalizing records into typed `RawOffer` dataclasses with per-query exception isolation and configurable throttling (`5s` delay) to mitigate HTTP 429 rate limits.
  3. *Deduplication & Entity Resolution:* Implements two-stage deduplication (in-memory across queries + cross-run against both `offers.csv` and `rejected.csv` negative cache) using URL matching and regex-based `(title, company)` normalization that strips punctuation and 14 legal/country suffixes (`Sp. z o.o.`, `S.A.`, `Inc`, `Ltd`, `LLC`, `GmbH`, `Poland`, etc.). Combined with batched LLM evaluation (5 offers/request) and prompt description truncation (3,500 chars for scoring while preserving full descriptions in `descriptions.json`), this cut token usage by ~70%.
  4. *Structured LLM Evaluation & Model Tiering:* Evaluates unseen offers in date-aware batches against the candidate profile, returning validated Pydantic objects (`OfferEvaluation` with bounded 1–5 fit score, `is_internship` classification, work-mode extraction, and reasoning). Uses multi-model routing (fast model for planning/batch scoring, stronger model for LaTeX generation).
  5. *On-demand LaTeX CV Tailoring & Automated PDF Compilation:* Accepts either a persisted `offer_id` (joining `offers.csv` metadata with full job descriptions in `descriptions.json`) or a standalone `custom_description`. Uses strict closed-world anti-hallucination prompts to adapt a single-page LaTeX template (`cv.tex`) for ATS alignment while preserving macros/layout, returning both LaTeX source and a bulleted `changes_summary`. Compiles output in an isolated `tempfile.TemporaryDirectory` via two-pass `pdflatex` (`subprocess.run` with timeout and log-tail diagnostics).
  6. *REST API Alerting & Cloud CI/CD (GitOps):* Delivers score-color-coded Discord embed batches (rate-limited, fault-tolerant) to one webhook channel and sends compiled CV PDFs (`multipart/form-data` binary attachments with sanitized filenames) plus change summaries to a second channel. Runs serverless on GitHub Actions (`ubuntu-latest`): a scheduled CRON workflow (4x/week) with `concurrency` locking and automated bot commits back to Git for state persistence, plus a manual `workflow_dispatch` workflow that provisions headless TeX Live (`pdflatex`) to compile and deliver tailored CVs on demand.

### Project: Probabilistic Tennis Fair-Value Pricing Engine (`tennis-fair-pricer`)

#### 1. Executive Summary
End-to-end probabilistic fair-value pricing engine for discrete match statistics (**Aces** and **Double Faults**) in **ATP Tour** and **WTA Tour** Best-of-3 (BO3) tennis matches.

Rather than producing point estimates, the engine models a **single coherent joint discrete probability distribution** per match. From that joint distribution, it derives fair (no-vig) decimal odds, main half-lines, alternative line ladders, and optional simulated bookmaker margins (`0–10%`) across four correlated markets simultaneously:
- **Player A** (main half-line + alternative line ladder),
- **Player B** (main half-line + alternative line ladder),
- **Match Total** (`A + B`, preserving positive cross-player correlation induced by shared match length),
- **Head-to-Head / Handicap / Most** (`A - B`: 3-way, Draw-No-Bet, and half-line handicaps).

Supports two operating modes:
1. **Pure-Stats (Autonomous):** 100% driven by historical match data (rate ML models + BO3 stochastic simulator).
2. **Market-Informed (Optional Calibration):** ingests pre-match Moneyline odds, removes bookmaker overround (devigging), and calibrates serve-win probabilities so simulated match win probability matches market-implied win probability.

**Project Scale:** 39 Python modules (~8,600 LOC in `src-layout`), 75,421 historical ATP & WTA matches (2013–2026), 205 engineered feature columns, 12 CLI commands, 5 REST API endpoints, interactive dashboard, and 46 automated `pytest` tests.

---

#### 2. Technology Stack
- **Language & Packaging:** Python 3.11+, `pyproject.toml` (PEP 621, `setuptools`, `src-layout`), `PyYAML`, `joblib` (model & live-state artifact serialization).
- **Data Engineering & Analytical Storage:** `pandas`, `pyarrow` (**Apache Parquet** columnar storage), **DuckDB** (embedded OLAP SQL engine querying Parquet directly via `read_parquet` views), `openpyxl`.
- **Machine Learning, Statistics & Simulation:** `LightGBM`, `scikit-learn` (`Ridge`, `Pipeline`, `StandardScaler`, `SimpleImputer`), `NumPy` (vectorized Monte Carlo simulation), `SciPy` (`scipy.optimize.brentq`, `minimize_scalar`, `scipy.special.gammaln/betaln`, `scipy.stats.kstest/norm/binom`).
- **Serving, CLI & Visualization:** `FastAPI`, `Uvicorn`, `Pydantic v2` (API schemas & strict config validation), `Typer` (CLI), `Streamlit`, `Plotly` (interactive PMF, reliability curve, and PIT plots).
- **Testing & Code Quality:** `pytest`, `pytest-cov`, `httpx` (FastAPI `TestClient` integration testing), `ruff` (linting & formatting).
- **Not Yet Implemented (Planned in Phase 8 — Do NOT claim as completed):** Docker, `docker-compose`, GitHub Actions CI.

---

#### 3. Architecture & Technical Deep Dive

##### A. Data Ingestion, Cleaning & Analytical Storage (`data/ingest.py`, `clean.py`, `store.py`, `sql/analytics_views.sql`)
- Unified heterogeneous raw ATP & WTA match CSVs (2013–2026) and optional historical Moneyline odds into a standardized Silver schema (`matches_silver.parquet`: 75,421 matches × 76 columns, ~4.5 MB).
- Enforced strict domain and chronology rules:
  - Sorted strictly by `(tourney_date, tourney_id, round_order, match_num)`.
  - Dropped walkovers (`W/O`) completely.
  - Retained Grand Slam Best-of-5 (BO5) matches and retirements (`RET`) with valid service points (`svpt`) for historical Elo/rate updates (`use_for_rate_history = True`), while excluding them from BO3 length calibration and BO3 evaluation (`use_for_bo3_eval = False`).
- Built a lightweight DuckDB analytical database (`tennis.duckdb`, ~274 KB) with 4 zero-copy SQL views (`v_matches_silver`, `v_bo3_eval_matches`, `v_yearly_completeness`, `v_surface_stats_summary`) backed directly by `read_parquet(...)` for fast SQL EDA and data-completeness auditing.

##### B. Leak-Free Temporal Feature Engineering (`features/elo.py`, `rates.py`, `court_speed.py`, `pipeline.py`, `live.py`)
- **Strict Anti-Leakage Design:** all rolling states update strictly *after* feature extraction for each match, including round-to-round progression within the same tournament.
- **Target Symmetrization:** raw `winner`/`loser` columns are deterministically mapped into neutral `Player A` / `Player B` slots so column position leaks zero outcome signal.
- **Engineered Feature Families (205 columns in `features_match.parquet`; >100 directional server-returner features):**
  - **Elo Ratings:** overall Elo, surface-specific Elo, blended Elo differentials, and Elo-implied win probabilities.
  - **Multi-Horizon EWMA + Empirical Bayes Shrinkage:** exponentially weighted serve and return rates across 3 calendar half-lives (`short = 28d`, `med = 180d`, `long = 540d`), a fixed-count rolling window (`last 8 matches`, immune to calendar gaps), short-vs-long momentum features, and Empirical Bayes shrinkage toward tour/surface priors to handle cold-start players.
  - **Server × Returner Matchup Interactions:** explicit multiplicative and log-odds interaction features capturing server strength vs. returner profile (ace-conceding/catching tendencies and 2nd-serve pressure).
  - **Out-of-Time Court/Tournament Speed Index (CSI):** historical tournament ace/df/hold speed with annual exponential decay (`0.65`) plus leak-free in-tournament speed from earlier rounds of the current edition.
  - **Physical & Fatigue Context:** player height, age, handedness (`is_lefty`, `same_hand`), `log(rank)`, days since last match, matches played in last 14 days, service points played in last 7 days, indoor/outdoor indicator.
- **Real-Time Inference State (`LiveFeatureContext`):** serialized (`joblib`) snapshot of all player and tournament states enabling sub-second feature vector generation for upcoming matchups in CLI, API, and UI.

##### C. Structural Probabilistic Engine & Mathematical Modeling (`models/rate_models.py`, `simulator.py`, `calibration.py`, `structural.py`)
- **Physical Decomposition:** instead of regressing directly on raw match counts, counts are decomposed into per-serve-point rates and stochastic match exposure:
  1. **Per-Point Rate Models:** **LightGBM** (cross-entropy objective) and **Ridge** (`scikit-learn` pipeline with imputation & scaling) trained on stacked `(server, returner)` observations weighted by service points (`svpt`) to predict `p_spw` (serve point win), `p_ace`, and `p_df`.
  2. **Overdispersed Count Distribution (Beta-Binomial):** models counts conditional on service points via $Y_i \mid N_i \sim \text{Beta-Binomial}(N_i, \kappa \hat{p}_i, \kappa(1 - \hat{p}_i))$, estimating concentration parameter $\kappa$ by **Maximum Likelihood Estimation (MLE)** (`scipy.optimize.minimize_scalar`) per `(tour, stat)` (e.g., $\kappa \approx 108$ ATP aces, $138$ WTA aces, $361$ ATP DF, $289$ WTA DF) to capture match-to-match variance and heavy tails.
- **Exact Analytical Markov Chains (Dynamic Programming):** exact closed-form/DP win probabilities for standard deuce/advantage games (`prob_hold_game`), 7-point tiebreaks (`prob_tiebreak`), sets (`prob_win_set`), and BO3 matches (`prob_win_bo3`).
- **Match-Day Form Shock (`spw_day_std`):** calibrated match-level serve-form volatility (ATP `~0.043`, WTA `~0.049`) incorporated into simulation and integrated via 9-point Gaussian quantile quadrature in analytical Markov functions.
- **Vectorized NumPy Monte Carlo BO3 Simulator:** simulates **10,000 independent BO3 match paths** using exact discrete single-game outcome CDFs (`_game_outcome_cdf`), outputting joint service-point exposure `(svpt_a, svpt_b)`, win indicator, set count, and total games.
- **Optional Moneyline Calibration:** devigs two-way market odds (proportional or power method via `scipy.optimize.brentq`), then solves for a symmetric serve-probability shift $\delta$ via Brent's root-finding (`brentq`) so analytical BO3 win probability matches the devigged market probability.
- **Variance Reduction (Rao-Blackwellization):** marginal player PMFs are computed via **Rao-Blackwellized Beta-Binomial** averaging over the empirical `svpt` distribution with an `@lru_cache` precomputed $\log\binom{n}{k}$ table; correlated `Match Total` and `Handicap` distributions are sampled jointly over paired `(svpt_a, svpt_b)` paths.

##### D. Walk-Forward Backtesting, Proper Scoring Rules & Benchmarking (`evaluation/metrics.py`, `backtest.py`, `benchmark.py`)
- **Temporal Evaluation Protocol:**
  - `2013–2014`: feature & Elo warmup only,
  - `2015–2024`: expanding walk-forward training/validation,
  - `2025–2026`: **frozen out-of-sample holdout** (`9,370` BO3 matches: `4,343` ATP + `5,027` WTA), untouched during tuning.
- **4-Model Comparison:** `HistoricalPoissonBaseline` (surface-mean `svpt` × player rate + independent Poisson), `DirectLightGBMBaseline` (direct count prediction with MLE Negative Binomial), `StructuralRidge`, and `StructuralLightGBM`.
- **Probabilistic Metrics:** Discrete NLL, Discrete CRPS, MAE, Half-Line Binary Log-Loss, Brier Score, Ladder Brier Score (main ±1 lines), 10-bin Expected Calibration Error (ECE), Czado-Gneiting-Held Randomized PIT + Kolmogorov-Smirnov test vs. $U(0, 1)$, and Reliability Curves.
- **External Benchmark Module (`benchmark_compare`):** generic CSV comparison interface evaluating model fair probabilities and main lines against external reference quotes using probability MAE/RMSE/bias, binary KL divergence, and main-line MAE.

##### E. Fair-Value Pricing, REST API, CLI & Interactive Dashboard (`pricing/`, `api/`, `ui/`, `cli.py`)
- **Pricing Engine:** computes median-closest main half-lines, ±3 alternative line ladders, quantile intervals (`q05/q10/q90/q95`), coherent H2H (3-way, DNB, handicaps), and proportional/power margin application & devigging.
- **FastAPI REST Service:** 5 Pydantic v2-validated endpoints (`/health`, `/players`, `/tournaments`, `/price`, `/backtest/summary`) with a lazy-loading `_ServiceContainer` enabling clean dependency injection in tests.
- **Streamlit + Plotly Dashboard:** interactive matchup pricer (PMF bar charts, 0–10% margin slider, Pure-Stats vs. Market-Informed toggle, full line ladders) + backtest diagnostics tab (model comparison tables, reliability curves, PIT histograms).
- **Typer CLI:** 12 end-to-end commands (`ingest`, `eda`, `build-features`, `check-simulator`, `backtest`, `build-live-context`, `price`, `benchmark-compare`, `serve-api`, `serve-ui`, `show-config`, `version`).

##### F. Software Engineering & Automated Testing (`tests/`, `config.py`, `pyproject.toml`)
- **46 automated `pytest` tests** across 7 test suites:
  - `test_anti_leakage.py`: strict **future-masking invariance** (mutating matches after timestamp $T$ alters zero bits of features $\le T$), same-tournament round isolation, symmetrization balance, and rolling-window behavior.
  - `test_simulator.py`: Monte Carlo convergence to exact Markov probabilities, symmetry, speed benchmarks, Brent calibration root precision, and Beta-Binomial MLE parameter recovery.
  - `test_pricing.py`: probability axioms, ladder monotonicity, margin/devig roundtrip invariance, H2H coherence, and JSON serialization.
  - `test_api.py`: FastAPI endpoint integration tests (`TestClient`), 404/422 validation checks, and Plotly figure-builder tests.
  - `test_data_clean.py`, `test_config.py`, `test_models_and_backtest.py`: ETL/Parquet/DuckDB roundtrips, strict Pydantic YAML config validation, and end-to-end model persistence.
- Clean decoupled modular design (core pricing/modeling isolated from API and UI), centralized Pydantic-validated YAML config (`configs/default.yaml`), `ruff` linting.

---

#### 4. Verified Quantitative Results (Frozen 2025–2026 Holdout, 9,370 BO3 Matches)
`StructuralLightGBM` vs. `HistoricalPoissonBaseline`:
- **Aces — Discrete NLL (lower is better):**
  - ATP Player: `2.856` → `2.497` (**-12.55%**)
  - ATP Match Total: `3.549` → `3.015` (**-15.05%**)
  - WTA Player: `2.196` → `1.972` (**-10.21%**)
  - WTA Match Total: `2.779` → `2.490` (**-10.38%**)
- **Aces — Discrete CRPS:** **11.0%–15.6% reduction** across all ATP/WTA player & match-total scopes.
- **Double Faults:** **3.7%–5.7% lower NLL** and **3.7%–8.2% lower CRPS**.
- **Calibration (ECE across all 8 holdout slices):** reduced from **2.5%–6.3%** (Poisson) to **0.47%–1.60%** (`ECE < 1.6%` everywhere).
- **Advantage over `DirectLightGBMBaseline` (NegBin):** matches or improves NLL/CRPS while guaranteeing exact cross-market coherence (`Player A`, `Player B`, `Total`, `Handicap`) and supporting market-implied Moneyline calibration.

---

#### 5. Tailoring Angles by Target Role (Guidance for CV-Tailoring Bot)
- **Data Science / Applied ML Roles:** emphasize LightGBM, temporal feature engineering (surface Elo, multi-horizon EWMA + Empirical Bayes shrinkage, server×returner interactions), frozen 2025–2026 holdout validation (~9.4k matches), Proper Scoring Rules (10–15% lower NLL on aces, 11–16% lower CRPS, ECE < 1.6%), and automated anti-leakage tests.
- **Quant / Probabilistic Modeling / Pricing / Risk Roles:** emphasize structural physical decomposition, analytical Markov chains (DP), vectorized 10k-path NumPy Monte Carlo simulation, Beta-Binomial overdispersion (MLE), Rao-Blackwellized PMFs, power devigging, Brent root-finding (`brentq`) calibration, and coherent correlated joint distributions.
- **ML Engineering / Backend / Python Roles:** emphasize end-to-end modular `src-layout` architecture (~8.6k LOC), FastAPI + Pydantic v2 REST service with dependency injection, Typer CLI (12 commands), Streamlit/Plotly UI, `joblib` artifact serialization, and 46 automated `pytest` tests + `ruff`.
- **Data Engineering / Analytics Roles:** emphasize ingesting/normalizing 75k+ heterogeneous match CSVs into columnar **Apache Parquet** (Silver + 205-column feature tables), zero-copy **DuckDB** SQL analytical views (`read_parquet`), strict chronological ordering, edge-case filtering (`W/O`, `RET`, `BO5`), and formal future-masking leakage tests.

## Skills & Technologies
- Programming: Python, SQL, C/C++, Java, Git
- Data & ML: pandas, NumPy, scikit-learn, XGBoost, LightGBM, Matplotlib, Pydantic, Monte Carlo simulation, probabilistic modelling, model calibration (NLL, ECE)
- Databases & data: PostgreSQL, SQLite, DuckDB, Parquet
- Tools: Linux/Bash, Docker, FastAPI, Streamlit, GitHub Actions, Jupyter, Excel, LaTeX
- AI tooling: Gemini API, Claude Code, regular use of LLM tools for development and automation
- Math: probability, statistics, linear algebra, numerical methods
- Languages: Polish (native), English (C1, ACERT certificate), Spanish (A2/B1)

## Location & Work Mode
- Location: Kraków only, or remote within Poland (a few office days are fine).
- On-site outside Kraków is acceptable only for a summer-break internship (July–September).
- Work mode: hybrid or on-site in Kraków, or remote in Poland.
- Availability: immediately. 30 h/week during the academic year, full-time possible in summer.

## Preferences & Dealbreakers
- Must-haves:
  - A real data/programming component (Python, SQL, ML, statistics, data pipelines or modelling), data science field
  - Internship, suitable for a student with no commercial experience
- Nice to have: finance, banking, fintech or quantitative environment; AI/LLM work; flexible hours around university.
- Avoid:
  - Unpaid internships
  - Senior or mid roles requiring multiple years of experience
  - Fixed full-time hours in a non-Kraków office outside the summer
  - Roles with no data or programming work

## Rules for the agent
- Score offers by fit with the priority tiers above, then by location and work-mode fit.
- When tailoring a CV, only reorder, emphasise and re-word facts from this file. Never add skills, tools, numbers or experience that are not listed here.
- Describe the independent research honestly as probabilistic modelling of outcome mispricings; do not relabel it as employment or as trading on regulated financial instruments. REMEMBER - it was NOT a commercial experience, but I was indeed making money off of it.