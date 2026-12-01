# MODEL CARD — Educational Student Support IDSS

## Status and intended use

Local **educational research demonstrator only**. Do not deploy or use its
scores for decisions about identified students. It has not completed a privacy
impact assessment, consent review, access control implementation, prospective
validation, fairness audit, or institutional governance review.

## Organization and research context

The Open University (UK), using the anonymized Open University Learning
Analytics Dataset (OULAD). The research prototype and its code are independent
of The Open University; the software is **not** an official university product.

## Input features (end of day 27)

1. `code_module` — anonymized course module code.
2. `date_registration` — date relative to module start.
3. `vle_clicks_days_0_27` — total clicks during course days 0–27.
4. `vle_active_days_0_27` — number of distinct days with positive VLE clicks.

The target label uses *later observed* final outcomes:
`Fail` / `Withdrawn` = 1; `Pass` / `Distinction` = 0. Students who
withdrew on or before day 27 and late registrants are excluded. The
model does **not** have future outcome, withdrawal date, or student ID as an
input. Labels only support retrospective model fitting/evaluation.

## Data and validation design

- Training data is selected explicitly: synthetic local sample generated with
  a fixed seed, official OULAD, or a custom dataset. The dashboard and results
  report identify the model's declared source.
- Official OULAD raw source can be prepared from its anonymized
  `studentInfo.csv`, `studentRegistration.csv`, and `studentVle.csv` files.
- Logistic Regression and Random Forest are compared using average precision
  on an independent validation set.
- A `2014J` module-presentation cohort is held out if available.
- Students that appear in test are excluded from the training group.
- F1 classification threshold and broad support tiers are selected from
  **validation data only**, never holdout data.
- Model accuracy/recall on synthetic data has no claim to external validity.

## Outputs

- Model's numerical outcome-association score (NOT calibrated risk for an individual)
- Illustrative support tier: Routine / Review / Priority
- Human-review guidance and fictional support actions
- Audit-friendly evaluation JSON with source hash and split metadata

## Risks and limitations

Correlation is not causation. Click activity can reflect access constraints,
disability, alternative learning strategies, or circumstances not measured here.
A model using only four inputs may misrepresent students. Module subgroup
statistics are not a fairness audit. No auto-triggering interventions,
academic sanctions, or student exclusion are authorized.

## Appropriate real-world development next steps

Data protection and consent assessment; university ethics and stakeholder
review; secure identities and roles; data minimization; drift and fairness
monitoring; validation in future cohorts; independent calibration;
opt-in educator review; students' contestability; intervention effectiveness
measurement; documented incident response and safe model retirement.

## References

Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning
Analytics dataset. *Scientific Data, 4*, 170171.
https://doi.org/10.1038/sdata.2017.171
