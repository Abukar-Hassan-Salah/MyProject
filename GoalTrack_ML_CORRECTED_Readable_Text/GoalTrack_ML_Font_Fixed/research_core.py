"""Chapter 3 measurement and machine-learning evaluation core.

Predictors are strictly baseline questionnaire items and context covariates.
Four-week logs are outcomes ONLY.  This app is a research prototype, not a
validated psychological instrument or a deployed decision system.
"""
from __future__ import annotations

from datetime import datetime, date, timedelta
import io
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    average_precision_score, confusion_matrix, brier_score_loss,
)
from sklearn.model_selection import train_test_split, StratifiedKFold, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

ITEMS = {
    'TM1': ('Time management', 'I set aside a specific time for my most important tasks.'),
    'TM2': ('Time management', 'I usually follow the time blocks I planned.'),
    'PL1': ('Daily planning', 'I prepare a realistic plan before starting my day.'),
    'PL2': ('Daily planning', 'I break larger goals into smaller actions.'),
    'PR1': ('Task prioritisation', 'I begin with the tasks that matter most to my main goal.'),
    'PR2': ('Task prioritisation', 'I can decide which activities should be done first.'),
    'PC1': ('Procrastination', 'I delay important tasks even when I have time to do them.'),
    'PC2': ('Procrastination', 'I often postpone starting difficult tasks.'),
    'SD1': ('Self-discipline', 'I continue a planned activity even when I feel distracted.'),
    'SD2': ('Self-discipline', 'I make an effort to resume after an interruption.'),
    'SE1': ('Self-efficacy', 'I am confident I can carry out difficult goal-related actions.'),
    'GM1': ('Goal monitoring', 'I check my progress against my personal goals regularly.'),
    'GM2': ('Goal monitoring', 'I review why an important task was not completed.'),
    'HA1': ('Habit automaticity', 'Working on my main goal has become part of my routine.'),
}
AGE_GROUPS = ['18–24', '25–34', '35–44', '45–54', '55+', 'Prefer not to say']
OCCUPATIONS = ['Student', 'Employed', 'Self-employed', 'Unemployed', 'Homemaker', 'Other']
GOALS = ['Education', 'Career/work', 'Business', 'Health', 'Personal development', 'Other']
CAT = ['age_group', 'occupation', 'goal_domain']
NUM = list(ITEMS) + ['workload']
INPUTS = CAT + NUM


def validate_survey(item):
    for col in ITEMS:
        value = item.get(col)
        if not isinstance(value, int) or not 1 <= value <= 5:
            raise ValueError(f'{col} must be a whole number from 1 to 5.')
    for col, options in [('age_group', AGE_GROUPS), ('occupation', OCCUPATIONS), ('goal_domain', GOALS)]:
        if item.get(col) not in options:
            raise ValueError(f'Invalid {col}.')
    w = item.get('workload')
    if not isinstance(w, int) or not 1 <= w <= 5:
        raise ValueError('Workload must be between 1 and 5.')
    goal = str(item.get('main_goal', '')).strip()
    if len(goal) < 5 or len(goal) > 240:
        raise ValueError('Provide one brief, concrete personal goal (5–240 characters).')
    return True


