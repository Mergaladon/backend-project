#!/bin/sh
set -eu
: "${DATABASE_URL:?Set DATABASE_URL in Render}"
: "${PORT:?Set PORT in Render}"
export FLASK_APP='backend:create_app("production")'
printf 'Applying database migrations for commit %s\n' "${RENDER_GIT_COMMIT:-local}"
python -m flask db upgrade
python -m flask db current
exec python -m gunicorn --bind "0.0.0.0:$PORT" --access-logfile - "$FLASK_APP"
