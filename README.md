This repository is for my backend project & also to eventually have a fully working "app" or log.

## Setup

1. From the cloned repository, create a virtual environment.

   ```bash
   python3 -m venv .venv
   ```

2. Activate it on macOS or Linux.

   ```bash
   source .venv/bin/activate
   ```

3. Install the project dependencies.

   ```bash
   python3 -m pip install -r requirements.txt
   ```

## Environment variables

From the project root, run `cp .env.example .env` to create your local configuration. Keep `.env` out of Git and commit `.env.example` so others can use it as a template.

- `DATABASE_URL` – tells Flask-SQLAlchemy which database to connect to. The example value, `sqlite:///dev.db`, uses a local SQLite database for development.
- `JWT_SECRET` – secret key used to sign JWT tokens. In development you can use a simple value, but in production it must be long and random.


## Database migrations

This project uses Flask-Migrate to manage database schema changes.

Once the first models are added, you will typically run:

```bash
flask db init      # only once, to set up the migrations folder
flask db migrate   # generate a migration from model changes
flask db upgrade   # apply the migration to the database

## Docker Compose

Install Docker with the Docker Compose plugin. On macOS, start Docker
Desktop. Clone this repository and run the following commands from its root.

```sh
git clone --branch unit-3-events https://github.com/Mergaladon/backend-project.git backend-project
cd backend-project
cp .env.example .env
```

Set these values in the private `.env` file. The tracked `.env.example` contains
placeholders and can be shared.

| Variable | Value |
| --- | --- |
| `POSTGRES_USER` | PostgreSQL user, such as `event_app`. |
| `POSTGRES_PASSWORD` | Database password. Use the output of `openssl rand -hex 24`. |
| `POSTGRES_DB` | Database name, such as `event_bookings`. |
| `DATABASE_URL` | The host Flask app can keep its SQLite URL (for example, `sqlite:///dev.db`). Compose sets this inside `web` to `postgresql+psycopg://USER:PASSWORD@db:5432/DBNAME` using the three Postgres settings. |
| `JWT_SECRET` | A signing secret. Generate a separate value with `openssl rand -hex 32`. |

Use letters, digits and underscores for the database name and user, and use
the generated hexadecimal password as-is so the connection URL needs no
escaping. Keep the database credentials the same when reusing an initialized volume.

If port 5050 is already in use, run `export COMPOSE_WEB_PORT=5051` before starting Compose.

```sh
docker compose up -d --build
docker compose ps
docker compose exec web flask db upgrade
curl -fsS http://localhost:${COMPOSE_WEB_PORT:-5050}/health
```

### Verify registration, login, and an event

Run these commands in the same shell with Python 3 available. The example
generates credentials for a disposable test account.

```sh
base=http://localhost:${COMPOSE_WEB_PORT:-5050}
email="compose-$(date +%s)@example.test"
password=$(openssl rand -hex 16)
credentials=$(printf '{"email":"%s","password":"%s"}' "$email" "$password")

curl -fsS -X POST "$base/register" -H 'Content-Type: application/json' -d "$credentials"
TOKEN=$(
  curl -fsS -X POST "$base/login" -H 'Content-Type: application/json' -d "$credentials" |
    python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])'
)
event=$(
  curl -fsS -X POST "$base/events" -H 'Content-Type: application/json' \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"title":"Compose smoke test","starts_at":"2027-06-01T18:00:00Z","location":"Westminster"}'
)
printf '%s\n' "$event"
EVENT_ID=$(printf '%s' "$event" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
curl -fsS "$base/events/$EVENT_ID" -H "Authorization: Bearer $TOKEN"
```

### Shut down and restart

```sh
docker compose down
docker compose up -d
```

The `db_data` named volume retains PostgreSQL data across this shutdown. Keep
the volume and the same database settings. Once the API is reachable, repeat
the same GET and confirm it returns the same event ID and fields. If the JWT
expired, log in with the same account and use the new token.

### Live API behavior

Live base URL: https://mergaladon-event-bookings-api.onrender.com

- \`GET /health\` returns \`200\` with \`{"status":"ok"}\`.
- \`POST /register\` accepts email and password and returns \`201\`.
- \`POST /login\` returns \`200\` with a JWT in \`access_token\`.
- \`POST /events\` requires \`Authorization: Bearer <token>\` and returns \`201\`.
- For an existing event owned by another user, \`GET /events/<id>\` returns
  \`403\` with code \`forbidden\` and message \`You do not own this event\`.
  The response contains no event data.
