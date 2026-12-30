# Docker chunk: running log

Started 30 Dec 2026. Goal: each hand-installed piece from the manual deployment becomes a container, then deploy it to a fresh droplet. Built and tested on the laptop first, so failures are quick and safe.

## Mapping: manual deployment to containers

| Droplet (by hand) | Container |
|---|---|
| Postgres from apt, peer authentication over a Unix socket | `db`: `postgres:17`, password over the Docker network, no published port |
| gunicorn under systemd, behind a socket | `backend`: python 3.12 slim, gunicorn on port 8000 inside the network, runs as user `app` (uid 10001) |
| nginx plus `/var/www/standard-logon/{site,static}` | `web`: Vue built in a Node stage, served by nginx; Django static files from a shared volume mounted read-only |
| `/etc/standard-logon.env` (root:logon, 640) | `.env.docker`, git-ignored; `env.docker.example` is the committed template |
| `migrate` and `collectstatic` typed on the server | one-off `docker compose run --rm backend ...` commands |

## Files added (all under `standard-logon/`)

`docker-compose.yml`, `env.docker.example`, `backend/Dockerfile`, `backend/.dockerignore`, `web/Dockerfile`, `web/Dockerfile.dockerignore`, `web/nginx.conf`, `web/proxy.conf`.

## Decisions and why

- **App user, root-owned code.** The image runs as `app`, and the code is copied in as root. A compromised app can read its code but not rewrite it. This was "round two hardening" on the droplet; in a container it costs nothing.
- **`.dockerignore` keeps `.env` and `db.sqlite3` out of the image.** Anything copied into an image travels with every copy of it.
- **Example file is `env.docker.example`, not `.env.docker.example`.** The repo's `.gitignore` has `.env.*`, which would hide a dot-named example. Checked with `git check-ignore -v`.
- **Same password under two names.** `POSTGRES_PASSWORD` (read by the db container on its first start) and `DB_PASSWORD` (read by Django). They must match. Generated once in the shell and written to both with `sed`, never printed.
- **No `ports:` on `db` or `backend`.** Only `web` publishes a port, and only to `127.0.0.1`.
- **`server_tokens off` at the top of `nginx.conf`,** outside the server block, so it applies to every server (the droplet leaked a version number from a block the setting missed).
- **`Host $http_host`,** not `$host`, so the port survives (links Django builds on localhost:8090 are right).
- **Static files in a named volume.** `collectstatic` fills it, `web` reads it read-only.

## Commands run and results (laptop)

1. `git status`, `docker --version`: repo clean at `1ade713`; Docker 29.9.3, Compose v5.7.0.
2. Layout, `.env.example`, `requirements`: Python 3.12.3, Node 24.11, Django 5.2.19, django-allauth 65.23.0.
3. `docker build ... standard-logon/backend`: built.
4. `docker run --rm standard-logon-backend sh -c 'id; ls -la /app'`: uid 10001 `app`; no `.env`, no `db.sqlite3`; code root-owned; `staticfiles` owned by `app`.
5. `git check-ignore -v`: `.env` and `.env.docker` are both ignored (root `.gitignore` lines 2 and 3).
6. Secrets filled in without showing them; lengths 40 (passwords, identical) and 67 (secret key) checked with `awk` and `sort -u | wc -l`.
7. `docker compose up -d db`: healthy; PORTS shows `5432/tcp` with no host mapping.
8. `docker compose run --rm backend python manage.py migrate`: all migrations applied over the network with the password.
9. `collectstatic --noinput`: 129 static files copied (same as the droplet), so the volume was writable by `app`.
10. `docker compose up -d --build`: db and backend up; **web failed: port 8080 already allocated** (see gotchas).
11. Moved to port 8090 in `docker-compose.yml` and in the env file's CSRF origin and `FRONTEND_URL`; `docker compose up -d`: all three running, web on `127.0.0.1:8090->80`.
12. `curl -si http://localhost:8090/api/health/`: 200, `Server: nginx` (no version), Django's security headers present.
13. `/static/admin/css/base.css` and `/admin/login/`: both 200.
14. Browser: Register page, then `docker compose logs backend | grep -E "POST|verify-email"`: signup POST **401** (verification pending, correct), verification link printed. Confirm page, then "confirmed", then login: Account page "Logged in as docker-test@example.com".

## Gotchas met (teachable)

- **Port already allocated.** The `revpg2_frontend` container (another project) held 0.0.0.0:8080. Found with `docker ps --format ... | grep 8080` and `ss -ltnp | grep ':8080'`. Fix: a different host port, changed in the compose file AND in the env file (CSRF origin, `FRONTEND_URL`), because the browser address must match.
- **pip's "running as root" warning during build** is expected: the build is root inside a throw-away layer; `USER app` is what the container runs as.
- **`$$` in the healthcheck** stops Compose substituting the variable; the container's shell does.
- **Gunicorn's log shows nginx's address (172.25.0.4),** not the visitor's. That is why `ALLAUTH_TRUSTED_PROXY_COUNT=1` still matters.

## Predictions not yet proved

- With `ALLAUTH_TRUSTED_PROXY_COUNT=0`, signup still works over TCP (no 403, unlike the Unix socket on the droplet) but allauth would see nginx's address for every visitor, which breaks per-address rate limiting. To prove: find a place where the recorded address shows.

## Still to do

- Break-and-fix cases on the laptop: password mismatch between `POSTGRES_PASSWORD` and `DB_PASSWORD`; forgetting `collectstatic` (unstyled admin); proxy count 0; `docker compose down` (data kept) versus `down -v` (data gone); stale code without `--build`.
- Droplet: install Docker from Docker's own apt repository; published ports go around `ufw` (needs a deliberate answer); TLS for the web container with the hybrid post-quantum check; DNS; repeat the browser test.
- How the code gets onto the droplet (GitHub clone or rsync) depends on the GitHub chunk.
- Run sheets and EPCs for the Docker episodes; typer files for `docker-compose.yml` and the Dockerfiles.
- Delete the `docker-test@example.com` account when finished (throw-away).
