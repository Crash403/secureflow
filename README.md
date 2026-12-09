# DevSecOps CI/CD Security Pipeline

A demonstration of a secure CI/CD pipeline built with GitHub Actions.
The pipeline automatically scans every push and pull request for secrets,
vulnerable dependencies, and insecure code patterns — blocking merges
when issues are found.

---

## What this project demonstrates

| Concept | Tool used | What it catches |
|---|---|---|
| Secrets scanning | Gitleaks | Hardcoded API keys, passwords, tokens in code or git history |
| Dependency scanning | OWASP Dependency-Check | Known CVEs in third-party packages (checks against NVD) |
| Static analysis (SAST) | Semgrep | Insecure code patterns: SQL injection, debug mode, unsafe input handling |
| Security gate | GitHub Actions + script | Aggregates all results; fails the PR if HIGH/CRITICAL issues exist |

---

## Project structure

```
.
├── vulnerable_app.py          # Intentionally flawed Flask app (the demo target)
├── requirements.txt           # Contains one outdated package with a known CVE
└── .github/
    └── workflows/
        └── security.yml       # The full pipeline definition
```

---

## Intentional vulnerabilities (and what catches them)

### 1. Hardcoded secret — caught by Gitleaks

```python
SECRET_API_KEY = "sk-prod-xK9mN2pQ8rL5vW3jY7tB4hD6"
```

**Risk:** Anyone with read access to the repo (or its git history) can steal
the key and impersonate the service.

**Fix:** Load secrets from environment variables:
```python
import os
SECRET_API_KEY = os.environ["SECRET_API_KEY"]
```

---

### 2. SQL Injection — caught by Semgrep

```python
query = "SELECT * FROM users WHERE username='" + username + "' AND password='" + password + "'"
```

**Risk:** An attacker can send `username=' OR '1'='1' --` to bypass authentication
entirely and access any account without a password.

**Fix:** Use parameterised queries:
```python
cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
```

---

### 3. Debug mode in production — caught by Semgrep

```python
app.run(debug=True, host="0.0.0.0")
```

**Risk:** Flask's debug mode exposes an interactive Python console to anyone
who can trigger an error, giving them arbitrary code execution on the server.

**Fix:**
```python
app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
```

---

### 4. Vulnerable dependency — caught by OWASP Dependency-Check

`Jinja2==2.10.1` has **CVE-2019-10906** — a sandbox escape vulnerability
(CVSS 8.1 / HIGH) that allows template injection leading to remote code execution.

**Fix:** Upgrade to `Jinja2>=3.1.2`.

---

## How the pipeline works

```
Push / PR
    |
    +---- Secrets scan (Gitleaks) ----+
    |                                 |
    +---- Dependency scan (OWASP) ----+--> Security gate --> Pass / Fail
    |                                 |
    +---- Static analysis (Semgrep) --+
```

All three scan jobs run in **parallel** to keep the pipeline fast.
The security gate job waits for all three, then:

- Downloads each tool's JSON report
- Counts HIGH and CRITICAL findings
- Posts a formatted comment on the PR listing every finding
- Fails the pipeline (blocking the merge) if any serious issues exist

---

## Running the scans locally

```bash
# Secrets scan
brew install gitleaks
gitleaks detect --source . --verbose

# Static analysis
pip install semgrep
semgrep --config p/python --config p/owasp-top-ten vulnerable_app.py

# Dependency scan (requires Java)
# Download from https://github.com/jeremylong/DependencyCheck/releases
dependency-check.sh --project demo --scan . --format JSON
```

---

## Key concepts for interview discussion

- **Shift left security** — catching vulnerabilities at the PR stage costs far less
  to fix than finding them post-deployment.
- **Pipeline as policy** — security rules are enforced automatically; they don't
  depend on developers remembering to run manual checks.
- **Defense in depth** — three tools covering three different attack surfaces
  (secrets, dependencies, code patterns). No single tool catches everything.
- **CVSS scoring** — the gate only blocks on CVSS ≥ 7.0 (HIGH/CRITICAL) to avoid
  alert fatigue from low-severity noise.
