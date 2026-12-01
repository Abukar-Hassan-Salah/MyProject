"""Validation and feature-only extraction for anonymous batch scenarios."""
from __future__ import annotations

import pandas as pd

from train_model import FEATURES

OULAD_METADATA_COLUMNS = {
    'code_presentation',
    'date_unregistration',
    'final_result',
    'id_student',
}
RAW_VLE_COLUMNS = {'activity_type', 'id_site', 'week_from', 'week_to'}
MAX_SCENARIO_ROWS = 50_000


def validate_scenarios(
    df: pd.DataFrame, modules: list[str]
) -> tuple[pd.DataFrame, list[str], int]:
    df = df.copy()
    df.columns = [str(column).strip().lstrip('\ufeff') for column in df.columns]
    if len(set(df.columns)) != len(df.columns):
        raise ValueError('CSV contains duplicate column names.')

    columns = set(df.columns)
    if RAW_VLE_COLUMNS.issubset(columns):
        raise ValueError(
            'This is a raw studentVle activity log, not a batch scoring file. '
            'Prepare it together with studentInfo.csv and studentRegistration.csv '
            'using prepare_oulad.py first, then upload data/oulad_first28days.csv.'
        )

    missing = set(FEATURES) - columns
    unexpected = columns - set(FEATURES) - OULAD_METADATA_COLUMNS
    if missing or unexpected:
        raise ValueError(
            'Upload either the four-column scenario template or a prepared OULAD '
            'day-28 file. The OULAD file must contain the four model features; '
            f'Missing: {sorted(missing)}; unsupported columns: {sorted(unexpected)}.'
        )
    if df.empty or len(df) > MAX_SCENARIO_ROWS:
        raise ValueError(
            f'Batch CSV must contain between 1 and {MAX_SCENARIO_ROWS:,} rows.'
        )

    excluded_rows = 0
    required_oulad_metadata = {
        'code_presentation', 'date_unregistration', 'final_result', 'id_student'
    }
    if required_oulad_metadata.issubset(columns):
        registration = pd.to_numeric(df['date_registration'], errors='coerce')
        unregistration = pd.to_numeric(df['date_unregistration'], errors='coerce')
        outcome = df['final_result']
        eligible = (
            registration.notna()
            & registration.le(27)
            & (unregistration.isna() | unregistration.gt(27))
            & (~outcome.eq('Withdrawn') | unregistration.notna())
            & outcome.isin(['Pass', 'Distinction', 'Fail', 'Withdrawn'])
        )
        excluded_rows = int((~eligible).sum())
        df = df.loc[eligible].copy()
        if df.empty:
            raise ValueError(
                'The prepared OULAD file has no records eligible at the end of day 27.'
            )

    data = df[FEATURES].copy()
    data['code_module'] = data['code_module'].astype(str).str.strip()
    if data['code_module'].eq('').any():
        raise ValueError('Course module codes cannot be blank.')
    unknown = set(data.code_module.unique()) - set(modules)
    if unknown:
        raise ValueError('Unknown module(s): ' + ', '.join(sorted(unknown)))

    for col in FEATURES[1:]:
        data[col] = pd.to_numeric(data[col], errors='coerce')
        if data[col].isna().any():
            raise ValueError(f'Invalid or missing numeric input in {col}.')

    clicks = data.vle_clicks_days_0_27
    days = data.vle_active_days_0_27
    registration = data.date_registration
    if ((registration < -500) | (registration > 27) | (clicks < 0) |
        (clicks > 1_000_000) | (days < 0) | (days > 28) |
        (days != days.round()) | (clicks != clicks.round()) |
        ((days == 0) & (clicks > 0)) | ((days > 0) & (clicks == 0)) |
        (clicks < days)).any():
        raise ValueError('One or more scenario rows have impossible day-28 values.')

    ignored_metadata = sorted(columns - set(FEATURES))
    return data, ignored_metadata, excluded_rows
