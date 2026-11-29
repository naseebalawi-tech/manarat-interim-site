# Corporate Pain Index — local digest (CPI-v0.1)

- Mode: `LOCAL_SYNTHETIC_SEED_ONLY`
- Status: **internal proposed index, not globally validated**
- Live connector: **NOT PRESENT**; outreach: **NOT SENT**
- Verification: Every row is UNVERIFIED. No web fetch, receipt, connector, outreach or send exists in this local environment.
- Receipts: Seed URLs and content_sha256 values are synthetic placeholders; no URL was fetched and no receipt was produced in this environment.
- Trends: Google Trends is relative search interest (0-100), not pain severity; it maps only to complaint_frequency.
- Gate: CPI>=80 AND confidence=high => HIGH_PRIORITY_REVIEW_ONLY; CPI>=80 with any other confidence => mandatory MONITOR_VERIFY downgrade; 60-79 => QUALIFY_FURTHER; 40-59 => MONITOR; <40 => LOW_PRIORITY; non-saleable problem => NO_FIT. Score never grants contact permission.

## Summary

- Seed signals: 20
- Scored opportunities: 5
- Classifications: HIGH_PRIORITY_REVIEW_ONLY 1 · LOW_PRIORITY 1 · MONITOR_VERIFY 1 · NO_FIT 1 · QUALIFY_FURTHER 1
- Confidence: high 3 · low 2
- Rows with contact permission: 0

## Rows (ordered by CPI desc, then entity/problem)

| entity | problem | solution | CPI | pain /45 | impact /30 | readiness /25 | confidence | classification | no_contact |
|---|---|---|---:|---:|---:|---:|---|---|---|
| synth-downgrade-case | AFTER_HOURS_ENQUIRY | front_desk | 83.13 | 37.41 | 24.94 | 20.78 | low | MONITOR_VERIFY | true |
| synth-example-co | AFTER_HOURS_ENQUIRY | front_desk | 80.54 | 34.2 | 26.78 | 19.56 | high | HIGH_PRIORITY_REVIEW_ONLY | true |
| synth-sample-retail | RECON_EXCEPTIONS | recon | 62.37 | 34.2 | 8.61 | 19.56 | high | QUALIFY_FURTHER | true |
| synth-hotel-deliverability | DELIVERABILITY | diagnostic_only | 25.62 | 25.62 | 0.0 | 0.0 | high | NO_FIT | true |
| synth-demo-clinic | DUPLICATE_BOOKING | front_desk | 2.56 | 2.56 | 0.0 | 0.0 | low | LOW_PRIORITY | true |

A score is not permission. Every row stays UNVERIFIED with `contact_authorization=NOT_GRANTED`; only an explicit owner decision after human review may open a conversation.
