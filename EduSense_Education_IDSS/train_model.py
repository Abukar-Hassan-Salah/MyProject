"""Train an educational day-28 student support IDSS model.

WARNING: This is a research demonstrator, not an institutional production tool.
Only module, registration day, and VLE activity through day 27 are model inputs.
Outcome/withdrawal fields are used ONLY for eligibility and target construction.
The output is a historical-outcome association, NOT a causal assessment of a learner.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

KEY = ['code_module', 'code_presentation', 'id_student']
REQUIRED = set(KEY + ['date_registration', 'date_unregistration',
                      'vle_clicks_days_0_27', 'vle_active_days_0_27', 'final_result'])
FEATURES = ['code_module', 'date_registration', 'vle_clicks_days_0_27', 'vle_active_days_0_27']
LEAKAGE_COLUMNS = {'final_result', 'date_unregistration'}
assert not LEAKAGE_COLUMNS.intersection(FEATURES)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load_eligible(path: Path):
    df = pd.read_csv(path, low_memory=False, na_values=['?', ''])
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError('Dataset missing columns: ' + ', '.join(sorted(missing)))
    if df[KEY].isna().any().any():
        raise ValueError('An enrolment is missing its module, presentation or student ID.')
    if df.duplicated(KEY).any():
        raise ValueError('Duplicated enrolment keys: module + presentation + student must be unique.')
    df = df.copy()
    numerical = ['date_registration', 'date_unregistration',
                 'vle_clicks_days_0_27', 'vle_active_days_0_27']
    for col in numerical:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    if df[['vle_clicks_days_0_27', 'vle_active_days_0_27']].isna().any().any():
        raise ValueError('Early VLE activity missing: inspect the input; do not silently impute these counts.')
    if df['code_module'].astype(str).str.strip().eq('').any():
        raise ValueError('Blank course module codes.')
    clicks, days = df['vle_clicks_days_0_27'], df['vle_active_days_0_27']
    if ((clicks < 0).any() or (days < 0).any() or (days > 28).any() or
        (clicks.eq(0) & days.gt(0)).any() or (clicks.gt(0) & days.eq(0)).any() or
        (clicks < days).any()):
        raise ValueError('Impossible day-0-to-27 activity counts were found.')
    if df['final_result'].isna().any():
        raise ValueError('Outcome labels are missing.')
    outcome_ok = df['final_result'].isin(['Pass', 'Distinction', 'Fail', 'Withdrawn'])
    eligible = (df['date_registration'].notna() & df['date_registration'].le(27)
                & (df['date_unregistration'].isna() | df['date_unregistration'].gt(27))
                & (~df['final_result'].eq('Withdrawn') | df['date_unregistration'].notna())
                & outcome_ok)
    data = df.loc[eligible].copy()
    if data.empty:
        raise ValueError('No enrolments were eligible at the end of day 27.')
    data['risk'] = data['final_result'].isin(['Fail', 'Withdrawn']).astype('int8')
    details = {'all_rows': int(len(df)), 'eligible_day28_rows': int(len(data)),
               'excluded_rows': int((~eligible).sum()),
               'risk_rate': float(data['risk'].mean()),
               'outcomes': {str(k): int(v) for k,v in data['final_result'].value_counts().items()}}
    return data, details


def get_pipeline(name: str):
    numeric = ['date_registration', 'vle_clicks_days_0_27', 'vle_active_days_0_27']
    num_steps = [('missing', SimpleImputer(strategy='median'))]
    if name == 'logistic':
        num_steps.append(('scale', StandardScaler()))
    transformer = ColumnTransformer([
        ('course', OneHotEncoder(handle_unknown='ignore'), ['code_module']),
        ('numeric', Pipeline(num_steps), numeric),
    ], remainder='drop')
    if name == 'logistic':
        estimator = LogisticRegression(max_iter=2000, random_state=42)
    elif name == 'random_forest':
        estimator = RandomForestClassifier(n_estimators=130, max_depth=10,
                                           min_samples_leaf=12, n_jobs=-1, random_state=42)
    else:
        raise ValueError(name)
    return Pipeline([('preparation', transformer), ('estimator', estimator)])


def metrics(y, probability, threshold=0.5):
    y = np.asarray(y).astype(int)
    p = np.asarray(probability).astype(float)
    if len(set(y)) < 2:
        raise ValueError('Evaluation group must contain positive and negative outcomes.')
    prediction = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, prediction, labels=[0, 1]).ravel()
    return {
        'n': int(len(y)), 'outcome_risk_rate': round(float(y.mean()), 5),
        'threshold': float(threshold),
        'roc_auc': round(float(roc_auc_score(y, p)), 5),
        'average_precision': round(float(average_precision_score(y, p)), 5),
        'precision': round(float(precision_score(y, prediction, zero_division=0)), 5),
        'recall': round(float(recall_score(y, prediction, zero_division=0)), 5),
        'f1': round(float(f1_score(y, prediction, zero_division=0)), 5),
        'brier_score': round(float(brier_score_loss(y, p)), 5),
        'confusion': {'TN': int(tn), 'FP': int(fp), 'FN': int(fn), 'TP': int(tp)},
    }


def split_sets(df: pd.DataFrame):
    """Hold out 2014J when available. Keep each student in only one split."""
    if '2014J' in set(df['code_presentation']):
        test_mask = df['code_presentation'].eq('2014J')
        test_ids = set(df.loc[test_mask, 'id_student'])
        training = df.loc[~test_mask & ~df['id_student'].isin(test_ids)].copy()
        holdout = df.loc[test_mask].copy()
        method = '2014J presentation holdout; train excludes overlapping student IDs'
    else:
        train_i, test_i = next(GroupShuffleSplit(test_size=0.20, n_splits=1, random_state=2026)
                               .split(df, groups=df.id_student))
        training = df.iloc[train_i].copy()
        holdout = df.iloc[test_i].copy()
        method = 'GroupShuffleSplit fallback (not a temporal evaluation)'
    if len(training) < 150 or len(holdout) < 50:
        raise ValueError('Not enough training/holdout records; use a larger dataset.')
    if set(training.id_student) & set(holdout.id_student):
        raise AssertionError('Student leakage between training and held-out test.')
    tr_i, va_i = next(GroupShuffleSplit(test_size=.20, n_splits=1, random_state=42)
                       .split(training, groups=training.id_student))
    fit = training.iloc[tr_i].copy()
    validation = training.iloc[va_i].copy()
    for name, part in [('train', fit), ('validation', validation), ('test', holdout)]:
        if part.risk.nunique() < 2:
            raise ValueError(f'{name} split has only one outcome class; use more balanced data.')
    return training, fit, validation, holdout, method


def train(data_path: Path, output: Path, source: str = 'custom') -> dict:
    if not data_path.exists():
        raise FileNotFoundError(f'Data file not found: {data_path}')
    df, eligibility = load_eligible(data_path)
    training, fit, validation, holdout, split_method = split_sets(df)
    comparisons = {}
    models = {}
    for name in ('logistic', 'random_forest'):
        pipe = get_pipeline(name)
        pipe.fit(fit[FEATURES], fit.risk)
        p = pipe.predict_proba(validation[FEATURES])[:, 1]
        comparisons[name] = metrics(validation.risk, p)
        models[name] = pipe
        print(f'Validation {name}: average precision={comparisons[name]["average_precision"]:.3f}')
    selected_name = max(comparisons, key=lambda n: comparisons[n]['average_precision'])
    # Choose a screening cutoff using validation only, not held-out outcomes.
    validation_probs = models[selected_name].predict_proba(validation[FEATURES])[:, 1]
    thresholds = np.linspace(0.05, 0.70, 66)
    decision_threshold = float(max(thresholds, key=lambda t:
        f1_score(validation.risk, validation_probs >= t, zero_division=0)))
    # Illustrative tiers use the validation score distribution (NOT clinical cutoffs).
    tier_low, tier_high = [float(x) for x in np.quantile(validation_probs, [0.60, 0.85])]
    selected = get_pipeline(selected_name)
    selected.fit(training[FEATURES], training.risk)
    p_test = selected.predict_proba(holdout[FEATURES])[:, 1]
    test_report = metrics(holdout.risk, p_test, threshold=decision_threshold)
    print(f'Selected {selected_name}; holdout AUC={test_report["roc_auc"]:.3f}')

    importance_df = holdout[FEATURES].sample(n=min(len(holdout), 350), random_state=42)
    importance_y = holdout.loc[importance_df.index, 'risk']
    importance = permutation_importance(selected, importance_df, importance_y,
                                        scoring='average_precision', n_repeats=3,
                                        random_state=42, n_jobs=1)
    importance_scores = {k: round(float(v), 6) for k, v in
                         zip(FEATURES, importance.importances_mean)}
    by_module = {}
    for module, group in holdout.assign(predicted_probability=p_test).groupby('code_module'):
        if len(group) >= 20 and group.risk.nunique() == 2:
            by_module[str(module)] = metrics(group.risk, group.predicted_probability,
                                              threshold=decision_threshold)

    report = {
        'title': 'Education IDSS day-28 historical outcome risk',
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'data_source': source,
        'synthetic_demo': bool(source == 'demo'),
        'dataset_file': data_path.name,
        'dataset_sha256': sha256(data_path),
        'python_package_scikit_learn': sklearn.__version__,
        'prediction_target': 'Fail OR Withdrawn after day 27 versus Pass OR Distinction',
        'snapshot': 'course day 27, before future final outcome',
        'features': FEATURES, 'excluded_future_columns': sorted(LEAKAGE_COLUMNS),
        'split_method': split_method,
        'n_model_selection_fit': int(len(fit)),
        'n_model_selection_validation': int(len(validation)),
        'n_final_training': int(len(training)),
        'n_holdout': int(len(holdout)),
        'eligibility': eligibility, 'validation': comparisons,
        'selected_model': selected_name, 'holdout': test_report,
        'validation_selected_f1_cutoff': decision_threshold,
        'illustrative_tier_cutoffs': {'review': round(tier_low, 6), 'priority': round(tier_high, 6)},
        'permutation_importance_mean_ap_drop': importance_scores,
        'by_module': by_module,
        'limitations': [
            'An educational prototype; not approved for institutional decisions.',
            'Association is not causation; this model does not explain why a student struggles.',
            'No prospective intervention trial, impact analysis or fairness audit.',
            'Reported outputs depend on the selected source, cohort and evaluation design.',
            'Model scores and triage thresholds require calibration and local review before use.',
        ],
    }
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump({'pipeline': selected, 'features': FEATURES, 'model_name': selected_name,
                 'source': source, 'synthetic_demo': bool(source == 'demo'),
                 'modules': sorted(df.code_module.astype(str).unique().tolist()),
                 'tier_cutoffs': {'review': tier_low, 'priority': tier_high},
                 'data_hash': report['dataset_sha256']}, output / 'risk_model.joblib')
    (output / 'results.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    cols = ['code_module', 'code_presentation', 'date_registration',
            'vle_clicks_days_0_27', 'vle_active_days_0_27', 'risk']
    df[cols].sample(n=min(len(df), 500), random_state=42).to_csv(output / 'anonymous_preview.csv', index=False)
    return report


def main():
    ap = argparse.ArgumentParser(description='Train education IDSS day-28 model (local research demo).')
    ap.add_argument('--data', required=True, type=Path)
    ap.add_argument('--output', default=Path('artifacts'), type=Path)
    ap.add_argument('--source', choices=['demo', 'oulad', 'custom'], default='custom',
                    help='Explicitly label the source; never mislabel generated data as OULAD.')
    args = ap.parse_args()
    result = train(args.data, args.output, args.source)
    print(json.dumps({'source': result['data_source'], 'selected_model': result['selected_model'],
                      'holdout_metrics': result['holdout'], 'output': str(args.output)}, indent=2))

if __name__ == '__main__':
    main()
