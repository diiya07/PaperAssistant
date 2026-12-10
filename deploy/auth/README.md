# Accounts and saved history (deployed server only)

**Untested templates.** Nothing here is needed for local use, and nothing here is a login written by this project:
the sign-in is done by a standard mechanism, and the app only reads the verified result. Test everything in your own
environment before relying on it. See SECURITY.md for the threat model.

## Option A: reverse proxy login (`AUTH_MODE=proxy`)  <- recommended for teams
A proxy (oauth2-proxy, Authelia, Cloudflare Access, ...) signs people in and passes their e-mail to the app.

1. Run the app so that **only the proxy can reach it** (bind to 127.0.0.1 or a private network; never expose port 8501).
2. Set a long random `TRUSTED_PROXY_SECRET` (16+ characters) for the app and give the same value to the proxy.
3. The proxy must (a) remove any `X-Proxy-Secret` and identity headers sent by the browser, then (b) add
   `X-Proxy-Secret: <secret>` and `X-Auth-Request-Email: <verified e-mail>` to requests it forwards.
   `deploy/auth/Caddyfile.oauth2-proxy` shows this with Caddy + oauth2-proxy.
4. Set `AUTH_MODE=proxy`. If the secret is missing or too short the app refuses to start; if a request lacks the
   secret it is denied.

## Option B: Streamlit's built-in OpenID Connect login (`AUTH_MODE=oidc`)
1. Streamlit 1.42 or newer and `pip install Authlib` (in requirements-optional.txt).
2. Copy `deploy/auth/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your identity provider's values
   (never commit it; the file is already in .gitignore).
3. Set `AUTH_MODE=oidc`. People see a "Sign in" button; the app stops until the provider has verified them.

## Saved history (`PERSISTENT_HISTORY=1`)
Needs `AUTH_MODE=oidc` or `proxy` (otherwise the app refuses to start). Each person can save their current analysis
(explicit tick-box and button), reload it, delete one entry or delete everything. Entries contain the **full text of the
papers**, are kept 30 days, and are limited to 20 entries and 100 MB per person.

- Put `HISTORY_DB` on a persistent volume that is **encrypted at rest** (for example `-v paper_data:/data` and
  `HISTORY_DB=/data/history.sqlite3`). The Dockerfile's `--read-only` run needs that writable volume.
- Back it up and delete it according to your privacy rules. Deleting an entry uses SQLite `secure_delete`, but backups
  and snapshots are yours to manage.
