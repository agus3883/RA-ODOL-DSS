# RA-ODOL DSS — CLRR Research Laboratory
Local offline implementation of the JOIV manuscript: **Budget-Constrained Prioritization of Dual-Reference ETLE Overloading Records Using Conflict-Localized Regret Refinement**.
Authors: Agus Sugianto, Yuli Adam Prasetyo, Muharman Lubis (Telkom University).
## Use
After arranging the files in a local DASHBOARD directory and generating the authorized score bundle and validation report as described in the repository README, open index.html in Chrome, select all 30 days or one capture date, choose 5%, 10% or 20%, and choose original or bounded severity. Click Jalankan CLRR. The initial view computes 10% for all days. Compare the 10 computed methods/controls, view daily outcomes, export aggregate CSV, or select a date and export anonymous selected cohort rows. Local indices cannot identify vehicles. Print to PDF is the browser print function.
## Research alignment
- RQ1: JBI disagreement, arithmetic sign changes, and separate absolute-excess overlap diagnostic from the actual cohort.
- RQ2: daily fixed-cardinality optimization, 21-weight initialization, proposed conflict-localized exchange, six ranking comparators and weighted grid, matched full and Pareto exchange.
- RQ3: live regret/pair/step computation and original Python median refinement timing and numerical MILP results. Bounded severity does not have timing/MILP validation.
- Cohort: 85,655 original, 69,419 eligible, 30 days (2026-09-11 to 2026-10-10). No predictive training or external validation.
## Rebuild and verify
From project root:
```powershell
python EXPERIMEN/code/prepare_clrr_dashboard.py
node DASHBOARD/validate_clrr.js
python DASHBOARD/test_dashboard_browser.py
node DASHBOARD/test_dashboard_exports.js
```
Requires the original authorized minimized CSV, manifest, Python logs/results, Python 3.11, numpy, scipy, python-docx, Node.js 24 and installed Chrome. Source hash checked by preparation script. The existing benchmark is reused without tuning; tests do not establish independent generalization or operational/legal accuracy.
## Evidence (14 December 2026)
- 1,620/1,620 objective comparisons, 540/540 candidate pair checks, 270/270 swap checks; maximum fractional regret difference 1.9984014443252818e-15.
- Chrome startup and rendering smoke tests: 3/3 (all days 10%, one day 5%, all days bounded 20%). See browser_smoke_test.json.
- Real Chrome CSV export test: 10 aggregate method rows and 91 anonymous selected rows on 2026-09-11 at 5%. See browser_export_test.json and QA/EXPORT_TEST.
- Original V3 index archived as index_v3_backup.html. Paper and original experimental results unchanged.
## Privacy and limitations
This is an independent research prototype, not an official Hubdat application. No live API connection or ground truth. Do not distribute clrr_local_data.js, validation evidence, row-level exports or other data until data rights are verified. Keep all private files on authorized devices; only explicitly reviewed code may be published. No public deployment was performed.
