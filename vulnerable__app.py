# vulnerable_app.py
# PURPOSE: Intentionally vulnerable demo app for DevSecOps CI/CD pipeline project.
# Every flaw below is deliberate — each one is caught by a different scan tool.
# DO NOT deploy this anywhere real.

import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)

# -------------------------------------------------------------------------
# FLAW 1: Hardcoded secret (caught by Gitleaks)
# Real apps should load secrets from environment variables or a vault.
# -------------------------------------------------------------------------
SECRET_API_KEY = "sk-prod-xK9mN2pQ8rL5vW3jY7tB4hD6"
DB_PASSWORD = "super_secret_password_123"


def get_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER, username TEXT, password TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'admin', 'adminpass')")
    conn.execute("INSERT INTO users VALUES (2, 'alice', 'alicepass')")
    conn.commit()
    return conn


# -------------------------------------------------------------------------
# FLAW 2: SQL Injection (caught by Semgrep)
# User input is directly concatenated into the SQL query.
# An attacker can send: username=' OR '1'='1 to bypass authentication.
# Fix: use parameterised queries -> cursor.execute("... WHERE username=?", (username,))
# -------------------------------------------------------------------------
@app.route("/login")
def login():
    username = request.args.get("username", "")
    password = request.args.get("password", "")

    conn = get_db()
    query = "SELECT * FROM users WHERE username='" + username + "' AND password='" + password + "'"
    cursor = conn.execute(query)
    user = cursor.fetchone()

    if user:
        return jsonify({"status": "success", "user": user[1]})
    return jsonify({"status": "failed"}), 401


# -------------------------------------------------------------------------
# FLAW 3: Debug mode enabled in production (caught by Semgrep)
# debug=True exposes an interactive debugger to anyone who can reach the app.
# Fix: set debug=False or read from an env variable.
# -------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
