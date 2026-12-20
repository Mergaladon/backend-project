# Authentication evidence

- Core model: User
- Auth routes: POST /register and POST /login
- Development database: sqlite:////Users/mergaladon/backend-project/instance/dev_from_env.db (/Users/mergaladon/backend-project/instance/dev_from_env.db)
- Flask app: backend:create_app('development')

## Database check

SQLite review command and SQL used by the evidence script:

    sqlite3 -readonly /Users/mergaladon/backend-project/instance/dev_from_env.db
    PRAGMA table_info("users");
    SELECT id, email, password_hash FROM "users" WHERE email = 'auth-evidence-23708e3bc7cb@example.com';

Columns: id, email, password_hash, created_at, name, role
Test row: id=12, email=auth-evidence-23708e3bc7cb@example.com
Stored hash: scrypt:32768:8:1$[salt and digest redacted]
Werkzeug verified that the stored hash matches the original test password.

## Curl results

### Correct password

    curl -sS -i --max-time 10 -X POST http://127.0.0.1:50378/login -H 'Content-Type: application/json' --data-binary @-
    stdin: {"email": "auth-evidence-23708e3bc7cb@example.com", "password": "[correct password redacted]"}
    HTTP/1.0 200 OK
    {"access_token": "[redacted]", "email": "auth-evidence-23708e3bc7cb@example.com", "id": 12}

### Wrong password

    curl -sS -i --max-time 10 -X POST http://127.0.0.1:50378/login -H 'Content-Type: application/json' --data-binary @-
    stdin: {"email": "auth-evidence-23708e3bc7cb@example.com", "password": "[wrong password redacted]"}
    HTTP/1.0 401 UNAUTHORIZED
    {"code": "invalid_credentials", "message": "Invalid email or password"}

### Unknown email

    curl -sS -i --max-time 10 -X POST http://127.0.0.1:50378/login -H 'Content-Type: application/json' --data-binary @-
    stdin: {"email": "auth-missing-d7b830307946@example.com", "password": "[unknown email redacted]"}
    HTTP/1.0 401 UNAUTHORIZED
    {"code": "invalid_credentials", "message": "Invalid email or password"}

## What the results show

The database stored a verified hash for the disposable account.
Correct password: 200. Wrong password: 401. Unknown email: 401.
The wrong-password and unknown-email responses matched.
The Git commit records the SQL and live curl evidence.
