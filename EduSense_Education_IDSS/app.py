"""EDU•SENSE: student-support Intelligent Decision Support System.

Local Streamlit teaching demonstration, NOT a real university deployment.
There is no login, institutional approval, consent workflow, or fairness audit.
Never upload or enter identifiable student records in this application.
"""
from __future__ import annotations
import io
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from case_log import ACTION_TYPES, STATUSES, add_case, list_cases, update_status
from scenario_inputs import validate_scenarios

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / 'artifacts'
MODEL_PATH = ARTIFACTS / 'risk_model.joblib'
METRICS_PATH = ARTIFACTS / 'results.json'
CASES_PATH = ROOT / 'local' / 'demo_support_cases.sqlite3'

st.set_page_config(page_title='EduSense | Education IDSS', page_icon='🎓',
                   layout='wide', initial_sidebar_state='expanded')

st.markdown('''<style>
.stApp { background: #f7f9fc; color: #1c2b45; }
section[data-testid="stSidebar"] { background: #111f36; }
section[data-testid="stSidebar"] * { color: #ecf5ff !important; }
section[data-testid="stSidebar"] div[data-testid="stWidgetLabel"] p { color:#bacbe0 !important; }
.edu-hero { padding: 26px 31px; border-radius: 18px;
 background: linear-gradient(115deg,#102746 0%,#185d86 65%,#0e8793 100%);
 color:#fff; box-shadow: 0 8px 28px rgba(11,31,65,.12); margin-bottom: 22px; }
.edu-hero h1 { font-size: 2rem; margin: 2px 0 8px; color:#fff; }
.edu-hero p { color:#dceef4; font-size: 1rem; margin:0; }
.edu-tag {font-size:.75rem;font-weight:700;letter-spacing:.14em;color:#9bf1e4}
.edu-section {font-size: 1.28rem; font-weight: 750; padding-top: 13px; color:#183653;}
div[data-testid="stMetric"] { border:1px solid #e1e8f1; border-radius:13px;
 background:#ffffff; padding: 12px 17px; box-shadow: 0 3px 16px rgba(0,0,0,.035);}
div[data-testid="stAlert"] {border-radius:12px;}
</style>''', unsafe_allow_html=True)

@st.cache_resource(show_spinner='Loading model…')
def load_model(path: str):
    # IMPORTANT: joblib/pickle files are executable if malicious.
    # Load ONLY locally generated, trusted model files. Never accept user-uploaded .joblib files.
    return joblib.load(path)

@st.cache_data(show_spinner=False)
def load_report(path: str):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def risk_band(probability: float, low: float, high: float) -> str:
    return 'Priority' if probability >= high else 'Review' if probability >= low else 'Routine'


def expected_action(band: str) -> str:
    return {'Routine': 'Routine monitoring',
            'Review': 'Voluntary tutor check-in',
            'Priority': 'Study planning session'}[band]


def fmt_percent(value) -> str:
    return f'{float(value):.1%}'


