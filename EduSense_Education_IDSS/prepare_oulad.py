"""Convert the three OFFICIAL OULAD raw CSV files to a day-28 enrolment table.

Download and extract the original OULAD dataset from the UCI repository / OU.
Expected source files: studentInfo.csv, studentRegistration.csv, studentVle.csv.
Reads the large studentVle.csv in chunks rather than loading it all into RAM.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
from pathlib import Path
import pandas as pd

KEY = ['code_module', 'code_presentation', 'id_student']
OUTPUT = ['code_module', 'code_presentation', 'id_student', 'date_registration',
          'date_unregistration', 'vle_clicks_days_0_27', 'vle_active_days_0_27', 'final_result']


def prepare_oulad(folder: Path, output: Path, chunksize: int = 200_000) -> dict:
    files = {name: folder / name for name in ('studentInfo.csv', 'studentRegistration.csv', 'studentVle.csv')}
    missing = [str(p) for p in files.values() if not p.exists()]
    if missing:
        raise FileNotFoundError('Missing official OULAD raw file(s): ' + ', '.join(missing))
    info = pd.read_csv(files['studentInfo.csv'], low_memory=False)
    reg = pd.read_csv(files['studentRegistration.csv'], low_memory=False)
    for name, df in [('studentInfo', info), ('studentRegistration', reg)]:
        if df.duplicated(KEY).any():
            raise ValueError(f'{name}.csv has duplicate enrolment identifiers.')
    required_info = set(KEY + ['final_result'])
    required_reg = set(KEY + ['date_registration', 'date_unregistration'])
    if not required_info.issubset(info) or not required_reg.issubset(reg):
        raise ValueError('studentInfo or studentRegistration has missing required columns.')
    counts: defaultdict[tuple, int] = defaultdict(int)
    days: defaultdict[tuple, set] = defaultdict(set)
    rows_seen = 0
    for chunk in pd.read_csv(files['studentVle.csv'], chunksize=chunksize,
                             usecols=KEY + ['date', 'sum_click'], low_memory=False):
        rows_seen += len(chunk)
        chunk['date'] = pd.to_numeric(chunk['date'], errors='coerce')
        chunk['sum_click'] = pd.to_numeric(chunk['sum_click'], errors='coerce')
        if (chunk['sum_click'].dropna() < 0).any():
            raise ValueError('Negative VLE clicks found; inspect the raw source.')
        chunk = chunk.loc[chunk['date'].between(0, 27) & chunk['sum_click'].gt(0)]
        if chunk.empty:
            continue
        grouped = chunk.groupby(KEY, sort=False)['sum_click'].sum()
        for index, value in grouped.items():
            counts[index] += int(value)
        day_rows = chunk[KEY + ['date']].drop_duplicates()
        for rec in day_rows.itertuples(index=False, name=None):
            days[rec[:3]].add(int(rec[3]))
        if rows_seen % 2_000_000 < chunksize:
            print(f'Read {rows_seen:,} source VLE rows...', flush=True)
    joined = info[KEY + ['final_result']].merge(
        reg[KEY + ['date_registration', 'date_unregistration']],
        on=KEY, how='left', validate='one_to_one', indicator=True,
    )
    if (joined['_merge'] != 'both').any():
        raise ValueError('Some enrolments do not have matching registration records.')
    joined = joined.drop(columns=['_merge'])
    tuples = [tuple(t) for t in joined[KEY].itertuples(index=False, name=None)]
    joined['vle_clicks_days_0_27'] = [counts.get(t, 0) for t in tuples]
    joined['vle_active_days_0_27'] = [len(days.get(t, ())) for t in tuples]
    output.parent.mkdir(parents=True, exist_ok=True)
    joined[OUTPUT].to_csv(output, index=False)
    return {'enrolments': len(joined), 'source_vle_rows': rows_seen,
            'enrolments_with_early_activity': len(counts), 'output': str(output)}


def main():
    ap = argparse.ArgumentParser(description='Prepare official OULAD files for an early-warning IDSS.')
    ap.add_argument('--input', type=Path, required=True, help='Folder containing the three raw OULAD CSV files')
    ap.add_argument('--output', type=Path, default=Path('data/oulad_first28days.csv'))
    args = ap.parse_args()
    print(prepare_oulad(args.input, args.output))

if __name__ == '__main__':
    main()
