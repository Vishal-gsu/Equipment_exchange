# Setup

This is version 0.1 of RePair. Two processes run: the API in `backend` and the site in `frontend`. A person registers at `/register` with an institute name, an email, and a password. A new institute name opens that institute. An invite from People is optional: it emails a Register link that prefills the institute, name, and assigned ID. The person still finishes Register. Sign-in is at `/login`.

Copy `backend/.env.example` to `backend/.env` on the server. Do not send a filled `.env` with this package. The API reads that file when the process starts.

## Production

Production refuses to start on SQLite. Use Postgres, and put TLS in front of the site. The sign-in cookie is only sent over HTTPS.

Create the database, then set `backend/.env`:

```text
APP_ENV=production
SECRET_KEY=a unique secret of at least 32 characters
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/YOUR_DB
SEED_DEMO=false
AUTO_MIGRATE=true
BOOTSTRAP_TOKEN=a long private token
CORS_ORIGINS=https://your-public-site
TRUSTED_HOSTS=your-public-site
TRUST_PROXY=true
PUBLIC_BASE_URL=https://your-public-site
```

`SEED_DEMO=false` keeps the sample institutes out. Leave the model key empty unless you want name ranking. Match still works by catalog name without it.

```text
LLM_API_KEY=
LLM_BASE_URL=https://api.x.ai/v1
LLM_MODEL=grok-4.3
```

Match email is optional. Without SMTP, a match still shows in the app.

```text
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_FROM=exchange@your-public-site
SMTP_USER=
SMTP_PASSWORD=
```

From `backend`, with a virtualenv created on that machine:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

The first start creates the tables when `AUTO_MIGRATE=true`.

When the public address is `https://your-public-site/spare/`, set this in `backend/.env` before the site is built:

```text
BASE_PATH=/spare
NEXT_PUBLIC_BASE_PATH=/spare
PUBLIC_BASE_URL=https://your-public-site/spare
```

Leave both path lines empty when the site is at the domain root. The reverse proxy must keep `/spare` in the request and must pass both `/spare` and `/spare/` through to the site. Do not strip the folder, and do not point `API_PROXY_TARGET` at the public site. A proxy that sends `/spare/login` to `/login`, while the site also sends the browser back into `/spare`, is what produces “too many redirects”.

From `frontend`:

```powershell
npm install
$env:API_PROXY_TARGET = "http://127.0.0.1:8010"
npm run build
npm run start
```

`npm run start` serves the built site on port 3000. Open `https://your-public-site/spare/register` when the folder is `/spare`, or `https://your-public-site/register` when it is not. After that, people sign in at `/spare/login` or `/login`. Set `HIERARCHY=true` if an institute admin must name duties before people can use the exchange. Set `HIERARCHY=false` if a registered person can move around at once. The institute admin opens Profile, then Figures, for listing, spare-ask, and request counts.

## Local development

Development can use SQLite or Postgres. With `APP_ENV=development` and `SEED_DEMO=true`, an empty database receives sample institutes. Their password is `Northshore-demo-1`. Those people are not created in production.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:3000 . The site proxies `/api` to http://127.0.0.1:8010 .

To check the rules:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```
