# Architecture and production-readiness gaps

The original assignment describes a **conceptual EDU-SUPPORT IDSS**. This working prototype implements a limited portion to demonstrate the process with fictional data. It is **not a production university platform**.

## Implemented pathway

```text
Fictional student data → validated indicator snapshot → synthetic logistic model
   → score + ranked model contributors → educational support suggestions
   → human adviser approval → recorded follow-up + audit event
```

## Not implemented / not validated

1. **Real SIS / LMS integration**: current data are fake and manually editable; no scheduled official feeds or data provenance attestation.
2. **Real outcome labels and meaningful prediction**: synthetic pseudo-labels have no measured relationship to real student dropout or failure. No published accuracy/calibration/fairness claims apply here.
3. **Model validation**: no cohort holdout, probability calibration, drift monitoring, uncertainty interval, feature leakage audit, or subgroup false-negative comparison.
4. **Educational intervention impact**: no student consent or review, service-capacity integration, randomized rollout, qualitative feedback, or measured student outcomes.
5. **Institutional governance**: no formal university policy approval, ethics review, data-protection assessment, retention schedule, complaints process, model oversight board, or suspension workflow.
6. **Production security**: public demo password; no campus SSO, MFA, enterprise secrets vault, field encryption, sophisticated authorization, security audit, central log retention, intrusion detection or user provisioning.
7. **Student self-service / rights portal**: students cannot see what data are used, request correction, or contest assessment within this prototype.
8. **Real institutional data minimization**: a production rollout must define a schema, lawful basis, and approved feature set before collecting any data.

**Do not run this app as a production IDSS or expose it on the public internet.** Replace demo authentication and synthetic model, validate the entire decision pathway, and obtain institutional governance approval first.
