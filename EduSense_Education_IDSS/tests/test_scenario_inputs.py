import pandas as pd
import pytest

from scenario_inputs import validate_scenarios
from train_model import FEATURES


MODULES = ['AAA', 'BBB']


def test_scenario_template_is_accepted():
    source = pd.DataFrame([{
        'code_module': 'AAA',
        'date_registration': -45,
        'vle_clicks_days_0_27': 200,
        'vle_active_days_0_27': 12,
    }])

    scenarios, ignored, excluded = validate_scenarios(source, MODULES)

    assert scenarios.columns.tolist() == FEATURES
    assert ignored == []
    assert excluded == 0


def test_prepared_oulad_file_drops_metadata_before_scoring():
    source = pd.DataFrame([
        {
            'code_module': 'AAA',
            'code_presentation': '2013J',
            'id_student': 12345,
            'date_registration': -45,
            'date_unregistration': None,
            'vle_clicks_days_0_27': 200,
            'vle_active_days_0_27': 12,
            'final_result': 'Pass',
        },
        {
            'code_module': 'BBB',
            'code_presentation': '2013J',
            'id_student': 67890,
            'date_registration': 30,
            'date_unregistration': None,
            'vle_clicks_days_0_27': 200,
            'vle_active_days_0_27': 12,
            'final_result': 'Pass',
        },
        {
            'code_module': 'BBB',
            'code_presentation': '2013J',
            'id_student': 98765,
            'date_registration': -45,
            'date_unregistration': 20,
            'vle_clicks_days_0_27': 0,
            'vle_active_days_0_27': 0,
            'final_result': 'Withdrawn',
        },
    ])

    scenarios, ignored, excluded = validate_scenarios(source, MODULES)

    assert scenarios.columns.tolist() == FEATURES
    assert scenarios.iloc[0].to_dict() == {
        'code_module': 'AAA',
        'date_registration': -45,
        'vle_clicks_days_0_27': 200,
        'vle_active_days_0_27': 12,
    }
    assert ignored == ['code_presentation', 'date_unregistration', 'final_result', 'id_student']
    assert excluded == 2


def test_raw_student_vle_file_gets_preparation_instructions():
    source = pd.DataFrame(columns=[
        'code_module', 'code_presentation', 'id_student',
        'activity_type', 'id_site', 'week_from', 'week_to',
    ])

    with pytest.raises(ValueError, match='raw studentVle activity log'):
        validate_scenarios(source, MODULES)


def test_unknown_columns_are_rejected():
    source = pd.DataFrame([{
        'code_module': 'AAA',
        'date_registration': -45,
        'vle_clicks_days_0_27': 200,
        'vle_active_days_0_27': 12,
        'learner_name': 'Not allowed',
    }])

    with pytest.raises(ValueError, match='unsupported columns'):
        validate_scenarios(source, MODULES)


def test_scenario_row_limit_accepts_prepared_cohort_size():
    source = pd.DataFrame({
        'code_module': ['AAA'] * 27_435,
        'date_registration': [-45] * 27_435,
        'vle_clicks_days_0_27': [200] * 27_435,
        'vle_active_days_0_27': [12] * 27_435,
    })

    scenarios, _, _ = validate_scenarios(source, MODULES)

    assert len(scenarios) == 27_435