def eligibility_table(baseline, tracking, today=None):
    """Assemble historical baseline + action logs with strict 28-day complete follow-up.

    Excluded rows and reasons are counted. An unresolved action is missing, never
    automatically coded as a non-completion. Each of four weeks must include a
    preplanned action. Import timestamps can be in local ISO date/datetime form.
    """
    today = pd.Timestamp(today or date.today()).normalize()
    b = baseline.copy()
    t = tracking.copy()
    for col in ['participant_id', 'enrolled_at'] + INPUTS:
        if col not in b:
            raise ValueError(f'Questionnaire CSV missing column: {col}')
    for col in ['participant_id','due_date','planned_at','completed']:
        if col not in t:
            raise ValueError(f'Tracking CSV missing column: {col}')
    if b.participant_id.isna().any() or b.participant_id.duplicated().any():
        raise ValueError('Questionnaire participant_id must be unique and non-empty.')
    b['enrolled_at'] = pd.to_datetime(b['enrolled_at'], errors='coerce').dt.normalize()
    t['due_date'] = pd.to_datetime(t['due_date'], errors='coerce').dt.normalize()
    t['planned_at'] = pd.to_datetime(t['planned_at'], errors='coerce', utc=True).dt.tz_localize(None).dt.normalize()
    t['completed'] = t['completed'].fillna('').astype(str).str.strip().str.upper()
    res = []
    stats = {'questionnaires': len(b), 'eligible': 0, 'excluded_not_mature': 0,
             'excluded_invalid_baseline': 0, 'excluded_insufficient_plan': 0,
             'excluded_unresolved': 0, 'excluded_bad_log': 0}
    for _, person in b.iterrows():
        start = person['enrolled_at']
        if pd.isna(start):
            stats['excluded_invalid_baseline'] += 1; continue
        if start + pd.Timedelta(days=28) > today:
            stats['excluded_not_mature'] += 1; continue
        if person[INPUTS].isna().any() or not all(1 <= pd.to_numeric(person[q], errors='coerce') <= 5 for q in NUM):
            stats['excluded_invalid_baseline'] += 1; continue
        logs = t[t['participant_id'].astype(str) == str(person['participant_id'])].copy()
        if logs.empty:
            stats['excluded_insufficient_plan'] += 1; continue
        # Dates must be parseable, plan committed strictly BEFORE scheduled day
        invalid = logs['due_date'].isna() | logs['planned_at'].isna()
        if invalid.any():
            stats['excluded_bad_log'] += 1; continue
        in_window = (logs['due_date'] > start) & (logs['due_date'] <= start + pd.Timedelta(days=28))
        committed = logs['planned_at'] < logs['due_date']
        logs = logs.loc[in_window & committed].copy()
        if len(logs) < 4:
            stats['excluded_insufficient_plan'] += 1; continue
        logs['week'] = ((logs['due_date'] - start).dt.days - 1) // 7 + 1
        if set(logs['week']) != {1, 2, 3, 4}:
            stats['excluded_insufficient_plan'] += 1; continue
        if not logs['completed'].isin(['Y', 'N']).all():
            stats['excluded_unresolved'] += 1; continue
        d = person.to_dict()
        d['planned_actions'] = int(len(logs))
        d['completed_actions'] = int((logs['completed']=='Y').sum())
        d['consistency_ratio'] = round(d['completed_actions'] / d['planned_actions'], 6)
        res.append(d)
    stats['eligible'] = len(res)
    return pd.DataFrame(res), stats


def _to_float(x):
    return round(float(x), 5)


