"""Create clearly SYNTHETIC, reproducible student activity data for a local demo.

These records are fictional. They are not OULAD observations, university records,
or a valid estimate of deployment performance.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd


def make_demo_data(n: int = 2400, seed: int = 2026) -> pd.DataFrame:
    if n < 300:
        raise ValueError('Create at least 300 synthetic records for a stable teaching demo.')
    rng = np.random.default_rng(seed)
    modules = rng.choice(list('ABCDEFG'), size=n, replace=True)
    modules = np.array([f'{x}{x}{x}' for x in modules])
    presentations = rng.choice(['2013J', '2014B', '2014J'], n, p=[0.33, 0.29, 0.38])
    registration = rng.integers(-120, 24, size=n)
    active_days = np.clip(rng.poisson(9, size=n) + rng.integers(-3, 4, size=n), 0, 28)
    rate = rng.gamma(shape=2.7, scale=9.0, size=n)
    clicks = np.where(active_days > 0, np.maximum(active_days, (active_days * rate).astype(int)), 0)
    logit = (-0.65 + 0.025 * np.maximum(registration + 20, 0) - 0.11 * active_days
             - 0.0022 * np.minimum(clicks, 900) + np.where(modules == 'DDD', 0.35, 0)
             + rng.normal(0, 0.8, n))
    risk_prob = 1 / (1 + np.exp(-logit))
    risk = rng.binomial(1, risk_prob)
    final_result = np.where(risk == 1,
                            np.where(rng.random(n) < 0.60, 'Fail', 'Withdrawn'),
                            np.where(rng.random(n) < 0.18, 'Distinction', 'Pass'))
    unreg = np.full(n, np.nan)
    withdrawn = final_result == 'Withdrawn'
    unreg[withdrawn] = rng.integers(28, 240, size=int(withdrawn.sum()))
    # A small number leave earlier and are excluded by the day-28 eligibility rule.
    early_idx = rng.choice(np.where(withdrawn)[0], size=max(3, int(withdrawn.sum() * .045)), replace=False)
    unreg[early_idx] = rng.integers(1, 28, size=len(early_idx))
    # Unique fictitious enrolment identifiers, never real student identities.
    df = pd.DataFrame({
        'code_module': modules,
        'code_presentation': presentations,
        'id_student': np.arange(100_001, 100_001 + n),
        'date_registration': registration,
        'date_unregistration': unreg,
        'vle_clicks_days_0_27': clicks,
        'vle_active_days_0_27': active_days,
        'final_result': final_result,
    })
    return df


def main():
    ap = argparse.ArgumentParser(description='Generate fictional educational IDSS records.')
    ap.add_argument('--output', type=Path, default=Path('data/demo_students.csv'))
    ap.add_argument('--rows', type=int, default=2400)
    args = ap.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame = make_demo_data(args.rows)
    frame.to_csv(args.output, index=False)
    print(f'Created {len(frame):,} SYNTHETIC rows at {args.output}.')

if __name__ == '__main__':
    main()
