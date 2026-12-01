from pathlib import Path
import json
import pandas as pd
import pytest
from generate_demo_data import make_demo_data
from train_model import FEATURES, LEAKAGE_COLUMNS, load_eligible, split_sets, train, metrics


def test_no_future_leakage():
    assert LEAKAGE_COLUMNS.isdisjoint(FEATURES)
    assert 'id_student' not in FEATURES


def test_demo_generator_repeatable():
    first = make_demo_data(400)
    second = make_demo_data(400)
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 400
    assert '2014J' in first.code_presentation.unique()


def test_eligibility_excludes_early_withdrawal(tmp_path):
    rows = [
        {'code_module':'AAA','code_presentation':'2013J','id_student':1,
         'date_registration':-10, 'date_unregistration':None,
         'vle_clicks_days_0_27':10,'vle_active_days_0_27':2,'final_result':'Pass'},
        {'code_module':'AAA','code_presentation':'2013J','id_student':2,
         'date_registration':-20,'date_unregistration':15,
         'vle_clicks_days_0_27':0,'vle_active_days_0_27':0,'final_result':'Withdrawn'},
        {'code_module':'AAA','code_presentation':'2013J','id_student':3,
         'date_registration':-20,'date_unregistration':41,
         'vle_clicks_days_0_27':5,'vle_active_days_0_27':2,'final_result':'Withdrawn'},
        {'code_module':'AAA','code_presentation':'2013J','id_student':4,
         'date_registration':35,'date_unregistration':None,
         'vle_clicks_days_0_27':0,'vle_active_days_0_27':0,'final_result':'Pass'},
    ]
    path=tmp_path/'cohort.csv'
    pd.DataFrame(rows).to_csv(path,index=False)
    data,details=load_eligible(path)
    assert set(data.id_student)=={1,3}
    assert data.set_index('id_student').loc[3,'risk']==1
    assert details['excluded_rows']==2


def test_duplicate_enrolment_fails(tmp_path):
    df=make_demo_data(400)
    df.iloc[1, df.columns.get_loc('id_student')] = df.iloc[0]['id_student']
    df.iloc[1, df.columns.get_loc('code_module')] = df.iloc[0]['code_module']
    df.iloc[1, df.columns.get_loc('code_presentation')] = df.iloc[0]['code_presentation']
    p=tmp_path/'duplicate.csv'; df.to_csv(p,index=False)
    with pytest.raises(ValueError, match='Duplicated'):
        load_eligible(p)


def test_unrealistic_activity_rejected(tmp_path):
    df=make_demo_data(400)
    df.loc[0,'vle_active_days_0_27']=29
    p=tmp_path/'bad.csv';df.to_csv(p,index=False)
    with pytest.raises(ValueError,match='Impossible'):
        load_eligible(p)


def test_splits_do_not_share_students(tmp_path):
    p=tmp_path/'demo.csv';make_demo_data(900).to_csv(p,index=False)
    eligible,_=load_eligible(p)
    training,fit,val,test,kind=split_sets(eligible)
    assert set(training.id_student).isdisjoint(test.id_student)
    assert set(fit.id_student).isdisjoint(val.id_student)
    assert '2014J' in kind


def test_small_training_end_to_end(tmp_path):
    dataset=tmp_path/'fake.csv';make_demo_data(600).to_csv(dataset,index=False)
    out=tmp_path/'output'
    results=train(dataset,out,'demo')
    assert (out/'risk_model.joblib').exists()
    assert (out/'results.json').exists()
    assert (out/'anonymous_preview.csv').exists()
    assert results['synthetic_demo'] is True
    assert results['holdout']['n']>50
    assert 0 <= results['holdout']['roc_auc'] <= 1
    assert set(results['validation']) == {'logistic','random_forest'}
    assert json.loads((out/'results.json').read_text())['data_source']=='demo'


def test_metric_counts():
    m=metrics([0,0,1,1],[.1,.6,.8,.4],threshold=.5)
    assert m['confusion']=={'TN':1,'FP':1,'FN':1,'TP':1}