def compare_models(frame, cutoff=0.80):
    if not 0.5 <= float(cutoff) <= 0.99:
        raise ValueError('Classification cutoff must be between 0.50 and 0.99.')
    df = frame.copy()
    for col in INPUTS:
        if col not in df:
            raise ValueError(f'Missing predictor column: {col}')
    if 'consistency_ratio' not in df:
        if {'planned_actions','completed_actions'} <= set(df.columns):
            planned = pd.to_numeric(df['planned_actions'], errors='coerce')
            done = pd.to_numeric(df['completed_actions'], errors='coerce')
            df['consistency_ratio'] = done / planned.replace(0, np.nan)
        else:
            raise ValueError('Provide consistency_ratio or both planned_actions and completed_actions.')
    df['consistency_ratio'] = pd.to_numeric(df['consistency_ratio'], errors='coerce')
    for col in NUM:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    valid = df['consistency_ratio'].between(0,1)
    for col in NUM:
        valid &= df[col].between(1,5)
    for col in CAT:
        valid &= df[col].notna()
    data = df.loc[valid].copy()
    if len(data) < 40:
        raise ValueError(f'At least 40 complete labeled participants are required for this demo comparator. Available: {len(data)}.')
    y = (data['consistency_ratio'] >= cutoff).astype(int)
    counts = y.value_counts().to_dict()
    if min(counts.get(0,0), counts.get(1,0)) < 12:
        raise ValueError(f'Need at least 12 cases in each class for a stable holdout and CV. Current: high={counts.get(1,0)} lower={counts.get(0,0)}. Try more data or justified cutoff sensitivity.')
    X = data[INPUTS].copy()
    X_train, X_test, y_train, y_test = train_test_split(X,y,test_size=0.2,random_state=42,stratify=y)
    small = min(int(y_train.sum()), int(len(y_train)-y_train.sum()))
    k = min(4,small)
    if k < 3:
        raise ValueError('Not enough training examples per class for stratified CV.')
    cv = StratifiedKFold(n_splits=k,shuffle=True,random_state=42)
    def prep(scale):
        numeric = Pipeline([('impute',SimpleImputer(strategy='median'))] + ([('scale',StandardScaler())] if scale else []))
        categorical = Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))])
        return ColumnTransformer([('num',numeric,NUM),('cat',categorical,CAT)])
    models = [
        ('Logistic Regression',LogisticRegression(max_iter=1500,class_weight='balanced',random_state=42),{'model__C':[0.3,1.0,3.0]},True),
        ('Random Forest',RandomForestClassifier(n_estimators=160,class_weight='balanced',random_state=42,n_jobs=1),{'model__max_depth':[5,None], 'model__min_samples_leaf':[1,3]},False),
        ('SVM (RBF)',SVC(kernel='rbf',probability=True,class_weight='balanced',random_state=42),{'model__C':[0.5,2.0], 'model__gamma':['scale']},True),
        ('XGBoost',XGBClassifier(n_estimators=120,learning_rate=0.08,eval_metric='logloss',random_state=42,n_jobs=1,tree_method='hist'),{'model__max_depth':[2,4],'model__subsample':[0.8,1.0]},False),
    ]
    out=[]; fits={}; probs={}
    for name, model, params, scale in models:
        pipe=Pipeline([('pre',prep(scale)),('model',model)])
        grid=GridSearchCV(pipe,params,scoring='roc_auc',cv=cv,refit=True,n_jobs=1,error_score='raise')
        grid.fit(X_train,y_train)
        p=grid.predict_proba(X_test)[:,1]
        pred=(p>=0.5).astype(int)
        # Participant-level bootstrap uncertainty for the untouched holdout.
        rng = np.random.default_rng(42)
        auc_boot = []
        y_arr = y_test.to_numpy()
        for _ in range(250):
            idx = rng.integers(0, len(y_arr), size=len(y_arr))
            if len(np.unique(y_arr[idx])) == 2:
                auc_boot.append(roc_auc_score(y_arr[idx], p[idx]))
        lo, hi = np.quantile(auc_boot, [0.025, 0.975]) if auc_boot else (float('nan'), float('nan'))
        m={
          'auc_ci_low':_to_float(lo), 'auc_ci_high':_to_float(hi),
          'model': name,'cv_auc':_to_float(grid.best_score_),
          'roc_auc':_to_float(roc_auc_score(y_test,p)),
          'pr_auc':_to_float(average_precision_score(y_test,p)),
          'f1':_to_float(f1_score(y_test,pred,zero_division=0)),
          'accuracy':_to_float(accuracy_score(y_test,pred)),
          'precision':_to_float(precision_score(y_test,pred,zero_division=0)),
          'recall':_to_float(recall_score(y_test,pred,zero_division=0)),
          'brier':_to_float(brier_score_loss(y_test,p)),
          'confusion': confusion_matrix(y_test,pred,labels=[0,1]).tolist(),
          'parameters': {k.replace('model__',''):str(v) for k,v in grid.best_params_.items()}
        }
        out.append(m); fits[name]=grid.best_estimator_; probs[name]=p
    out.sort(key=lambda z:z['cv_auc'],reverse=True)
    winner=out[0]['model']
    importance=permutation_importance(fits[winner], X_test, y_test, n_repeats=4,random_state=42,scoring='roc_auc',n_jobs=1)
    top=sorted([{'feature':key,'auc_decrease':_to_float(val)} for key,val in zip(INPUTS, importance.importances_mean)],key=lambda z:z['auc_decrease'],reverse=True)
    preds = [{'case':int(i+1),'actual':int(yi),'probability_high':_to_float(pi)} for i,(yi,pi) in enumerate(zip(y_test.tolist(),probs[winner].tolist()))]
    return {
        'n_total':len(data), 'excluded_invalid':int(len(df)-len(data)),
        'n_train':len(X_train),'n_test':len(X_test),
        'high_count':int(y.sum()),'lower_count':int(len(y)-y.sum()),
        'cutoff':float(cutoff),'models':out,'best_model':winner, 'selection_basis':'Highest training-fold cross-validated ROC-AUC, not the test results.',
        'top_features':top[:10],'holdout_predictions':preds,
        'warning':'Predictive association only. A higher test ROC-AUC on one split does not prove superiority or behavioral causality. No resubmission-based test tuning.'
    }


def read_csv(text):
    try:
        df=pd.read_csv(io.StringIO(text))
    except Exception as e:
        raise ValueError(f'Could not read CSV: {e}')
    if df.empty or len(df)>100000:
        raise ValueError('CSV is empty or too large (maximum 100,000 rows).')
    return df
