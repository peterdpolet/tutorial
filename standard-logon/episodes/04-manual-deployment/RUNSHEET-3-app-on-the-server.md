# Run sheet: 04c, the app on the server

Diagram: `epc-3-app-on-the-server.svg`. Log: `DEPLOY-LOG.md` (section The application: build on the droplet).

Starts from snapshot `04b-after-lockdown`. Windows: **LAPTOP** and **DROPLET** (as `sysadmin`).

Typer files, all typed in VS Code on the laptop and then copied across:
- `script-1-env.txt` types `standard-logon.env`.
- `script-2-units.txt` types `standard-logon.socket`, then `standard-logon.service`.

`DROPLET_IP` is typed out in full. `YOUR_HOST` is `logon.penko.uk` (the DNS record is made in sheet 4).

## Before recording

- Restore `04b-after-lockdown`. On the laptop: `standard-logon/backend` committed at the tag you are recording from, including `requirements-prod.txt`.
- Empty `standard-logon.env`, `standard-logon.socket` and `standard-logon.service` open in VS Code in a scratch folder.

## 1. Install packages (DROPLET)

- **Flow:** Install packages, Services are running.
- **Type:** `sudo apt install -y nginx postgresql python3-venv`, then `systemctl is-active nginx postgresql`.
- **Expect:** `active` twice.
- **Say:** nginx starts at once, but the firewall still blocks port 80. Nothing is reachable from outside yet, on purpose.

## 2. A service account (DROPLET)

- **Flow:** Create the app user, User has no login.
- **Type:** `sudo adduser --system --group --home /srv/standard-logon --shell /usr/sbin/nologin logon`.
- **Expect:** nothing printed, so **prove it**: `id logon; ls -ld /srv/standard-logon`.
- **Test:** a `uid` for `logon` and `drwxr-x--- logon logon` (mode 750).
- **Say:** no shell, no password, no sudo. The app runs as someone who can do nothing else. Mode 750 closes the folder to every other user, including nginx, which matters in sheet 4.

## 3. The database, without a password (DROPLET)

- **Flow:** Create the database, Database trusts logon.
- **Type, one at a time:** `sudo -u postgres createuser logon`, then `sudo -u postgres createdb --owner logon logon`.
- **Test:** `sudo -u logon psql -d logon -c "select current_user, current_database();"` prints `logon | logon`.
- **Say:** Postgres checks which *Linux* user is asking, the "peer" method, and trusts it. No password to leak, because there isn't one. The settings use `DB_HOST=/var/run/postgresql`, a socket folder, not a network address.
- **Say, setting up the Docker chunk:** containers will talk over the network and so will need a password. Remember this contrast.

## 4. The code, two steps (LAPTOP, then DROPLET)

- **Flow:** Copy the code, Code is in /srv.
- **Say:** `logon` cannot log in, so the code goes to a staging folder first, then into place with sudo.
- **Type (LAPTOP), the dry run first:** `SSH_AUTH_SOCK= rsync -avn --mkpath --exclude db.sqlite3 --exclude .env --exclude __pycache__ --exclude .venv -e "ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon" /home/websites/tutorial_final/standard-logon/backend/ sysadmin@DROPLET_IP:incoming/backend/`.
- **Test:** read the list. No `db.sqlite3`, no real `.env`, no caches. Then the same command without the `n`. About 145 KB.
- **Type (DROPLET):** `sudo rsync -a --mkpath --chown=logon:logon ~/incoming/backend/ /srv/standard-logon/backend/`, then `sudo ls -la /srv/standard-logon/backend` and check every line says `logon logon`.
- **Say, for the hardening round later:** the app user owns its own code, so a compromised app could rewrite it. Stricter: code owned by root and read-only.

## 5. A virtual environment, as the app user (DROPLET)

- **Flow:** Build the venv, Libraries installed.
- **Type:** `sudo -u logon python3 -m venv /srv/standard-logon/venv`.
- **Type:** `sudo -u logon /srv/standard-logon/venv/bin/pip install -r /srv/standard-logon/backend/requirements.txt -r /srv/standard-logon/backend/requirements-prod.txt`.
- **Say:** Python 3.14 here, so the Postgres driver comes as a ready-built wheel and no compiler is needed. `requirements-prod.txt` holds the two extras the server needs and a laptop does not: gunicorn and the Postgres driver.

