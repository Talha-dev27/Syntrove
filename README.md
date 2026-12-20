# Syntrove

Syntrove is a FastAPI coding assistant with model chat, GitHub sign-in, repository browsing, and selected-file context. It uses a configurable OpenAI-compatible model endpoint (Groq by default) and PostgreSQL-backed encrypted GitHub tokens. Repository changes remain proposals; the app does not write code, create branches, or execute code.

## Security and GitHub setup

Create a GitHub App (recommended over a classic OAuth App), set its callback URL to `/auth/github/callback`, enable **User authorization callback URL**, and grant repository **Contents: Read-only** permission. Install the app on repositories the user wants to inspect. Request no write permissions. The app uses the GitHub App OAuth web flow; OAuth state is random, stored as a digest in a signed, HttpOnly session cookie, checked with constant-time comparison, and consumed on callback.

GitHub OAuth App tokens cannot be restricted to read-only source-code access. A classic OAuth App would need the broad `repo` scope for private repository contents, so this implementation uses GitHub App fine-grained repository permissions instead. Installation selection limits which repositories are available to the app.

Tokens are encrypted with AES-256-GCM before storage in PostgreSQL. They are only decrypted inside backend request handlers and never returned by an API. Sessions use signed cookies; use HTTPS in deployed environments. Rotate the encryption key with a deliberate re-encryption migration before replacing it.

## Run locally

1. Use Python 3.11+ and PostgreSQL. Supabase is supported: in its dashboard, choose **Connect → Transaction pooler** and use that connection URL. Apply `migrations/001_github_tokens.sql` to the database.
2. Create a GitHub App as described above and set its callback to `http://localhost:8000/auth/github/callback`.
3. Copy `.env.example` to `.env`. Generate secrets with:

   ```sh
   python -c 'import secrets,base64; print("SESSION_SECRET="+secrets.token_urlsafe(48)); print("TOKEN_ENCRYPTION_KEY="+base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("="))'
   ```

   Add the generated values plus GitHub App client ID/secret and PostgreSQL URL to `.env`.
4. Install and run:

   ```sh
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

Open `http://localhost:8000/` for the workspace. Use **Connect GitHub** to authorize and choose an installed repository. Select a file to preview it and include it as context in a prompt. API documentation is at `/docs`. Set `PROVIDER_API_KEY` to enable model responses.

## API

- `GET /auth/github/login` starts authorization.
- `GET /auth/github/callback` validates state, exchanges the one-time code, and stores the encrypted credential.
- `GET /api/github/repositories` lists repositories available to the authenticated GitHub App user.
- `GET /api/github/repositories/{owner}/{repo}` returns repository metadata and recursive tree. GitHub may mark large trees as truncated.
- `POST /api/github/files/read` accepts `{ "owner", "repo", "path", "ref?" }` and returns UTF-8 text up to 1 MB.
- `GET /health` is a liveness check.
- `GET /api/session` reports GitHub connection status without returning credentials.
- `POST /v1/chat` sends a coding prompt to the configured model provider and returns a proposed response.

All GitHub API calls are GET requests. This phase does not implement repository writes, branches, commits, code execution, token refresh, or account disconnection. The app does not expose GitHub tokens to browser JavaScript.

## Tests

Run `pytest`. GitHub REST and model-provider calls use `httpx.MockTransport` in tests; tests do not contact external services. Configure the required settings environment variables for the test process (or provide a local `.env`).

## Vercel deployment

Deploy the Python app through the Vercel CLI or dashboard. For Supabase, use the Transaction pooler URL (port 6543) as `POSTGRES_URL` or `DATABASE_URL`; the app supports both and disables prepared statements for pooler compatibility. Apply `migrations/001_github_tokens.sql` to the Supabase database. Add `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET`, `GITHUB_APP_REDIRECT_URI`, `POSTGRES_URL` (or `DATABASE_URL`), `SESSION_SECRET`, `TOKEN_ENCRYPTION_KEY`, `APP_BASE_URL`, and `PROVIDER_API_KEY` as server-only environment variables for Preview and Production. Never prefix secrets with `NEXT_PUBLIC_`. Set the GitHub App callback URL to the deployed `/auth/github/callback` address and redeploy after changing environment variables. Test Preview and Production with separate GitHub App callback URLs/secrets if needed.

`POSTGRES_URL` must be a PostgreSQL connection string reachable by Vercel Functions. Use Supabase's transaction pooler for serverless deployments. The root-level `main.py` exports the ASGI `app` for Vercel's Python runtime.
