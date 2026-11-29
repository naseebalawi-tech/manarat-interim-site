# ARIA review notes — CPI-v0.1 local bundle

- Review branch: `preview/aria-radar-cpi-v0-1-20261129` (unlisted, **not access-controlled**; anyone with the link can read it).
- Unlisted index: https://htmlpreview.github.io/?https://github.com/naseebalawi-tech/manarat-interim-site/blob/preview/aria-radar-cpi-v0-1-20261129/previews/aria-radar-cpi-v0-1-20261129/PREVIEW_INDEX.html
- ZIP download: https://raw.githubusercontent.com/naseebalawi-tech/manarat-interim-site/preview/aria-radar-cpi-v0-1-20261129/previews/aria-radar-cpi-v0-1-20261129/CPI_V6_REVIEW_BUNDLE_20261129.zip
- This is a **local engine review package**, not a live radar, not a hosted service and not permission to contact any company.
- Tests shipped: 8 existing radar tests + 26 new CPI tests = 34. Expected result: 34/34 OK.
- Expected scored rows: 5 synthetic rows; `rows_with_contact_permission: 0`.
- Ledger before this review-bundle change: `145773153bfb225e5b805ae8b5ced51097522b16462be3273b769797d8f9fae0`.
- Backup before this change: `backups/RADAR_CPI_REVIEW_BUNDLE_PRE_20261129T113801Z/MANIFEST.json` SHA-256 `96928c4bfbbc64cffa11ef2683961a5c09893c0a74b95d5a11d780237a08a5f3`.
- Rollback: delete the review branch ref; restore `ROOTFIX_V1_CHANGE_LEDGER.md` from that backup; remove this additive folder.
- Live `offers.html` stays `c18fc1c712dc9383ac29f9d26051ca6b3e2cdcb593dddc30ee13b32a5651a0c0`; engineering `main` stays `03b3dc1fb8e63abf3200a7d44db32969b9cd9ec8`.
- No client contact, no email send, no Ads/DNS/mail/billing/provider mutation, no spend.