## 6. The environment file (LAPTOP, then DROPLET)

- **Flow:** Write the env file, Settings are in place.
- **Typer:** types `standard-logon.env`: allowed hosts, CSRF origin and `FRONTEND_URL` as plain `http` for now, `DB_NAME=logon`, `DB_USER=logon`, `DB_HOST=/var/run/postgresql`, `DJANGO_HTTPS=false`.
- **Type (LAPTOP):** `SSH_AUTH_SOCK= scp -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon standard-logon.env sysadmin@DROPLET_IP:~/`.
- **Type (DROPLET):** `sudo install -m 640 -o root -g logon ~/standard-logon.env /etc/standard-logon.env`.
- **Say:** root owns it, group `logon` can read it, nobody else. **Never** put `www-data` in the `logon` group: nginx could then read this file.
- **Secret key, generated on the server so it never passes through a file or a chat:** `python3 -c "import secrets; print('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50))" | sudo tee -a /etc/standard-logon.env > /dev/null`.
- **Test, without showing values:** `sudo cut -d= -f1 /etc/standard-logon.env | grep -v '^#' | grep .` lists the variable names (eight).

## 7. Django checks and migrations (DROPLET)

- **Flow:** Run Django checks, XOR, Tables are created.
- **Say:** `manage.py` does not read `/etc`, so every Django command runs through one wrapper that loads the file: `sudo -u logon bash -c 'set -a; . /etc/standard-logon.env; set +a; cd /srv/standard-logon/backend && /srv/standard-logon/venv/bin/python manage.py COMMAND'`.
- **Break (EPC: Fails at start-up):** before step 5, leave out `requirements-prod.txt`. Then `migrate` fails with an ImportError about the Postgres driver. Say: `DB_NAME` set and no driver means Django cannot start. Fix: install the second requirements file. *Not yet proven on a droplet: check the exact error text on the rehearsal run.*
- **Type `check --deploy`:** expect four warnings (HSTS, SSL redirect, session cookie, CSRF cookie). Say: all four are HTTPS-only, and all go away when HTTPS is switched on in sheet 6. No warning about a weak secret key or debug, so those are right.
- **Type `migrate`:** 28 migrations applied. This proves the env file, the driver, the socket and the trust rule together.
- **Type `collectstatic --noinput`:** 129 files into `/srv/standard-logon/backend/staticfiles`.

## 8. gunicorn under systemd, with a socket (LAPTOP, then DROPLET)

- **Flow:** Add socket and service, Units are in /etc, Tell systemd.
- **Typer:** types `standard-logon.socket` (systemd opens `/run/standard-logon.sock`, owner `logon`, group `www-data`, mode 0660) and `standard-logon.service` (runs gunicorn as `logon`, 3 workers, loads the env file, `Restart=on-failure`, `NoNewPrivileges`, `PrivateTmp`, `ProtectHome`).
- **Type (LAPTOP):** `scp` both files to `~/` as above.
- **Type (DROPLET), one at a time:** `sudo install -m 644 -o root -g root ~/standard-logon.socket /etc/systemd/system/standard-logon.socket`, the same for `.service`, then `sudo systemctl daemon-reload`, then `sudo systemctl enable --now standard-logon.socket`.
- **Say:** the file on disk is not live until systemd is told to look again, the same lesson as the SSH reload. The socket is what starts gunicorn, on the first connection.

## 9. Prove it through the socket (DROPLET)

- **Flow:** Socket is listening, Ask as nginx's user, 200.
- **Type:** `sudo -u www-data curl -si --unix-socket /run/standard-logon.sock -H 'Host: logon.penko.uk' http://localhost/api/health/`.
- **Expect:** `200` and `{"status": "ok", "database": "ok"}`, with Django's default security headers.
- **Say:** `www-data` is nginx's own account, so this proves nginx *will* be able to reach it.

## After recording

- Snapshot `04c-after-app`. Tag: `standard-logon-4c-app-on-the-server`.
- Next: `RUNSHEET-4-nginx-in-front.md`.
