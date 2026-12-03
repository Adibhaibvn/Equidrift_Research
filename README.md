# EquiDrift

EquiDrift is a Python research implementation for monitoring changes in loan-offer acceptance across loan-purpose groups. It uses the BPI Challenge 2017 lending event log to study how changes in applicant mix and within-group acceptance rates affect the aggregate rate. It then tests when a monitoring signal should trigger an investigation and what evidence a challenger model needs before an update can be approved.

The primary endpoint is an `O_Accepted` event within 60 days of the application's first event. Both positive and negative labels become available only after the full horizon has elapsed. Analyses also examine 45- and 75-day acceptance and a secondary rework endpoint based on `A_Incomplete`. The seven operational groups are Car, HomeImprove, Unspecified, LoanTakeover, DebtRelated, Leisure, and OtherRare.

## Current manuscript and code citation

The current JTAER review manuscript has original architecture and decision diagrams, detailed historical and controlled results, and a mathematical specification of the replay clock, hypothesis tests, validation gates, probability scores and power approximation. The editable LaTeX project is distributed in the review package. This repository contains the analysis implementation and versioned study documentation.

The manuscript cites the [pinned implementation revision](https://github.com/Adibhaibvn/Equidrift_Research/tree/b70696a57bbf4707ddce99d776f07767457888c1). The [latest GitHub checkout](https://github.com/Adibhaibvn/Equidrift_Research) can include documentation updates made after that snapshot.

## Architecture

```mermaid
flowchart TD
    XES["BPI Challenge 2017 compressed XES"] --> ING["Verify checksums and stream event ingestion"]
    ING --> DATA["Parquet event, case and fixed-horizon label tables"]
    DATA --> AUDIT["Cohort and numerical audit"]
    DATA --> CLOCK["Weekly as-of replay"]
    SIM["Seeded synthetic streams"] --> CLOCK
    CLOCK --> WINDOW["Mature reference and current windows"]
    CLOCK --> FIT["Earlier training and later mature validation"]
    WINDOW --> SIGNAL["Signed rate decomposition and aggregate/group tests"]
    FIT --> VALID["Incumbent/challenger Brier loss and group guardrails"]
    SIGNAL --> RAT["Ratifier and baseline controllers"]
    VALID --> RAT
    RAT --> LOG["Decisions, episodes and hash-linked evidence"]
    RAT --> PRED["Incumbent probabilities for future arrivals"]
    PRED --> SCORE["Score saved predictions after outcomes mature"]
    LOG --> REPORT["Detection, workload and predictive evaluation reports"]
    SCORE --> REPORT
```

The replay uses a weekly clock and 45-day comparison windows in the primary configuration. At decision time, the windows end far enough in the past for the 60-day labels to mature. Candidate training and validation cohorts are chronologically ordered and disjoint. The evaluator saves probabilities for later arrivals before attaching outcomes for scoring.

## Drift and update workflow

```mermaid
flowchart TD
    A["Compare mature cohorts"] --> B["Estimate mix, within-group and interaction terms"]
    A --> C["Check sample support, adjusted significance and effect size"]
    B --> D["Combine decomposition and test evidence"]
    C --> D
    D -->|"Supported subgroup or other qualifying change"| E["Open or revisit an investigation"]
    D -->|"Qualifying aggregate composition change"| F["Log composition evidence"]
    D -->|"Weak signal or sparse evidence"| G["Continue monitoring"]
    E --> H["Check cooldown, candidate timing and paired validation"]
    H -->|"Candidate clears guardrails"| I["Queue for human review by default"]
    H -->|"Evidence missing or insufficient"| J["Keep incumbent and revisit the episode"]
    I -->|"Approved and execution acknowledged"| K["Update incumbent and start cooldown"]
    I -->|"Pending or rejected"| J
```

- The signed decomposition expresses the aggregate rate change as the sum of changes in group shares, changes in within-group rates, and their interaction. The conditional shift ratio (CSR) describes the relative magnitude of the within-group component. Opposing group effects can cancel, so supported material subgroup changes can open an investigation even when CSR is low or undefined.
- Per-decision tests use sample guards, two-proportion or Fisher exact tests, Benjamini–Hochberg adjustment, and an absolute effect-size threshold. Sparse groups stay visible in the evidence.
- The Ratifier maintains investigation episodes and checks the timing and coverage of paired validation evidence. The challenger needs evidence of overall Brier loss improvement and adequate performance in each required group. Approval and execution acknowledgement are recorded separately. [Method specification](equidrift/docs/phase2_method.md)

## Quick start

Run these commands from the root of the checkout. The project uses Python 3.12 and records the research environment in the lock file.

```bash
cd equidrift
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
.venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python -m equidrift.method.demo --config config/method.yaml
```

The constructed demo covers opposing subgroup shifts, pure composition change, sparse groups, and changing group membership. It writes `outputs/phase2/method_examples.csv` plus JSON and JSONL evidence. The test suite runs on fixtures and conditionally checks the real-data cohort when local Parquet files are present.

## Reproduce the real-log analysis

1. From the `equidrift/` directory, download the `BPI_Challenge_2017.xes.gz` input. The configured MD5 and SHA-256 are checked during ingestion. Source attribution and reuse information are recorded alongside the dataset configuration. [Dataset configuration](equidrift/config/data.yaml) · [Data provenance](equidrift/docs/provenance.md) · [4TU dataset record](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b)

   ```bash
   mkdir -p data/raw
   curl -fL 'https://data.4tu.nl/file/34c3f44b-3101-4ea9-8281-e38905c68b8d/f3aec4f7-d52c-4217-82f4-57d719a8298c' \
     -o data/raw/BPI_Challenge_2017.xes.gz
   ```

2. Generate the data tables and numerical audit, then start the real-log replay with three decision dates. Remove `--max-decisions 3` for a full replay.

   ```bash
   export PYTHONPATH=src
   .venv/bin/python -m equidrift.cli prepare --config config/data.yaml
   .venv/bin/python -m equidrift.cli audit --config config/data.yaml
   .venv/bin/python scripts/run_phase3.py --max-decisions 3
   ```

   The validated source contains 31,509 applications and 1,202,267 events. Data preparation writes Parquet under `data/processed/`. The audit writes CSV and JSON under `outputs/phase1/`, and replay decisions and predictions are produced under `outputs/phase3/replay/`. [Data dictionary](equidrift/docs/data_dictionary.md) · [Replay specification](equidrift/docs/phase3_replay.md)

## Evaluation and research artifacts

| Stage | What it evaluates | Documentation |
| --- | --- | --- |
| 1. Data and audit | Provenance, fixed-horizon labels, cohort counts, and checks of earlier numerical claims | [Phase 1 report](equidrift/docs/phase1_summary.md) |
| 2. Method | Decomposition, subgroup signal retention, sparse evidence, and the Ratifier lifecycle | [Phase 2 report](equidrift/docs/phase2_summary.md) |
| 3. Historical replay | Weekly label-mature decisions and out-of-time probability scoring across nine controllers | [Phase 3 report](equidrift/docs/phase3_summary.md) |
| 4. Controlled benchmark | Development tuning followed by held-out null and drift streams. Measures stream false alarms, affected-group recall, detection delay, and review workload | [Protocol](equidrift/docs/phase4_protocol.md) · [Results](equidrift/docs/phase4_summary.md) |
| 5. Sensitivity and power | Horizon, feature, grouping and model comparisons, plus simulation and bootstrap analyses | [Protocol](equidrift/docs/phase5_protocol.md) · [Results](equidrift/docs/phase5_summary.md) |
| 6. Reporting | Manuscript, supplement, claim-to-evidence mapping and figure assembly | [Manuscript](equidrift/manuscript/manuscript.md) · [Supplement](equidrift/manuscript/supplement.md) |

The benchmark compares EquiDrift with frozen prediction, scheduled refits, aggregate and subgroup rules, cooldown, fixed-weight standardization, a documented G1 approximation, and residual CUSUM. The phase drivers in `equidrift/scripts/` also build reports and verify archived artifact hashes. Those verification steps expect the corresponding historical outputs and input snapshots. A fresh checkout can run the tests, demo, data preparation, and replay commands above directly. The full benchmark produces gigabytes of local output.

### What the experiments found

- EquiDrift raised an alarm in 14.25% of 400 held-out stationary streams, above the 5% target. The experiment measured stream-level false alarms separately from the multiple-testing adjustment at each decision. [Benchmark results](equidrift/docs/phase4_summary.md)
- In the combined-change simulation, affected-group recall was 0.16 for EquiDrift and 0.05 for the G1 approximation. In the rare-group scenario, EquiDrift's recall was 0.01. [Manuscript results](equidrift/manuscript/manuscript.md#61-held-out-null-behaviour-and-subgroup-retention)
- The exploratory historical 60-day acceptance contrast was +0.80 percentage points (95% Newcombe interval −0.37 to +1.97). The separate purpose-effects scheduled-refit model reduced Brier loss by 0.00074 versus scheduled pooled logistic regression on the same 15,322 future cases. [Results](equidrift/docs/phase5_summary.md)
- The primary historical replay had one unresolved Ratifier episode and zero executed EquiDrift updates. The recorded real-log changes are descriptive associations. The log has no policy-version ground truth, protected demographic labels, or repayment outcomes, and the availability of static trace features at arrival is an explicit replay assumption. [Replay results](equidrift/docs/phase3_summary.md) · [Manuscript](equidrift/manuscript/manuscript.md)

## Repository layout

| Path | Purpose |
| --- | --- |
| [`equidrift/src/equidrift/`](equidrift/src/equidrift/) | Ingestion, cohort construction, audits, monitoring, replay, models, baselines, simulation, evaluation, and reporting |
| [`equidrift/config/`](equidrift/config/) | Dataset definitions, monitoring thresholds, replay windows, benchmark seeds, and sensitivity settings |
| [`equidrift/scripts/`](equidrift/scripts/) | Experiment drivers, verification, and report generation |
| [`equidrift/tests/`](equidrift/tests/) | Tests for ingestion, maturity, decomposition, decision state, temporal integrity, and evaluation |
| [`equidrift/docs/`](equidrift/docs/) | Study protocols, data dictionary, results summaries, and freeze manifests |
| [`equidrift/manuscript/`](equidrift/manuscript/) | Editable research text, bibliography, evidence mapping, and figures |

The research audit and example modules contain the supported entry points for arithmetic checks and cancellation examples. Git ignores the local environment, raw and processed data, experiment outputs, and review packages. The event log and code have separate provenance and permissions. This repository specifies no code license. [Data provenance](equidrift/docs/provenance.md)
