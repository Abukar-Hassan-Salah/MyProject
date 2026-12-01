# GOALTRACK ML: FONT-FIXED EDITION

**Fix:** This release uses explicit Arial/Tahoma/Verdana text fonts rather than a system UI font fallback that can become a symbols font on misconfigured Windows browsers. It also uses numeric navigation labels and an independent font-check screen.

## Windows Quick Start
1. Extract the ZIP archive into a new folder.
2. Open `GoalTrack_ML_Font_Fixed` and double-click `run_windows.bat`.
3. The browser opens to **http://127.0.0.1:8011/**. (Uses port 8011 to avoid an older app still running at 8000.)
4. If you still see icons instead of letters, visit **http://127.0.0.1:8011/static/font_check.html**. Try another browser and restore browser fonts.

Please use the corrected URL **8011** instead of the old app at **8000**. No participant data are included in the ZIP.

---

# GoalTrack ML — Chapter 3 Research Testing Interface

**Study:** Predicting Goal Achievement Consistency from Productivity Habits among Adults Using Machine Learning in Mogadishu, Somalia.

A **local browser-based proof of concept** translating the proposed quantitative prospective research methodology into a data-collection and model-comparison workflow. It is **not a validated questionnaire**, ethics-approved research deployment, clinical assessment, or live internet-hosted service.

## Open on Windows

1. Install Python 3.10 or newer (tick **Add Python to PATH** during installation).
2. Unzip the project. Double-click **`run_windows.bat`**. The first launch installs the needed Python packages, requiring internet access.
3. In the browser open **http://127.0.0.1:8011** if it does not open automatically.
4. Stop the server by closing its command window or pressing **Ctrl+C** in that window.

Manual alternative (Windows PowerShell, in the project folder):

```powershell
py -m pip install -r requirements.txt
py launch.py
```

Mac/Linux: `bash run_mac_linux.sh` and visit `http://127.0.0.1:8011`.

**No internet connection is required after dependencies are installed.** Nothing is sent to an external server; the app binds to your own computer (`127.0.0.1`), not to the public network.

## The six screens

- **Research overview:** study topic, goals, methodology summary, and workflow.
- **Questionnaire:** register a consenting participant (study ID only), their one concrete goal, 14 proposed 1–5 productivity-habit items, and context information.
- **Four-week tracker:** create goal actions before their due dates; record Y/N results only on or after the due date; don't convert missing logs to N.
- **Data and exports:** export local participant-baseline and action-log CSVs; download fictional sample datasets and data dictionary.
- **ML comparison:** choose the local database, two uploaded CSVs, a combined participant CSV, or the synthetic demo; compare four models on a common split.
- **Research protocol:** explains the operational definitions, leakage control, eligibility, and assignment rubric.

## Quick demo (works immediately)

1. Choose **ML comparison**.
2. Keep **Synthetic demonstration (280 fictional adults)** and threshold **80%**.
3. Press **Run comparison of 4 models**.
4. Review cross-validated training scores, independent test scores, confusion matrix, permutation feature importance, and export test predictions.

**IMPORTANT: All demo data and demo metrics are artificially generated. They are software checks, NOT findings about Mogadishu residents.**

## Real data workflow

1. Confirm institutional ethics approval and informed consent materials before actual collection.
2. Collect a baseline questionnaire for every participant; save their generated anonymous study ID.
3. Register a meaningful, concrete goal for each adult. During 28 days, plan actions **strictly before** each due date.
4. Record goal actions as `Y` completed or `N` not completed. Unanswered actions stay `Pending`.
5. After the complete 28-day window, export baseline and tracking files (or use the **Locally collected** model source).
6. Evaluate the models only when a suitable labeled sample is available. This prototype requires at least **40 fully eligible cases and 12 cases per outcome class**, but these are software safeguards, **not a statistically justified sample size**. Plan recruitment based on power/precision and expected attrition.

## Definition of consistency and inclusion

