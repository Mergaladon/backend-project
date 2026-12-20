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
