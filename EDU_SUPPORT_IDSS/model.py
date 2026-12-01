"""Explainable demonstration model trained on SYNTHETIC data, not an institutional dataset.

This is only a technical demonstration. Predictions and bands are NOT calibrated
or validated for real student support decisions. Never use for punitive purposes.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression

FEATURES = [
    'attendance_pct', 'assessment_avg', 'missing_assignments',
    'lms_active_days_14', 'course_progress_pct'
]
LABELS = {
    'attendance_pct': 'Low attendance',
    'assessment_avg': 'Low assessment results',
    'missing_assignments': 'Outstanding assignments',
    'lms_active_days_14': 'Limited recent LMS activity',
    'course_progress_pct': 'Limited course progress',
}
MODEL_VERSION = 'synthetic-logreg-demo-v1'


def transform(row):
    return np.array([
        (100 - row['attendance_pct']) / 100,
        (100 - row['assessment_avg']) / 100,
        min(row['missing_assignments'], 8) / 8,
        (14 - row['lms_active_days_14']) / 14,
        (100 - row['course_progress_pct']) / 100,
    ], dtype=float)


def _build_model():
    rng = np.random.default_rng(2026)
    n = 4400
    attendance = rng.uniform(25, 100, n)
    assessment = rng.uniform(20, 100, n)
    missing = rng.integers(0, 9, n)
    lms = rng.integers(0, 15, n)
    progress = rng.uniform(15, 100, n)
    matrix = np.column_stack(((100-attendance)/100, (100-assessment)/100,
                               missing/8, (14-lms)/14, (100-progress)/100))
    # This probability distribution is invented for illustrating code behavior.
    logits = -4.2 + matrix @ np.array([2.6, 2.3, 1.5, 1.3, 1.7])
    pseudo_prob = 1.0 / (1.0 + np.exp(-logits))
    pseudo_labels = rng.binomial(1, pseudo_prob)
    estimator = LogisticRegression(max_iter=700, random_state=2026)
    estimator.fit(matrix, pseudo_labels)
    return estimator


MODEL = _build_model()


def analyze(row):
    """Return *illustrative* risk estimate, explanatory factors and supportive suggestions."""
    supplied = sum(row.get(k) is not None for k in FEATURES)
    if supplied < 5:  # Avoid disguising absent data as observed zeroes.
        missing = [LABELS[k] for k in FEATURES if row.get(k) is None]
        return {
            'probability': None, 'band': 'Insufficient data', 'version': MODEL_VERSION,
            'factors': [], 'recommendations': [
                'Verify available student records before assessing risk.',
                'Offer an ordinary check-in without treating missing data as poor engagement.'
            ],
            'notice': 'One or more indicators are missing: ' + ', '.join(missing) + '.',
        }
    x = transform(row)
    p = float(MODEL.predict_proba(x.reshape(1, -1))[0, 1])
    band = 'High' if p >= 0.65 else ('Moderate' if p >= 0.35 else 'Low')
    contributions = MODEL.coef_[0] * x
    factor_data = [
        {'label': LABELS[key], 'weight': round(float(contributions[i]), 3),
         'detail': _factor_detail(key, row[key])}
        for i, key in enumerate(FEATURES)
    ]
    factor_data.sort(key=lambda item: item['weight'], reverse=True)
    suggestions = []
    if row['missing_assignments'] >= 2:
        suggestions.append('Offer an assignment-planning conversation and check for submission barriers.')
    if row['attendance_pct'] < 75:
        suggestions.append('Invite an attendance check-in; discuss schedule and access barriers.')
    if row['assessment_avg'] < 60:
        suggestions.append('Offer subject-specific tutoring or a study-skills appointment.')
    if row['lms_active_days_14'] < 4:
        suggestions.append('Check LMS access and learning-resource availability without assuming disengagement.')
    if row['course_progress_pct'] < 45:
        suggestions.append('Discuss an achievable course catch-up plan with the learner.')
    if not suggestions:
        suggestions.append('Continue routine supportive academic monitoring.')
    suggestions.append('Any intervention must be reviewed and approved by a human adviser.')
    return {
        'probability': round(p, 4), 'band': band, 'version': MODEL_VERSION,
        'factors': factor_data[:4], 'recommendations': suggestions,
        'notice': 'Synthetic-data demonstration. Scores and 35%/65% bands are not validated policy thresholds.',
    }


def _factor_detail(key, value):
    if key.endswith('_pct') or key == 'assessment_avg':
        return f'{value:g}% recorded'
    if key == 'missing_assignments':
        return f'{value} outstanding'
    return f'{value} active days in the last 14'
