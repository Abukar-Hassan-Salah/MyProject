"""Generate unmistakably synthetic examples for interface functionality tests.
Do not interpret these data as actual participants or empirical results.
"""
from pathlib import Path
from datetime import date, timedelta
import csv
import numpy as np
import pandas as pd
from research_core import ITEMS, AGE_GROUPS, OCCUPATIONS, GOALS, CAT, NUM, INPUTS

rng = np.random.default_rng(20261028)
root=Path(__file__).resolve().parent/'examples'
root.mkdir(parents=True,exist_ok=True)
base=[]; actions=[]; combined=[]
for i in range(280):
    pid=f'DEMO{i+1:04d}'
    latent=float(rng.normal())
    vals={}
    for key in ITEMS:
        slope=-0.6 if key.startswith('PC') else 0.62
        vals[key]=int(np.clip(np.rint(3.0+slope*latent+rng.normal(scale=0.9)),1,5))
    bg={'age_group':str(rng.choice(AGE_GROUPS[:5])),
        'occupation':str(rng.choice(OCCUPATIONS)),
        'goal_domain':str(rng.choice(GOALS)),
        'workload':int(rng.integers(1,6))}
    # Synthetic target generated from an artificial probability model + noise.
    score=0.75 + 0.115*np.tanh(latent) - 0.025*(bg['workload']-3) + rng.normal(0,0.055)
    p=float(np.clip(score,.17,.97))
    completed=0;planned=20
    start=date.today()-timedelta(days=75+i%10)
    for j in range(planned):
        day=1+(j*27//(planned-1))
        yes=bool(rng.random()<p)
        completed+=int(yes)
        due=start+timedelta(days=day)
        planned_date=due-timedelta(days=2)
        actions.append({'participant_id':pid,'due_date':due.isoformat(), 'planned_at':planned_date.isoformat(),
                        'completed':'Y' if yes else 'N','action_text':f'Example goal action {j+1}',
                        'note':''})
    base.append({'participant_id':pid,'enrolled_at':start.isoformat(),**bg,**vals})
    combined.append({'participant_id':pid,'enrolled_at':start.isoformat(),**bg,**vals,
                     'planned_actions':planned,'completed_actions':completed,
                     'consistency_ratio':round(completed/planned,5)})

pd.DataFrame(base).to_csv(root/'DEMO_questionnaires.csv', index=False)
pd.DataFrame(actions).to_csv(root/'DEMO_tracking.csv', index=False)
pd.DataFrame(combined).to_csv(root/'DEMO_combined_training_data.csv',index=False)
print('Generated',len(base),'DEMONSTRATION participants; DO NOT report as real research.')
