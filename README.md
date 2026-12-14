# RA-ODOL DSS — Conflict-Localized Regret Refinement (CLRR)

Research code accompanying the JOIV manuscript **Budget-Constrained Prioritization of Dual-Reference ETLE Overloading Records Using Conflict-Localized Regret Refinement**.

**Authors:** Agus Sugianto, Yuli Adam Prasetyo, Muharman Lubis — Telkom University, Indonesia.

## Research scope

CLRR is a deterministic robust-selection algorithm for retrospective prioritization of ETLE records with two recorded allowable-weight (JBI) references. It is not a legal violation classifier, independently validated overload detector, or deployed enforcement system. Source: [Hubdat, Ministry of Transportation, Indonesia](https://dashboard.hubdat.kemenhub.go.id/dashboard/beranda). The export covers 11 September–10 October 2026. Of 85,655 source records, 69,419 met the analytical filters. The two references are alternative arithmetic scenarios, not verified legal ground truth. The dataset and individual records are not distributed here.

## Research framework and contributions

- **RQ1 / C1:** quantify reference-induced decision instability (905 reference disagreements; 172 arithmetic status changes).
- **RQ2 / C2:** evaluate normalized worst-scenario regret under matched daily capacities of 5%, 10%, and 20%.
- **RQ3 / C3 (main computational contribution):** retain the best-improvement exchange objective while specializing the search to conflicting and extremal stable boundary records; compare unrestricted exchange, generic Pareto pruning, and scaled MILP.

For each scenario, s(i,j) = max(0, (w(i)-JBI(i,j))/JBI(i,j)); O(j) is the oracle top-K score sum. Let q(i,j)=s(i,j)/O(j). CLRR minimizes max_j [1 - sum_{i in S} q(i,j)] for a fixed cardinality K. A 21-weight grid initializes S. The proposed exchange operator retains conflicting-score records and extremal stable boundary records, chooses the best strictly improving exchange, and stops at no improvement or 20 swaps. Dominance supplies the one-exchange justification; global optimality is not guaranteed.

## Results (retrospective, 30 days × 3 capacities)

Mean worst-scenario normalized regret (%):

| Method | 5% | 10% | 20% |
|---|---:|---:|---:|
| JBI1 | 7.1773 | 6.6906 | 5.9941 |
| JBI2 | 1.7983 | 1.5195 | 1.1914 |
| Midpoint | 0.5634 | 0.3428 | 0.1988 |
| Lower | 7.1895 | 6.8248 | 6.2227 |
| Upper | 0.7274 | 0.4561 | 0.2587 |
| Conflict-first | 81.3745 | 78.1516 | 69.6853 |
| Weighted Grid | 0.5200 | 0.3088 | 0.1708 |
| **CLRR** | **0.5114** | **0.2977** | **0.1682** |

Matched exchange controls: equal final objective on all 90 cases. Pair counts: unrestricted 64,523,745; CLRR 15,468 (99.976% reduction vs unrestricted); Pareto 1,325. Mean of three-run median refinement times (ms):

| Method | 5% | 10% | 20% |
|---|---:|---:|---:|
| Unrestricted | 3.512 | 7.883 | 11.947 |
| Pareto | 0.535 | 0.657 | 0.599 |
| CLRR | 0.223 | 0.267 | 0.265 |
| Shared grid initialization | 3.941 | 3.773 | 3.645 |

CLRR matches 86/90 numerically validated MILP optima (tolerance 1e-7; 1.5 s solver time limit). Under bounded-severity sensitivity s/(1+s), CLRR retains equal final objectives to both exchange controls in 90/90 cases. Pareto examines fewer pairs; CLRR refinement is faster on the tested implementation. Including common initialization reduces the estimated stage-mean advantage over Pareto to about 1.07–1.10x. Timing is machine-dependent. The data were previously audited; this is not independent external validation. These are descriptive outcomes, not proof of unprecedented novelty or operational enforcement accuracy.

## Reproduce with authorized data

Python 3.11; NumPy 1.26.4; SciPy 1.11.1. No GPU or fitting is needed for CLRR.

Place the code files in a local project under EXPERIMEN/code/ (scripts resolve the project root two levels above their location). Provide the authorized minimized ETLE CSV and the local EXPERIMEN/logs/hubdat_axle_categorical_v3_manifest.json containing output, sha256, source_url and rows. The scripts verify source hash and eligibility counts. Create EXPERIMEN/results and EXPERIMEN/logs before running. Do not substitute fabricated records or upload raw exports.

Run:
```bash
python -m pip install numpy==1.26.4 scipy==1.11.1
python EXPERIMEN/code/jbi_conflict_regret_pilot.py
python EXPERIMEN/code/clrr_final_benchmark.py
```

The pilot writes the initial daily and summary results; the final benchmark writes search, sensitivity, MILP CSVs and a JSON summary. Runtime results vary across systems. The local code/protocol and aggregate results are provided to support inspection; underlying data access and reuse must be authorized separately.


## CLRR Research Laboratory ? offline application

The browser-based research prototype reproduces the paper's deterministic optimization using authorized local data. It supports RQ1 reference-conflict diagnostics, date and daily capacity selection (5%, 10%, 20%), original/bounded severity, live CLRR and comparison methods, aggregate CSV export and anonymous selected-cohort export. It displays the saved Python timing and MILP benchmarks separately from live browser computation.

Verified locally on the same 69,419 eligible records: 1,620/1,620 objective comparisons, 540/540 pair-count checks, 270/270 swap-count checks (maximum absolute regret difference 1.9984e-15); three Chrome startup/render cases and both CSV export buttons passed. These checks establish implementation parity, not independent external validation or legal enforcement accuracy.

### Run locally

The repository contains source code only. The restricted score bundle and private test reports are deliberately excluded. To reproduce on an authorized machine:

1. Arrange the Python research scripts in EXPERIMEN/code/ and the authorized dataset, manifest, Python results and logs in the original project layout described above. Include the local JBI reference-sensitivity diagnostic JSON (EXPERIMEN/logs/etle_jbi_reference_sensitivity_v3.json) and the current manuscript used for the title (MANUSCRIPT/RA_ODOL_DSS_CLRR_JOIV_2025_Author_Figures.docx).
2. Copy index.html, clrr_engine.js, clrr_ui.js, validate_clrr.js, test_dashboard_browser.py and test_dashboard_exports.js into a local DASHBOARD/ directory. Copy prepare_clrr_dashboard.py into EXPERIMEN/code/. See DASHBOARD_GUIDE.md for the workflow.
3. Run python EXPERIMEN/code/prepare_clrr_dashboard.py and node DASHBOARD/validate_clrr.js, then open DASHBOARD/index.html in Chrome. Python 3.11, numpy, scipy, python-docx and Node.js 24 are required for preparation/testing.
4. Optional: run python DASHBOARD/test_dashboard_browser.py and node DASHBOARD/test_dashboard_exports.js on Windows with Chrome installed.

No public data service, GitHub Pages deployment, live Hubdat API, or authorized operational enforcement system is claimed. Do not publish generated clrr_local_data.js, private validation reports, exports or vehicle-level data.

## Repository layout

- jbi_conflict_regret_pilot.py — CLRR and heuristic comparisons.
- clrr_final_benchmark.py — matched exchange, Pareto, MILP and bounded-score sensitivity.
- JBI_CONFLICT_PILOT_PROTOCOL.md — pre-pilot exploratory protocol.
- Historical V3/V4/V5 forecasting scripts and notes — retained for provenance only. Forecasting superiority was not supported; these are not the current proposed method.
- .gitignore — excludes local datasets, experimental records and private artifacts.

## Related research

Kasperski et al., selecting items under regret, DOI: [10.1016/j.ipl.2012.10.001](https://doi.org/10.1016/j.ipl.2012.10.001); Kasperski and Zielinski, midpoint approximation, DOI: [10.1016/j.ipl.2005.11.001](https://doi.org/10.1016/j.ipl.2005.11.001); de Coning et al., intelligent weigh-in-motion, DOI: [10.18489/sacj.v35i1.961](https://doi.org/10.18489/sacj.v35i1.961). CLRR uses comparable adapted controls; generic local search and dominance pruning are not claimed as new inventions.

Manuscript status: prepared for JOIV, not published or accepted. Data rights, legal interpretation, external validation and novelty screening remain limitations. No dataset redistribution or license to third-party data is implied.
