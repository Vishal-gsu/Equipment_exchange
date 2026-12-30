# RePair

Standalone replacement for the spare portal. The CodeIgniter application in the parent folder is unchanged.

Two processes:

```powershell
cd equip_excahnge\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

```powershell
cd equip_excahnge\frontend
npm run dev
```

Open http://127.0.0.1:3000 . The site talks to the API through the Next server, so sign-in can use an httpOnly cookie.

Sample people exist only in development. Their password is `Northshore-demo-1`. The top bar can still switch development identities. That header is refused when `APP_ENV=production`.

A person registers at `/register` with an institute name, an email, and a password, then signs in at `/login`. A new institute name opens that institute. A second public registration cannot take an institute name that is already registered unless the invite ID is present. An invite from People is optional help: it emails a Register link with the institute, name, and assigned ID filled, and the person still finishes Register. `HIERARCHY=true` keeps institute admin, nodal officer, and custodian duties. `HIERARCHY=false` lets every signed-in person list a spare and ask for one.

The API is http://127.0.0.1:8010 . Development database: `backend/equip.db`. Copy `backend/.env.example` to `backend/.env` before changing secrets.

To check the rules:

```powershell
cd equip_excahnge\backend
.\.venv\Scripts\python.exe -m pytest
```

Copy `backend/.env.example` to `backend/.env` if that file is missing. The API reads it when the process starts.

Development uses SQLite until Postgres is installed. Production refuses to start on SQLite.

Install PostgreSQL 16 from a terminal and keep port 5432:

```powershell
winget install -e --id PostgreSQL.PostgreSQL.16 --accept-package-agreements --accept-source-agreements
```

Start the server from a terminal. The Windows service name is the usual one:

```powershell
net start postgresql-x64-16
```

If the service name differs, start the data directory directly:

```powershell
& "C:\Program Files\PostgreSQL\16\bin\pg_ctl.exe" -D "C:\Program Files\PostgreSQL\16\data" start
```

In `psql`, as the `postgres` user:

```sql
CREATE USER equip WITH PASSWORD 'equip-dev';
CREATE DATABASE equip_exchange OWNER equip;
```

Then set this in `backend/.env` and start the API again. The database URL is read when the process starts. The old `backend/equip.db` file stays on disk.

```text
DATABASE_URL=postgresql+psycopg://equip:equip-dev@127.0.0.1:5432/equip_exchange
```

Leave `APP_ENV=development` and `SEED_DEMO=true` so the empty database receives the sample institutes. Tests keep their own in-memory SQLite.

A model is optional. The client speaks the chat-completions shape. The settings below are for an xAI Grok key and the grok-4.3 model. For another provider, change the URL and the model name. Start the API again. An empty key means no call is made. Name matching on Match still works.

The instructions the model receives are in `backend/app/prompts.py`. Search runs first, on the catalog (category, instrument, spare part) and on listed parts. The model only ranks those rows. Uploaded PDFs are read with a text layer, then a CPU OCR model when a page is a picture. Sign in and open Match, or `POST /api/llm/check` with `{"ping": true}`, to see whether the key answers.

```text
LLM_API_KEY=
LLM_BASE_URL=https://api.x.ai/v1
LLM_MODEL=grok-4.3
```

Production refuses to start on SQLite. Set:

```text
APP_ENV=production
SECRET_KEY=a unique secret of at least 32 characters
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/equip_exchange
SEED_DEMO=false
BOOTSTRAP_TOKEN=a long operator token
CORS_ORIGINS=https://your-public-site
TRUSTED_HOSTS=your-public-site
```

Match mail is optional. Without it, a match still shows on the profile:

```text
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_FROM=exchange@your-public-site
SMTP_USER=
SMTP_PASSWORD=
PUBLIC_BASE_URL=https://your-public-site
BASE_PATH=
NEXT_PUBLIC_BASE_PATH=
```

When the public address is inside a folder, set both path lines to that folder, for example `/spare`, set `PUBLIC_BASE_URL` to the full address including the folder, and build the site again. The reverse proxy must keep the folder in the request.

SQLite updates its tables on startup. For Postgres, run `python -m app.migrate`, or leave `AUTO_MIGRATE=true` on a single process. Put TLS in front of the site. The session cookie is marked secure only in production.
