# EDU-SUPPORT — Implementation diagram

```mermaid
flowchart TD
    A[Advisor enters fictional academic indicators] --> B[FastAPI validation]
    B --> C[(SQLAlchemy / SQLite or SQL Server)]
    B --> D[Synthetic logistic regression]
    D --> E[Risk band and model explanations]
    B --> F[Human-approved recommendation rules]
    E --> G[Student case page]
    F --> G
    G --> H{Human advisor approves an action?}
    H -- Yes --> I[Record supportive intervention]
    I --> J[Schedule and complete follow-up]
    J --> K[(Audit event)]
    H -- No --> L[Offer routine support / request data correction]
```

## Portable relational entities

- `users` — local demo identities, PBKDF2 password hashes and roles.
- `students` — fictional student identity and programme.
- `metric_snapshots` — timestamped indicators, including unknown values.
- `risk_assessments` — each snapshot's model version, probability, band, explanatory JSON and suggested supports.
- `interventions` — adviser-approved actions, follow-up dates, completion status.
- `audit_events` — security/record-management event history.

Each assessment is linked to the exact snapshot used to produce it. This preserves historical interpretability when later observations change. No real SIS or LMS integration is present; values are manually entered for the demo.
