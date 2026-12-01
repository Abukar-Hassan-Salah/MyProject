# EDU•SENSE — Education Intelligent Decision Support System

**Complete local Windows demonstrator:** Streamlit dashboard, training scripts,
batch analysis, model evaluation, case tracking, tests, and OULAD import.

> **IMPORTANT:** Research/teaching software only. Never enter identifiable
> learner records. Demo data is generated and fictional. Real model performance
> is not established until training and evaluation with the supplied OULAD data.
> Scores are *not* automatically actionable and are not causal explanations.

## Fastest start: Windows (double-click)

1. Install Python 3.11 or Python 3.12 from https://www.python.org/downloads/ .
2. Extract this entire ZIP to a normal folder, e.g. `C:\Education_IDSS`.
3. Double-click **`01_START_DEMO.bat`**. Allow package installation to finish.
4. The browser opens at **http://localhost:8501**. If not, open this URL manually.
5. Explore **Overview**, **Predict & advise**, **Batch analysis**, **Model evaluation**,
   **Support cases**, and **Project guide**.
6. Stop the server using **Ctrl+C** in the Command Prompt window.
7. Next time, double-click **`02_OPEN_APP.bat`** (does not retrain).

No SQL Server or XAMPP is required for this Python demonstration.
The case log uses a local SQLite database (created automatically).

## Manual startup using Windows Command Prompt

```bat
cd C:\Education_IDSS
py -3 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python generate_demo_data.py --output data\demo_students.csv
python train_model.py --data data\demo_students.csv --output artifacts --source demo
python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
```

To run tests:

```bat
python -m pytest -q
```

## Train on the REAL (anonymized) OULAD data

The official Open University Learning Analytics Dataset is published at
https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset
and https://analyse.kmi.open.ac.uk/open_dataset .
The CSV archive can be large (particularly `studentVle.csv`). Do not extract
it into the system Python folder or put it under a cloud-synced class drive.

**Option A — Use the official 3-file OULAD raw source:**

1. Download/extract the official dataset if it is not already present.
2. Place `studentInfo.csv`, `studentRegistration.csv`, and `studentVle.csv`
   directly in `data\` or inside `data\OULAD\`.
3. Run (from activated project environment):

```bat
python prepare_oulad.py --input data --output data\oulad_first28days.csv
python train_model.py --data data\oulad_first28days.csv --output artifacts --source oulad
python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
```

The project’s Windows launcher also detects raw files in either location and
prepares the derivative automatically.

**Option B — Already have the `oulad_first28days.csv` derivative:**
Place the derivative in `data\`, then skip the raw-data preparation step.
Run the two `train_model.py` and Streamlit commands above.

Double-click **`03_TRAIN_REAL_OULAD.bat`** to train and launch using either
option. This replaces the demo model in `artifacts`.

### Data leakage precautions

- Historical outcomes and withdrawal dates are **not input features**.
- Only enrolments that were registered and still participating by day 27 are eligible.
- Students repeated across module presentations never span train/test splits.
- A `2014J` cohort is held out when present, never used to select models.
- There is no model-generated evidence of causal mechanisms or individual needs.
- Module subgroup reporting is **not** a full fairness audit.

## CSV input for batch analysis

Batch analysis accepts either the four-column anonymous scenario template or
the prepared `data\oulad_first28days.csv` file (up to 50,000 rows). For the
prepared OULAD file, ineligible enrolments are excluded and OULAD-specific
metadata is discarded before scoring; only these four model inputs are used
and shown:

```csv
code_module,date_registration,vle_clicks_days_0_27,vle_active_days_0_27
AAA,-45,200,12
BBB,-12,15,2
```

Download the example CSV directly from the web dashboard.
Do not upload raw `studentVle.csv` by itself; prepare it with
`studentInfo.csv` and `studentRegistration.csv` as described above. The batch
upload limit is 3 MB, so use the prepared day-28 file rather than the raw,
large clickstream export.

## Project structure

```text
Education_IDSS_Complete_Application/
├── 01_START_DEMO.bat          # install, synthesize, train, launch
├── 02_OPEN_APP.bat            # launch trained dashboard
├── 03_TRAIN_REAL_OULAD.bat    # prepare official data, train, launch
├── 04_RUN_TESTS.bat           # automated verification
├── app.py                     # Streamlit UI
├── train_model.py             # data checking, training, evaluation
├── generate_demo_data.py     # reproducible fictional data
├── prepare_oulad.py          # chunk processing of official raw OULAD
├── case_log.py                # local fictional case tracking (SQLite)
├── requirements.txt          # dependencies
├── tests/                     # automated tests
├── MODEL_CARD.md              # risks, validation and limitations
├── assets/                    # project architecture visuals
├── data/                      # input CSV files
├── artifacts/                 # generated model, metrics and preview
└── local/                     # generated local demo support log
```

## Troubleshooting

- **`py` not recognized:** install Python and enable its launcher, or use `python`.
- **`.venv` activation blocked:** use Command Prompt (CMD), not PowerShell.
- **Package install failed:** ensure Internet access for pip, then retry `01_START_DEMO.bat`.
- **No model:** run `01_START_DEMO.bat` before `02_OPEN_APP.bat`.
- **Dataset file missing:** use demo first, or download/extract the OULAD raw files.
- **Unexpected model errors:** stop Streamlit and retrain using your current Python packages.
- **Port 8501 occupied:** `python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8502 --browser.gatherUsageStats false`.
- **Start script closes immediately:** run it from an open CMD window to read error output.

## Research citation

Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning
Analytics dataset. *Scientific Data, 4*, 170171.
https://doi.org/10.1038/sdata.2017.171

Dataset is distributed separately under CC BY 4.0. The application ships
with **fictional demo data only**, not a copy of OULAD.