def show_header(title: str, subtitle: str):
    st.markdown(f'<div class="edu-hero"><div class="edu-tag">EDUSENSE  /  EDUCATIONAL IDSS</div>'
                f'<h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown('## 🎓 EDU•SENSE')
    st.caption('Machine-learning student support | Local research demonstrator')
    choice = st.radio('NAVIGATION', ['Overview', 'Predict & advise', 'Batch analysis',
                                     'Model evaluation', 'Support cases', 'Project guide'],
                      label_visibility='collapsed')
    st.divider()
    st.warning('Teaching prototype only. Do not use for decisions about real students.')
    st.caption('No institution logins • No student names • No cloud services')

if not MODEL_PATH.exists() or not METRICS_PATH.exists():
    show_header('Welcome to EduSense', 'Train a demo model to launch the dashboard.')
    st.info('The application is installed, but no trained model has been found.')
    st.markdown('**On Windows:** double-click `01_START_DEMO.bat` in the project folder. '
                'It creates synthetic data, trains the model and starts Streamlit.')
    st.code('python generate_demo_data.py --output data/demo_students.csv\n'
            'python train_model.py --data data/demo_students.csv --output artifacts --source demo\n'
            'python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false', language='bat')
    st.stop()

try:
    model = load_model(str(MODEL_PATH))
    report = load_report(str(METRICS_PATH))
except Exception as exc:
    st.error('Could not read local trained artifacts. Do not download untrusted model files. '
             'Delete artifacts and retrain using the supplied scripts.')
    st.code(str(exc))
    st.stop()

modules = model['modules']
cutoffs = model.get('tier_cutoffs', {'review': .4, 'priority': .65})
def tier(p):
    return risk_band(float(p), cutoffs['review'], cutoffs['priority'])
source = report.get('data_source', 'custom')
source_text = ('SYNTHETIC DEMO — fictional data' if report.get('synthetic_demo')
               else 'OULAD RESEARCH DATA' if source == 'oulad'
               else 'CUSTOM / SOURCE NOT VERIFIED')
st.sidebar.markdown(f'**DATA MODE:** {source_text}')
st.sidebar.caption(f"Model: {report['selected_model'].replace('_', ' ').title()}")

if choice == 'Overview':
    show_header('Student Success Intelligence',
                'A human-in-the-loop early-support decision dashboard • end of day 27')
    if report.get('synthetic_demo'):
        st.warning('All sample students and the model metrics are generated from SYNTHETIC data. '
                   'They do not measure real-world performance.')
    else:
        st.info('Research model trained on historical data. This is not a deployed or approved university service.')
    m = report['holdout']
    c1,c2,c3,c4 = st.columns(4)
    c1.metric('Eligible enrolments', f"{report['eligibility']['eligible_day28_rows']:,}")
    c2.metric('Holdout ROC-AUC', f"{m['roc_auc']:.3f}")
    c3.metric('Holdout recall', fmt_percent(m['recall']))
    c4.metric('Holdout F1-score', f"{m['f1']:.3f}")
    left,right = st.columns([1.35,1])
    with left:
        st.markdown('### What the model uses')
        features = pd.DataFrame({'Feature': ['Module code','Registration day',
                                            'Total VLE clicks (days 0–27)',
                                            'Days with VLE activity (days 0–27)'],
                                 'When available': ['Before course','At registration',
                                                    'By end of day 27','By end of day 27']})
        st.dataframe(features, hide_index=True, use_container_width=True)
    with right:
        st.markdown('### Support workflow')
        st.markdown('**1.** Enter an anonymous scenario  →  **2.** Review risk estimate  →  '
                    '**3.** Tutor checks context  →  **4.** Offer voluntary support.')
        st.info('Predictions are neither causally explanatory nor suitable for grading, '
                'scholarship withdrawal, exclusion or discipline.')
    try:
        preview = pd.read_csv(ARTIFACTS/'anonymous_preview.csv')
        st.markdown('### Historical outcome distribution (anonymous sample)')
        st.bar_chart(preview.groupby('code_module')['risk'].agg(['mean']).rename(
            columns={'mean':'Share with Fail/Withdrawn'}))
    except FileNotFoundError:
        pass

elif choice == 'Predict & advise':
    show_header('Predict & advise', 'Explore a hypothetical student activity scenario — no real identities')
    st.caption('All values refer to activity observed up to and including course day 27.')
    with st.form('predict'):
        a,b = st.columns(2)
        with a:
            code_module = st.selectbox('Course module', modules)
            registration = st.number_input('Registration day relative to module start',
                                           min_value=-500, max_value=27, value=-30, step=1)
        with b:
            clicks = st.number_input('Total VLE clicks, days 0–27',
                                     min_value=0, max_value=1_000_000, value=180, step=1)
            days = st.number_input('Days with VLE activity, days 0–27',
                                   min_value=0, max_value=28, value=10, step=1)
        submit = st.form_submit_button('Generate support estimate', type='primary', use_container_width=True)
    if submit:
        sample = pd.DataFrame([{'code_module':code_module, 'date_registration':registration,
                                'vle_clicks_days_0_27':clicks, 'vle_active_days_0_27':days}])
        try:
            sample, _, _ = validate_scenarios(sample, modules)
            probability = float(model['pipeline'].predict_proba(sample)[:,1][0])
            band = tier(probability)
            st.session_state['last_prediction'] = (code_module,probability,band)
        except ValueError as e:
            st.error(str(e))
    if 'last_prediction' in st.session_state:
        mod, prob, band = st.session_state['last_prediction']
        c1,c2,c3 = st.columns(3)
        c1.metric('Estimated historical outcome score', fmt_percent(prob))
        c2.metric('Illustrative support tier', band)
        c3.metric('Suggested first action', expected_action(band))
        st.progress(min(max(prob, 0), 1))
        st.caption('Support tiers use score-distribution cutoffs determined on validation data; they are not validated action thresholds.')
        st.caption('Score is derived from patterns in historical data; it is not a diagnosis, '
                   'causal explanation, or validated probability for a real student.')
        st.info('A trained human adviser must confirm context and respect student autonomy '
                'before offering any support. High score alone never authorizes adverse action.')
        st.markdown('### Optional: create a fictional support case')
        action = st.selectbox('Proposed voluntary support activity', ACTION_TYPES)
        if st.button('Save DEMO case locally'):
            case_id = add_case(CASES_PATH, mod, band, prob, action)
            st.success(f'Saved anonymous fictional case {case_id}. No personal details were stored.')

elif choice == 'Batch analysis':
    show_header('Batch scenario analysis', 'Score up to 50,000 anonymous scenarios')
    st.warning('Do not upload names, emails, institutional IDs, or other direct identifiers. '
               'Prepared OULAD day-28 files are supported; pseudonymous IDs and outcome '
               'metadata are discarded before scoring.')
    st.info('Upload the four-column template or the prepared `oulad_first28days.csv`. '
            'Raw `studentVle.csv` files cannot be scored alone; prepare them together with '
            '`studentInfo.csv` and `studentRegistration.csv` first.')
    example = pd.DataFrame([
        {'code_module':modules[0], 'date_registration':-40,
         'vle_clicks_days_0_27':250, 'vle_active_days_0_27':14},
        {'code_module':modules[0], 'date_registration':-4,
         'vle_clicks_days_0_27':20, 'vle_active_days_0_27':3},
    ])
    st.download_button('Download CSV template', data=example.to_csv(index=False),
                       file_name='anonymous_scenarios_template.csv', mime='text/csv')
    uploaded = st.file_uploader('Upload the four-column template or prepared OULAD day-28 CSV',
                                type=['csv'], max_upload_size=3)
    if uploaded is not None:
        try:
            if uploaded.size > 3_000_000:
                raise ValueError(
                    'This CSV exceeds the 3 MB upload limit. Raw studentVle.csv files are '
                    'too large and must be prepared with the other OULAD files first. '
                    'Upload the resulting data/oulad_first28days.csv instead.'
                )
            df = pd.read_csv(io.BytesIO(uploaded.getvalue()))
            df, ignored_metadata, excluded_rows = validate_scenarios(df, modules)
            if ignored_metadata:
                st.info('Ignored OULAD metadata columns before scoring: '
                        + ', '.join(ignored_metadata))
            if excluded_rows:
                st.info(f'Excluded {excluded_rows:,} OULAD records not eligible at the end of day 27.')
            proba = model['pipeline'].predict_proba(df)[:,1]
            result = df.copy()
            result['estimated_score'] = proba.round(5)
            result['support_tier'] = [tier(float(p)) for p in proba]
            st.metric('Scenarios evaluated', f'{len(result):,}')
            st.dataframe(result, hide_index=True, use_container_width=True)
            st.bar_chart(result.support_tier.value_counts())
            st.download_button('Download research-only CSV results',
                               data=result.to_csv(index=False), file_name='scenario_scores.csv',
                               mime='text/csv')
        except (ValueError, pd.errors.ParserError) as e:
            st.error(f'Invalid upload: {e}')

elif choice == 'Model evaluation':
    show_header('Model evaluation', 'Transparent comparisons, holdout metrics and limitations')
    st.write(f"**Training source:** {source_text}")
    st.write(f"**Split methodology:** {report['split_method']}")
    df = pd.DataFrame({k: {'Average precision':v['average_precision'],
                           'ROC-AUC':v['roc_auc'], 'Recall':v['recall'],
                           'F1':v['f1'], 'Brier score':v['brier_score']}
                       for k,v in report['validation'].items()}).T
    st.markdown('### Model comparison on validation group')
    st.dataframe(df.style.format('{:.3f}'), use_container_width=True)
    st.caption('Model selection used validation average precision, not the held-out test outcomes.')
    st.markdown('### Final model: independent holdout')
    hold = report['holdout']
    c1,c2,c3,c4 = st.columns(4)
    c1.metric('Precision', fmt_percent(hold['precision']))
    c2.metric('Recall', fmt_percent(hold['recall']))
    c3.metric('Average precision', f"{hold['average_precision']:.3f}")
    c4.metric('Brier score', f"{hold['brier_score']:.3f}")
    left,right = st.columns(2)
    with left:
        st.markdown('#### Confusion matrix counts')
        cm = hold['confusion']
        st.dataframe(pd.DataFrame({'Predicted No Risk': [cm['TN'],cm['FN']],
                                   'Predicted Risk':[cm['FP'],cm['TP']]},
                                  index=['Actual No Risk','Actual Risk']))
        st.caption(f"Threshold for this matrix: {hold['threshold']:.2f}, selected on validation data to optimize F1.")
    with right:
        st.markdown('#### Global permutation importance')
        st.caption('Mean drop in average precision when a feature is shuffled in the holdout sample. '
                   'This is model sensitivity, NOT a causal explanation.')
        st.bar_chart(pd.Series(report['permutation_importance_mean_ap_drop']).sort_values())
    if report.get('by_module'):
        st.markdown('### Holdout performance by course module')
        by = pd.DataFrame({m:{'n':v['n'], 'ROC-AUC':v['roc_auc'],
                                   'Recall':v['recall']} for m,v in report['by_module'].items()}).T
        st.dataframe(by, use_container_width=True)
    st.info(f"Illustrative support tier cutoffs (validation score percentiles): Review ≥ {cutoffs['review']:.3f}; Priority ≥ {cutoffs['priority']:.3f}. These are not approved policy thresholds.")
    st.markdown('### Known limitations')
    for note in report.get('limitations', []):
        st.markdown(f'- {note}')
    st.download_button('Download model evaluation JSON',
                       data=METRICS_PATH.read_text(encoding='utf-8'),
                       file_name='evaluation_results.json', mime='application/json')

elif choice == 'Support cases':
    show_header('Fictional support cases', 'Track mock adviser actions without student identities')
    st.info('Local SQLite case log for class demonstrations only. Not production access-controlled.')
    cases = list_cases(CASES_PATH)
    if cases.empty:
        st.write('No sample cases yet. Create a fictional case from **Predict & advise**.')
    else:
        st.dataframe(cases, use_container_width=True, hide_index=True)
        with st.form('editcase'):
            case_id = st.selectbox('Case to update', cases.case_id.tolist())
            status = st.selectbox('New demo status', STATUSES)
            if st.form_submit_button('Save status'):
                if update_status(CASES_PATH, case_id, status):
                    st.success('Demo support-case status updated. Refresh to view changes.')

elif choice == 'Project guide':
    show_header('Project guide and methodology', 'Everything you need to understand and extend this IDSS')
    st.markdown('''### Purpose
    This research project illustrates a day-28 academic-support early-warning workflow.
    It uses anonymous activity features to estimate association with later failure or withdrawal.
    Decisions stay with a tutor or adviser; the system does not automatically contact students.

    ### Data sources
    - **Demo:** Automatically generated synthetic enrolments, labeled *SYNTHETIC*.
    - **Research:** The anonymized Open University Learning Analytics Dataset (OULAD),
      originally described by Kuzilek, Hlosta and Zdrahal (2017).
    - **Real data instructions:** Download raw `studentInfo.csv`, `studentRegistration.csv`
      and `studentVle.csv` from the dataset site, run `prepare_oulad.py`, then `train_model.py`.

    ### Inputs and outputs
    Inputs: course module, registration date, VLE clicks in days 0–27,
    and number of active days in days 0–27. The label is later Fail/Withdrawn vs Pass/Distinction.
    Future outcomes and withdrawal dates are never given to the fitted model.

    ### ML approach
    Logistic Regression and Random Forest are compared on an independent validation group;
    the selected model is refitted to the training group, then evaluated on a held-out group.
    When the dataset contains presentation `2014J`, it is held out as a time-based cohort.
    Student IDs are used only to prevent the same person crossing train/test splits.

    ### Important safeguards
    This software is missing user authorization, consent, retention policies, fairness testing,
    externally validated calibration and prospective intervention evaluation. All such components
    require institutional governance before use with real student records.

    ### Attribution
    OULAD: Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017).
    *Open University Learning Analytics dataset*. Scientific Data, 4, 170171.
    https://doi.org/10.1038/sdata.2017.171
    ''')
    st.caption(f"Trained data SHA-256: {report['dataset_sha256']}")
