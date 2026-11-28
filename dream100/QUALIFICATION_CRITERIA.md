# DREAM 100 — qualification criteria and outreach gate

Derived strictly from PR #121 task text (IDs `7222349954`, `7224305711`,
`7224421295`, `7226642836`). No external research was performed.

A company may be marked QUALIFIED only when all of the following are recorded
with a source URL and source date:

1. Identity and country, from the company's own official site.
2. Size/capacity band from a published source (not an estimate, not a bare domain).
3. Demonstrated need matching the offer (public tender, job post, announcement,
   or official programme page).
4. Public business/partnership channel (or the literal string `غير موجود`).
5. Decision-maker only if publicly named; otherwise `غير موجود`.
6. Deduplication key and check against prior batches (`recon_icp_v1`,
   `verified_prospects.csv`, earlier DREAM comments).
7. Tailored offer/partner/institutional/startup variant mapped to the need.

Outreach gate: drafting is internal only. Sending requires an explicit
authorisation and a delivery receipt. A failed attempt (`INVALID_ARGUMENT`) is
not a send; do not retry blindly.

Current state: zero rows satisfy the criteria. See `EVIDENCE_REGISTER.md`.
