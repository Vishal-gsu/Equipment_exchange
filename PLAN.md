# Plan — Equipment Exchange

This folder is the new product. It is no longer a page inside the I-STEM portal. The spare rules already built are the starting behaviour. AI help, accounts, and Postgres come after this base is trusted.

The old CodeIgniter spare app stays where it is. Nothing in this folder changes it.

## What already works

The same hierarchy:

- Institute admin (`IN`) names nodal officers and custodians, and can do every working action.
- A nodal officer names and removes custodians only. A nodal officer cannot name or remove a nodal officer.
- A custodian lists equipment and asks for spares. Those actions wait inside their own institute first.
- A person with no duty sees only the explanation. There is no researcher role and no national spare admin.

Listing:

- An institute admin or nodal officer who creates a listing puts it in the directory immediately.
- A custodian’s listing stays as a draft until an admin or nodal officer clicks “List in directory”.
- Removing a listing takes it out of the directory. “List again” puts it back.
- The serial number is unique inside one institute.

Directory and requests:

- The directory shows other institutes only. It never shows the serial number or the PDF.
- A request names one spare and one of your own listed instruments.
- The same part cannot be asked again while it is still waiting.
- A custodian’s request waits for their own institute (`institute`). An admin or nodal request goes straight to the other institute (`requested`).
- The home institute can send it on, or refuse it. A home refusal never appears at the other institute.
- The owning institute accepts or refuses only after the request has been sent.
- After acceptance, the asker sees the donor nodal officers’ name, email, and phone. If there is no nodal officer, they see the person who accepted.
- The owning institute sees the asker’s contact only after acceptance.
- A match does not certify fit or safety. There is no gate pass.

Needing a part:

- Buy spares records the instrument as private. It is not a directory listing and it is not a draft waiting to be published. The serial stays at that institute.
- The need names one part. Other institutes can see the instrument name, manufacturer, model, part, and institute name. They do not see the serial, the PDF, or a phone number.
- If a listed part already matches, it is shown at once. Nothing is requested until the person chooses that listing. The instrument that needs the part may be private.
- Notify me keeps the need open and writes a mail notice when a later listing matches. Without `SMTP_HOST` and `SMTP_FROM`, the notice stays on the profile and the listing still saves.

Offering a part:

- Sell spares uses the listing form. Each part can be marked offered. Only an offered part on a listed instrument is matched.
- A custodian’s listing still waits as a draft. A draft does not match and does not send mail. The match runs when the listing becomes visible: create, list in directory, or list again.
- The match is the same catalog instrument and the same catalog part. Brand and model stay on the listing so a person can judge it. The result is tagged `exact`. A suggestion, when a model key is set and nothing matched, is tagged `suggested` and does not create a request.

People:

- The signed-in person is not shown in their own people list.
- Duties are rows, not a guess from the URL.

Every sensitive change writes an audit row.

## Accounts

An institute is opened with the operator bootstrap token. The person named there is the institute admin. That admin invites everyone else and names their duties. There is no public registration. Sign-in is an email and password, kept in an httpOnly session cookie. The development identity header works only when `APP_ENV` is not production.

Sample people and their shared password exist only in development.

## What is deliberately not here yet

- A model call on every keystroke. `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` speak the chat-completions shape. The key is used once for an unknown instrument, and once for a suggestion when nothing matched. An empty key means no call.
- Postgres on this machine until it is installed. The driver is ready. Set `DATABASE_URL` to a `postgresql+psycopg` URL and restart the API. Development stays on SQLite until then. Production refuses SQLite. Do not point this at the portal’s MySQL.
- Email delivery for invites. Version 0 shows the invite link once, to the institute admin.
- Return after a donor has accepted, quantity lots, and which fields are visible nationally. Those were left open on the spare project and stay open here.
- Photographs and PDFs can be stored, and the same visibility rules apply, but there is no gate-pass document.

## Development identities

Fictional. Not production people.

| Person | Institute | Duty |
| --- | --- | --- |
| Meera Shah | Northshore Research Institute | Institute admin |
| Arun Rao | Northshore Research Institute | Nodal officer |
| Lata Iyer | Northshore Research Institute | Custodian |
| Riya Sen | Northshore Research Institute | None |
| Kabir Das | Southridge Technical Institute | Institute admin |
| Nisha Paul | Southridge Technical Institute | Nodal officer |
| Dev Menon | Southridge Technical Institute | Custodian |

Northshore has a listed Raman spectrometer. Southridge has a listed microscope. Lata also has a draft UV-Vis that is not in the directory.

Development sign-in, on the sign-in page only, also offers IIT Delhi, IIT Bombay, and IIT Madras. Each has an institute admin, a nodal officer, and a custodian, and one listed instrument. Those routes answer 404 in production.

## Interface

The public entry is the landing page at `/`. Sign-in is a separate page at `/login`. After sign-in, `/home` is the directory of instruments other institutes have listed, with Buy spares and Sell spares at the top. Profile holds this institute’s instruments, open parts, match notices, requests, approvals, and people.

Colours, neumorphism, and components are specified in `DESIGN.md`. Interface work follows that file.

## Where to talk next

1. Where AI is allowed to help (reading a nameplate, suggesting a part name) and where a person must still decide.
2. The moment SQLite is retired for everyday development.
3. Whether an invite should be emailed instead of handed over.
4. Return after a donor has accepted, quantity lots, and which fields are visible nationally.
