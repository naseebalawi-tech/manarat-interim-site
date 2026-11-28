# USER_GUIDE.md — LogicDrum Connect local concept demo

## Open the demo

1. Open `index.html` in a modern browser. No installation, internet connection or account is needed.
2. The page opens in English. Use the **English / العربية** buttons in the top bar to switch language.
3. Arabic switches the page to right-to-left (`dir="rtl"`); English returns it to left-to-right (`dir="ltr"`).

## Try the mock connection

Use sample data only, for example:

- Display name: `Demo User`
- Workspace label: `demo-workspace`
- Demo email: `demo@example.com`
- Tick the acknowledgement box, then select **Connect to simulation** / **الاتصال بالمحاكاة**.

A result panel appears with:

- a deterministic local session ID beginning `LD-LOCAL-`;
- the workspace label you entered;
- a masked email address;
- the status `Connected to local simulation only` / `متصل بالمحاكاة المحلية فقط`.

No account is created and nothing is transmitted.

## Validation rules

| Field | Rule |
|---|---|
| Display name | 2–60 characters after trimming; no `<` or `>` |
| Workspace label | 3–64 characters; starts with a letter or digit; then letters, digits, dot, underscore or hyphen |
| Demo email | 6–120 characters; `name@domain.tld` shape with a 2+ letter suffix |
| Acknowledgement | Must be checked before the mock connection succeeds |

Inline messages appear under each field in the active language.

## Privacy

The page states: “Privacy notice: This is a local demo. Nothing is sent, stored on a server, or shared. Use sample data only. Do not enter real credentials, customer data, or production URLs.”

Values remain in browser memory until refresh. The displayed session ID is generated locally from the sample workspace and email. Do not enter real credentials, customer records or production addresses.

## Limitations

- This is a concept demo, not a live service. There is no messaging, calling, file storage, search, notification, admin backend or persistent database.
- Branding is text and colour only; no official logo asset is included or claimed.
- Licence entries are task-text claims, not verified audits. See `LICENCES.md`.
- Commercial readiness is **NOT READY**. See `STATUS.md`.

## Run the local checks

From this directory:

```powershell
python -m unittest discover -s tests -v
```

The suite is JS-free: it reads the static files and the shared JSON-shaped rule object in `app.js`, then exercises the same rules with Python `re.fullmatch`.