The outcome is **completed eligible goal actions ÷ pre-planned eligible goal actions**. The prototype classifies **high consistency** at a *provisional* ≥80%; 70% and 90% are offered for sensitivity analysis. A four-week participant is eligible if at least 28 days have elapsed, there are at least four pre-planned actions with **at least one in each week**, and every eligible action has been marked Y or N. This is a **strict complete-case policy** for the prototype; a different missingness strategy requires a documented protocol change.

The original Chapter 3 allows discussing 3-out-of-4 weekly logs as an option, but this prototype **intentionally uses the stricter four-week complete record** to prevent ambiguous labels. It may exclude partial cases.

## Expected paired CSV columns

**Questionnaire:** `participant_id`, `enrolled_at`, `age_group`, `occupation`, `goal_domain`, `workload`, `TM1`, `TM2`, `PL1`, `PL2`, `PR1`, `PR2`, `PC1`, `PC2`, `SD1`, `SD2`, `SE1`, `GM1`, `GM2`, `HA1`.

**Tracking:** `participant_id`, `due_date`, `planned_at`, `completed`; optional `action_text`, `note`. Dates: `YYYY-MM-DD`. `planned_at` may be ISO-8601 timestamp. `completed` must be `Y` or `N` for the participant to enter the primary analysis.

**Combined per-participant data:** the same baseline feature columns plus either `consistency_ratio` (between 0–1) or both `planned_actions`, `completed_actions`. The app cannot independently confirm the provenance/timing of an uploaded combined dataset. Only use independently verified data.

Open the `examples` directory for correctly formatted demonstration CSVs.

## How the models are evaluated

- **Predictors:** 14 baseline item responses, 3 background categories, workload. Tracking outcomes are NOT predictors.
- **Outcome:** participant-level high/lower consistency from verified follow-up records.
- **Split:** participant-level 80% training / 20% holdout; stratified where possible.
- **Model tuning:** modest hyperparameter search using stratified training-fold cross-validation, pipeline-fitted imputations, OneHot categorical encoding and numeric scaling (Logistic Regression and SVM).
- **Models:** Logistic Regression, Random Forest, RBF Support Vector Machine, XGBoost.
- **Selection:** highest cross-validated ROC-AUC **on training data only**; test set evaluated once.
- **Reporting:** holdout ROC-AUC with exploratory bootstrap 95% confidence interval, PR-AUC, F1, accuracy, precision, recall, Brier score, confusion matrix, and permutation importance for the training-CV-selected model.

The 0.50 probability decision threshold is fixed as a teaching default; it is not optimized using test labels. Differences in single holdout model scores should be interpreted cautiously, especially with limited data.

## Privacy, consent, and deployment limits

- The app stores its records in the local **`data/research.db`** SQLite file, which is created on first run.
- **No names, phone numbers, or email addresses are requested**. A participant's free-text goal and notes can still reveal sensitive details; avoid recording them.
- **There is no authentication or database encryption.** Use only on a trusted machine for prototype testing; to collect real participants' data, implement institutional security controls, access control, retention/deletion rules, and approved informed-consent/ethics procedures.
- Do not upload to public hosting unchanged; do not report synthetic results as field evidence.
- The model assesses predictive association and **does not show that changing a habit causes improved goal achievement**.
- The optional short-term planning-kit intervention described in Chapter 3 needs a **separate feasibility/effectiveness evaluation**. This prototype supports tracking, not intervention efficacy inference.

## Technical components

`server.py` FastAPI API, `storage.py` SQLite and record rules, `research_core.py` machine learning and outcome measurement, `static/` frontend, `examples/` artificial CSVs, `generate_example_data.py` recreates examples with a fixed seed.

## Assessment rubric mapping

- Problem (10): prospective and measurable goal-consistency gap.
- Research method (30): questionnaire, four-week action tracking, model training and validation.
- Research questions demonstrated (40): what predicts consistency; how algorithms compare; is tracking feasible?
- Discussion in class (20): use synthetic demo to demonstrate feasibility, discuss safeguards and limitations.

**Academic honesty:** No real field data were collected and no real participant models were evaluated while creating this prototype.
