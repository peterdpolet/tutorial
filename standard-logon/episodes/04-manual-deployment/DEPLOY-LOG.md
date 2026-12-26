# Deployment chunk: running log (14 to 26 Dec 2026)

Throw-away tutorial droplet. Purpose of this first pass: do the server setup once by hand, log everything, then write the EPC and run sheet from it and rehearse on a fresh droplet. Not yet a recorded episode.

## Droplet

- Name `standard-logon`, London, Ubuntu 26.04.1 LTS, 2 GB basic plan. IP 159.65.57.148 (throw-away, deleted at the end).
- Baseline: Ubuntu 26.04.1 LTS, OpenSSL 3.5.5. Fresh image already had 109 updates waiting (102 security); 101 after `apt update` on the first login.
- Why 26.04, not 24.04: OpenSSL 3.5 is in the base (24.04 has 3.0.13 and would need a source build). Hybrid X25519MLKEM768 is the default key exchange. Say "hybrid post-quantum key exchange", never "quantum-safe" (certificates are still classical).
- Known trap for the TLS episode: an old `ssl_ecdh_curve X25519:secp384r1:prime256v1;` line silently turns the hybrid group off, and `nginx -t` still passes.

## Keys (laptop)

1. Made a dedicated login key: `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_standard_logon -C "standard-logon tutorial droplet"` (with a passphrase). Public half added to the DigitalOcean account as `standard-logon-laptop`.
2. **Mistake worth teaching:** the droplet was created with the OLD default key ticked, not the new one (the create form can pre-tick keys already on the account). Symptom: `Permission denied (publickey)` and no passphrase prompt, because the server never accepted the public key.
3. Diagnosis: `SSH_AUTH_SOCK= ssh -v -o IdentitiesOnly=yes -i KEY root@IP 2>&1 | grep -E "Offering|Server accepts|Authentications|Permission"` (key offered, not accepted). Then plain `ssh -v root@IP` showed which key WAS accepted (`id_ed25519`).
4. Fix without rebuilding: `ssh-copy-id -i ~/.ssh/id_ed25519_standard_logon.pub root@IP` (logs in with the trusted key, appends the new one).
5. **Agent lessons:** the desktop key agent held all nine keys and supplied the passphrase silently. `ssh-add -l` lists them; `ssh-add -D` empties the agent (the keyring reloads keys it finds in `~/.ssh`). Test a passphrase properly with `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i KEY ...`. `IdentitiesOnly=yes` stops SSH offering every agent key one after another (servers give up after about six: "Too many authentication failures").
6. Tidied `~/.ssh`: moved 12 old key files (clubforge_deploy, docker_demo_deploy, four riverside pairs) to `~/.ssh/archive-14dec26/` instead of deleting. Kept `id_ed25519`, `id_ed25519_dbeaver`, `id_ed25519_standard_logon`, `config`, `known_hosts`. Cleared the agent. Checked the `emillar_v2` login still worked afterwards.

## Server setup, as root (first pass)

- `lsb_release -d && openssl version`: baseline above.
- `apt update`, then `apt upgrade -y`. The tail of the output explains itself: services restarted automatically, some deferred, and "restarting the system to load the new kernel will not be handled automatically".
- `reboot`; client shows `client_loop: send disconnect: Broken pipe` (expected). Logged back in after about a minute.
- `adduser sysadmin`. **Mistake worth teaching:** the optional "Full Name / Room / Phone" prompts were filled in with real details. They are stored in `/etc/passwd`, readable by every user, and would show on camera. Cleared with `usermod -c "" sysadmin`. Press Enter through them.
- `usermod -aG sudo sysadmin` (the `-a` matters: without it the user's other groups are replaced). Checked with `id sysadmin`.
- SSH key for the new user, tutorial key only:
  - `install -d -m 700 -o sysadmin -g sysadmin /home/sysadmin/.ssh`
  - `grep 'standard-logon tutorial droplet' /root/.ssh/authorized_keys > /home/sysadmin/.ssh/authorized_keys`
  - `chown sysadmin:sysadmin /home/sysadmin/.ssh/authorized_keys && chmod 600 /home/sysadmin/.ssh/authorized_keys`
  - `ls -ld` on both and `wc -l` (1 line) to check owner, mode and content. Wrong permissions make sshd silently ignore the key.
- **Tested the new login in a second window before touching anything else:** `SSH_AUTH_SOCK= ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon sysadmin@IP`. Worked. The root window stays open as the safety net.

## Security notice on login: CVE-2026-122155 (cloud-init)

- Both this droplet and the `emillar_v2` server (emillar-v2-bluegreen) print a notice: cloud-init mitigated CVE-2026-122155 during package upgrade; run `sudo cloud-init query ds` to see whether any sensitive data (`admin_pass`) should be changed.
- What it is: with an OpenStack config drive, `admin_pass` was stored unredacted in the world-readable `/run/cloud-init/instance-data.json`, so any local user could read the instance administrator password. Fixed in cloud-init 26.2.1.
- On this droplet: `sudo cloud-init query ds.meta_data.admin_pass` printed a value (root can read the sensitive copy; that alone is not the leak). The same query WITHOUT sudo raised a TypeError, because for an ordinary user the data is a string placeholder, not a dict. Confirmed: `python3 -c "import json;d=json.load(open('/run/cloud-init/instance-data.json'));print(type(d['ds']['meta_data']).__name__)"` also failed because `d['ds']` itself is already a string. Conclusion: the mitigation is working here; ordinary users cannot read the password.
- **`emillar_v2` checked (15 Dec):** as a normal user on emillar-v2-bluegreen, `type(d['ds']).__name__` printed `str`, so the password is NOT readable by ordinary users there either. Nothing to rotate. Removed the notice with `sudo rm /etc/update-motd.d/93-cve-cloud-init`. That server still has updates waiting and needs a restart (Peter's call).

## Firewall and SSH hardening (15 Dec)

- `sudo ufw status verbose` showed `inactive` (installed but off on a fresh droplet).
- `sudo ufw allow OpenSSH` BEFORE enabling (port 22, IPv4 and IPv6). Enabling first locks you out.
- `sudo ufw enable`, answer `y`. Result: `Default: deny (incoming), allow (outgoing)`, OpenSSH allowed, starts on boot.
- Tested a NEW login in a second window. An existing session proves nothing because a firewall only filters new connections.
- `sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication) '` showed `permitrootlogin yes` (the real hole), passwords already off (DigitalOcean default).
- Drop-in file `10-hardening.conf` (PermitRootLogin no, PasswordAuthentication no, KbdInteractiveAuthentication no) copied with `scp` to sysadmin's home, then `sudo install -m 644 -o root -g root ~/10-hardening.conf /etc/ssh/sshd_config.d/10-hardening.conf`. sshd uses the FIRST value it finds and reads that folder in name order, so `10-` beats DigitalOcean's `50-cloud-init.conf`.
- `sudo sshd -t` (silent = valid) then `sudo sshd -T | grep ...` showed `permitrootlogin no`.
- **Mistake worth teaching:** the reload was forgotten. A root login test STILL SUCCEEDED because a checked config is not a live config. `sudo systemctl reload ssh` (reload, not restart, keeps existing sessions), then root login gave `Permission denied (publickey)` and a fresh sysadmin login still worked. The login test is what proves it.
- Root's `authorized_keys` cut to the tutorial key only: `sudo sed -i '/standard-logon tutorial droplet/!d' /root/.ssh/authorized_keys`; `sudo wc -l` gave 1.
- Root window had been closed earlier: fine because sysadmin has sudo; keep one sysadmin window open as the safety net while changing SSH.

## DNS (15 Dec)

- DNS for `penko.uk` is hosted at DigitalOcean (Networking, Domains). A new A record `logon.penko.uk` pointing at 159.65.57.148, TTL 300 (5 minutes, so mistakes fix themselves quickly). Do not touch the existing records.
- Checked from the laptop with `getent hosts logon.penko.uk`, which printed the droplet IP.
- The orange "Email before nameservers" banner is about moving nameservers; irrelevant here.
- **Found while there:** an old A record `clubforge.penko.uk` still pointed at 67.207.92.242, the IP of a droplet that no longer exists. A DNS record pointing at an address you have released is a subdomain-takeover risk (whoever is given that IP serves content under your name). Peter deleted the droplet's key on 14 Dec and said he would delete the record; it was still listed on 18 Dec, so check it has gone. Good "tidy up your DNS" teaching point.
- The domain list also shows `www.` entries as separate zones; not touched.

## The application: what the settings expect (15 Dec)

- Settings read everything from the environment (`DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DJANGO_DEBUG`, `DJANGO_HTTPS`, `DJANGO_HSTS_SECONDS`, `DJANGO_EMAIL_BACKEND`). Debug is off by default. SQLite until `DB_NAME` is set, then Postgres: "moving to Postgres is a change to the environment, not to the code".
- `DJANGO_HTTPS` is a separate switch for the HTTPS-only settings (SSL redirect, secure cookies, HSTS, trust of `X-Forwarded-Proto`). Flip it only after the certificate is in, or login breaks.
- Email goes to the console unless a backend is set, and allauth email verification is mandatory, so on the server the verification link appears in the service log (`journalctl`), not in a mailbox.
- URLs: `/api/` (core), `/api/auth/` (allauth headless), `/api/tracker/` (off unless `TRACKER_ENABLED`), `/admin/` (outside `/api`). nginx therefore needs: `/api/` and `/admin/` to gunicorn, `/static/` from the collected files, everything else the Vue build. The Vite dev proxy only forwards `/api`.
- `requirements.txt` has no gunicorn and no Postgres driver. Added `requirements-prod.txt` (gunicorn 27.0.1, psycopg[binary] 3.3.10), commit `918160f`. Trap: set `DB_NAME` without psycopg and Django fails at start-up with an ImportError.
- Admin login page is reachable from the internet: a "who needs this exposed?" talking point.

## The application: build on the droplet (15 Dec)

Run from the `sysadmin` window unless stated. Laptop and server prompts look different: `sysadmin:emillar_v2$` is the laptop, `sysadmin@standard-logon:~$` is the droplet.

1. **Packages:** `sudo apt install -y nginx postgresql python3-venv`. `systemctl is-active nginx postgresql` gave `active` twice. nginx starts at once, but ufw still blocks port 80.
2. **Service account:** `sudo adduser --system --group --home /srv/standard-logon --shell /usr/sbin/nologin logon`. It printed nothing, so verify: `id logon; ls -ld /srv/standard-logon` showed uid 104 and mode `drwxr-x---` (750, closed to everyone but `logon`). No shell, no password, no sudo. That 750 will make nginx fail with 403 if it serves from inside `/srv/standard-logon` (see the 403 break below).
3. **Database over the local socket, no password:** `sudo -u postgres createuser logon`, then `sudo -u postgres createdb --owner logon logon`. Postgres trusts the Linux user `logon` for the role `logon` (peer authentication). Proof: `sudo -u logon psql -d logon -c "select current_user, current_database();"` printed `logon | logon`. Settings use `DB_HOST=/var/run/postgresql` (a socket directory). Contrast for the Docker chunk: containers talk over TCP and need a password.
4. **Code to the server, two steps** (`logon` cannot log in, so you cannot copy straight into its folder):
   - Laptop: dry run first, `rsync -avn --mkpath --exclude db.sqlite3 --exclude .env --exclude __pycache__ --exclude .venv -e "ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon" /home/websites/tutorial_final/standard-logon/backend/ sysadmin@159.65.57.148:incoming/backend/` (prefix `SSH_AUTH_SOCK=`). Read the list: no `db.sqlite3`, no real `.env`, no caches. Then the same without `n`. 145 KB.
   - Droplet: `sudo rsync -a --mkpath --chown=logon:logon ~/incoming/backend/ /srv/standard-logon/backend/`, then `sudo ls -la` to check everything is `logon logon`.
   - Note for round two of hardening: the app user owns its own code (modes `rwxrwxr-x`), so a compromised app could rewrite it. Stricter: code owned by root and read-only, with write access only for the few folders that need it.
5. **Virtual environment as `logon`:** `sudo -u logon python3 -m venv /srv/standard-logon/venv`, then `sudo -u logon /srv/standard-logon/venv/bin/pip install -r .../requirements.txt -r .../requirements-prod.txt`. Everything installed; Python is 3.14 (the psycopg wheel is `cp314`), so no compiler needed.
6. **Environment file:** `standard-logon.env` (hostname, CSRF origin and `FRONTEND_URL` as plain http for now, `DB_NAME=logon`, `DB_USER=logon`, `DB_HOST=/var/run/postgresql`, `DJANGO_HTTPS=false`) copied with `scp`, then `sudo install -m 640 -o root -g logon ~/standard-logon.env /etc/standard-logon.env` (root owns it, group `logon` reads, nobody else). The secret key is generated on the server so it never passes through a file or chat: `python3 -c "import secrets; print('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50))" | sudo tee -a /etc/standard-logon.env > /dev/null`. Checked without showing values: `sudo cut -d= -f1 /etc/standard-logon.env | grep -v '^#' | grep .` listed eight names. Do NOT add `www-data` to the `logon` group: nginx could then read this file.
7. **Run Django commands with the file loaded** (manage.py does not read `/etc`): `sudo -u logon bash -c 'set -a; . /etc/standard-logon.env; set +a; cd /srv/standard-logon/backend && /srv/standard-logon/venv/bin/python manage.py COMMAND'`.
   - `check --deploy`: four warnings (W004 HSTS, W008 SSL redirect, W012 session cookie, W016 CSRF cookie), all HTTPS and all cleared by `DJANGO_HTTPS=true`. No warnings about a weak secret key or debug, so both are right.
   - `migrate`: 28 migrations (account, admin, auth, contenttypes, sessions, tracker) applied to Postgres, which proves env file, driver, socket and trust rule together.
   - `collectstatic --noinput`: 129 files into `/srv/standard-logon/backend/staticfiles`.
8. **gunicorn under systemd, with a socket:** `standard-logon.socket` (systemd opens `/run/standard-logon.sock`, owner `logon`, group `www-data`, mode 0660, so nginx can use it and nobody else) and `standard-logon.service` (runs gunicorn as `logon`, 3 workers, loads the env file, `Restart=on-failure`, `NoNewPrivileges`, `PrivateTmp`, `ProtectHome`). Each copied with `scp` and put in place with `sudo install -m 644 -o root -g root ... /etc/systemd/system/`. Then `sudo systemctl daemon-reload` (same lesson as the sshd reload: a file on disk is not live until the system is told to look again) and `sudo systemctl enable --now standard-logon.socket` (the socket starts gunicorn on the first connection).
9. **Proof through the socket, as nginx's own account:** `sudo -u www-data curl -si --unix-socket /run/standard-logon.sock -H 'Host: logon.penko.uk' http://localhost/api/health/` returned `200` and `{"status": "ok", "database": "ok"}`, with Django's default security headers (`X-Frame-Options: DENY`, `nosniff`).
10. **Vue build on the laptop, not the server (no Node on the droplet):** `cd .../standard-logon/frontend && npm run build` (vite 7.3.8): `dist/index.html` 0.40 kB, CSS 4.26 kB, JS 214.54 kB (80 kB gzip), built in under a second. `dist` is not committed. Sent with `rsync -av --mkpath -e "ssh ..." dist/ sysadmin@159.65.57.148:incoming/dist/`.

## Mistakes worth teaching (15 Dec, application build)

- A laptop command pasted into the droplet window: it tried to copy a path that does not exist there, to itself. Harmless, but easy to do. Make the two windows unmistakable on camera (coloured prompt or window title).
- A stray `clear` glued to the front of a command made the shell treat the rest as options to `clear`.
- `adduser --system` printed nothing; check with `id` and `ls -ld` and do not assume.
- Dry run (`rsync -n`) first, and read the file list before the real copy.


## nginx on plain HTTP (18 Dec)

- **Where files live.** nginx cannot enter `/srv/standard-logon` (mode 750), so the Vue build and Django's static files are copied to `/var/www/standard-logon/site` and `/var/www/standard-logon/static`, owned by root and world-readable (directories 755, files 644). The app code stays closed in `/srv`. Rule: nginx serves public files from `/var/www`, the app code stays private. Checked with `ls -lR`.
- **Vue build to the server.** **Mistake:** the first "copy done" was never actually run, so `~/incoming` held only `backend`. Always `ls ~/incoming` before copying from it. Re-sent `dist/` from the laptop with `rsync` and copied it into `/var/www/standard-logon/site/` with sudo.
- **Site file and proxy snippet.** `standard-logon-site.conf` goes to `/etc/nginx/sites-available/standard-logon`; `standard-logon-proxy.conf` (the `proxy_pass http://unix:/run/standard-logon.sock;` line plus `Host`, `X-Real-IP`, `X-Forwarded-For` and `X-Forwarded-Proto` headers) goes to `/etc/nginx/standard-logon-proxy.conf` and is included by both the `/api/` and `/admin/` blocks. The site has `server_tokens off`, `/static/` from the folder, and `try_files $uri $uri/ /index.html` for the Vue router.
- **sites-available / sites-enabled.** There is only ever ONE real file, in `sites-available`. `sites-enabled` holds a symlink to it, and nginx reads only what is linked. Switching a site off is removing the link, not the file. `sudo ln -s /etc/nginx/sites-available/standard-logon /etc/nginx/sites-enabled/standard-logon`.
- **Mistake worth teaching:** moved on to `nginx -t` without making the link. `nginx -t` passed (it checks what is enabled, and the default site was) and the health URL returned Ubuntu's default 404. Clue: the response header said `Server: nginx/1.28.3 (Ubuntu)`, with the version, which our site hides. So the header tells you WHICH server block answered. Fix: the link, `nginx -t`, `sudo systemctl reload nginx` (again: checked is not live), then the health URL returned 200.
- `sudo ufw allow 'Nginx HTTP'` opened port 80 only now, not earlier.

## First browser test and the registration 403 (18 to 26 Dec)

Symptom at `http://logon.penko.uk/register`: the page loaded, the form submitted and showed "Check your email", but no account was created and no verification email appeared in `journalctl -u standard-logon`.

1. **The log is the first place to look.** `journalctl` showed `POST /api/auth/browser/v1/auth/signup` returned **403**. In the browser dev tools (Network, Response) the body was 135 bytes: a bare `<h1>403 Forbidden</h1>`, Django's default permission-denied page. (Django's CSRF failure page is much longer, so this was not an ordinary CSRF failure.)
2. **Our code ruled out.** `grep -rn "403\|PermissionDenied"` over the backend found nothing on the signup path.
3. **Cookie side checked with curl on the droplet.** `curl -si -c /tmp/jar http://logon.penko.uk/api/auth/browser/v1/config` returned 200 and `Set-Cookie: csrftoken=...` (no `Secure` flag, which is right over plain HTTP).
4. **Browser taken out of the picture.** Replayed the signup with the token in `X-CSRFToken`, the right `Origin` and the cookie jar: still **403**. So not the front end, not the cookie.
5. **Into allauth.** `sudo grep -rn "PermissionDenied\|is_open_for_signup"` through allauth's code found `account/adapter.py`: `get_client_ip()` raises `PermissionDenied("Unable to determine client IP address")` when it has no address. (The sign-up view asks for the IP to rate-limit.) The app venv is under `/srv` (mode 750), so reading it needs `sudo` too.
6. **Why there is no address.** `allauth/core/internal/httpkit.py`: it reads `X-Forwarded-For` only if `ALLAUTH_TRUSTED_PROXY_COUNT` is above 0 (default 0), otherwise it uses `REMOTE_ADDR`. Gunicorn on a Unix socket gives an empty `REMOTE_ADDR`. No address, so a 403.
7. **Why dev and the tests never showed it:** the dev server listens on TCP and sees `127.0.0.1`. A bug that only appears behind the proxy. Idea for a test: send `X-Forwarded-For` with the proxy count set.
8. **Fix, in the app, driven by the environment** (commit `69f2909`): `ALLAUTH_TRUSTED_PROXY_COUNT = int(env("ALLAUTH_TRUSTED_PROXY_COUNT", "0"))` in `config/settings.py` next to the other allauth settings; default 0 so dev and tests are unchanged; the droplet's env file gets `ALLAUTH_TRUSTED_PROXY_COUNT=1` (one trusted proxy: nginx). allauth then reads the entry nginx appended to `X-Forwarded-For`, which a client cannot forge. Do not set it higher than the real number of proxies, or clients could spoof the address.
9. **Getting the file there:** `scp` to the home folder, then `sudo install -o logon -g logon -m 644 ~/settings.py /srv/standard-logon/backend/config/settings.py`, append the env line with `tee -a`, then `sudo systemctl restart standard-logon` (gunicorn reads code and environment only at start-up).
10. **Proof:** the replay now returned **401** with `{"flows": [... {"id": "verify_email", "is_pending": true}]}`, which is allauth's "signed up, verification pending". The link was in the log: `journalctl -u standard-logon -n 40 --no-pager | grep verify-email`. Opened it in the browser ("Thank you ... is confirmed"), logged in, saw "Your account", and the Health page showed `ok` / `ok`.
11. **Mandatory verification proved on the server:** a login before confirming was refused ("Please confirm your email address first").

**Front-end bugs found along the way (separate small fix chunk):**
- The Register page shows "Check your email" whatever the server returned, even a 403. Its text also still says "While developing, the email is printed in the terminal where Django is running".
- The Login page shows "Please confirm your email address first" for any failed login. When the person was already logged in, the server correctly answered **409 Conflict** and the page still showed the confirm-your-email message. Handle 400, 403, 409 and 401 separately.

## SSH agent and Bitwarden notes (17 to 26 Dec)

- Bitwarden cannot fill a passphrase at a terminal prompt. Options: copy and paste (the clipboard auto-clears) or Bitwarden's own SSH agent in the desktop app (needs 2025.1.2 or later, Settings, enable SSH agent, `SSH_AUTH_SOCK=/home/<user>/.bitwarden-ssh-agent.sock`; snap and flatpak installs use different paths). Decision: keep the visible passphrase prompt for the tutorial, try Bitwarden's agent for personal use later.
- `scp` to the new hostname failed with `sign_and_send_pubkey: signing failed ... agent refused operation` (the desktop keyring agent wanted a dialog that a terminal cannot show). Fix: `SSH_AUTH_SOCK= scp -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon ...` and type the passphrase at the prompt.
- The first connection by NAME asked "Are you sure you want to continue connecting?" even though the IP was known. The fingerprint matched ("known by the following other names/addresses"), so `yes` was right; a changed fingerprint would produce a loud warning instead.

## TLS, certificate and the post-quantum check (26 Dec)

1. **Firewall:** `sudo ufw allow 'Nginx Full'` (80 and 443). Port 80 stays open on purpose: the certificate challenge and the redirect use it. (The earlier `Nginx HTTP` rule is now redundant.)
2. **Certbot:** `sudo apt install -y certbot python3-certbot-nginx`, then `sudo certbot --nginx -d logon.penko.uk`. It asked for an email (expiry warnings only), the Terms of Service (Y) and the EFF mailing list (N). Result: certificate and key under `/etc/letsencrypt/live/logon.penko.uk/`, **expires 26 March 2027 (90 days)**, renewal timer installed by certbot.
3. **What certbot did to the site file** (`sudo cat /etc/nginx/sites-enabled/standard-logon`): our server block now also listens on 443 with the certificate lines, `include /etc/letsencrypt/options-ssl-nginx.conf` and `ssl_dhparam`, and a second block on port 80 that redirects to HTTPS (`301`) and returns 404 for other names. Every added line is tagged `# managed by Certbot`. The comment at the top of the file still says "plain HTTP for now": stale.
4. **Post-quantum, config first:** `grep -n "ecdh\|ssl_protocols\|ssl_ciphers\|ssl_prefer" /etc/letsencrypt/options-ssl-nginx.conf` showed protocols, ciphers and `ssl_prefer_server_ciphers off`, and NO `ssl_ecdh_curve` line, so there is no trap here and OpenSSL's defaults (which include the hybrid group in 3.5) apply. (`ssl_ciphers` affects TLS 1.2 only.)
5. **Post-quantum, proof by handshake:** `openssl s_client -connect logon.penko.uk:443 -servername logon.penko.uk -groups X25519MLKEM768 </dev/null 2>&1 | grep -i "protocol\|negotiated\|group\|verify return"` printed `Negotiated TLS1.3 group: X25519MLKEM768`, `Protocol: TLSv1.3` and `Verify return code: 0 (ok)`. The client offered ONLY the hybrid group, so success proves the server supports it. Say "hybrid post-quantum key exchange"; the certificate signature is still classical.
6. **Proof the site answers:** `curl -si https://logon.penko.uk/api/health/` gave 200 and `{"status": "ok", "database": "ok"}`; `curl -sI http://logon.penko.uk/api/health/` gave `301 Moved Permanently`.
7. **Django into HTTPS mode**, one line at a time with `sudo sed -i 's|^NAME=.*|NAME=value|' /etc/standard-logon.env`: `DJANGO_HTTPS=true`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://logon.penko.uk`, `FRONTEND_URL=https://logon.penko.uk`. Checked with `sudo grep -v SECRET_KEY /etc/standard-logon.env` (the key line hidden). `sudo systemctl restart standard-logon`.
8. **`check --deploy` afterwards:** the four HTTPS warnings are gone; two remain, W005 (`SECURE_HSTS_INCLUDE_SUBDOMAINS`) and W021 (`SECURE_HSTS_PRELOAD`), accepted on purpose: include-subdomains would force HTTPS on every other `penko.uk` subdomain, and preload is very hard to undo. `SECURE_HSTS_SECONDS` is only 3600 for now; raise it in steps once sure.
9. **Browser over HTTPS:** the session cookie from the earlier HTTP login still worked (the log showed `auth/session` 200). Submitting the login form while already signed in gave **409**, and the front end showed the wrong message (see front-end bugs). Logged out and in again: fine.
10. **Version leak on the redirect:** the port-80 block (written by certbot) answered `Server: nginx/1.28.3 (Ubuntu)`, because `server_tokens off` was only in our 443 block. Ubuntu's `/etc/nginx/nginx.conf` line 22 had `server_tokens build;`. Changed to `off` with `sudo sed -i '22s/server_tokens build;/server_tokens off;/' /etc/nginx/nginx.conf`, `sudo nginx -t`, `sudo systemctl reload nginx`. The header now says just `nginx` everywhere. Setting it once at the top level covers every server block.

## Admin, renewal and tidy-up (26 Dec)

- **Superuser:** `sudo -u logon bash -c 'set -a; . /etc/standard-logon.env; cd /srv/standard-logon/backend; /srv/standard-logon/venv/bin/python manage.py createsuperuser'` (interactive: username, email, password twice, hidden). The password is typed at the prompt and never pasted anywhere.
- **Admin over HTTPS** (`https://logon.penko.uk/admin/`): styled page (proves nginx serves `/static/` from `/var/www`), login works (CSRF origin and `Secure` session cookie fine for a plain Django form), and the Users list shows both accounts: the superuser with staff status, and the front-end user whose username allauth derived from the email address. Same database as the API. The admin login page is open to the internet: a "who needs this exposed?" talking point.
- **Renewal:** `sudo certbot renew --dry-run` simulated renewal succeeded (challenge, firewall and nginx reload all work). `systemctl list-timers | grep certbot` showed `certbot.timer` due next at 03:14 UTC; it runs twice a day and only renews within 30 days of expiry.
- **Tidy-up:** removed the leftover `/tmp/jar` and `~/settings.py`; removed `/etc/update-motd.d/93-cve-cloud-init` (mitigation checked and working); removed the redundant firewall rule with `sudo ufw delete allow 'Nginx HTTP'` (deleting by NAME removes the IPv4 and IPv6 rules and cannot hit the wrong line after renumbering; `Nginx Full` already covers port 80).
- **Unattended upgrades:** `/etc/apt/apt.conf.d/20auto-upgrades` has `Update-Package-Lists "1"` and `Unattended-Upgrade "1"`: security updates install daily. They do not reboot by default, so kernel and library updates wait for a restart (check `/var/run/reboot-required`).

## Still to do

- **Droplet, left as it is for now:** round two of hardening (code owned by root and read-only to the app user); remove the `clubforge.penko.uk` DNS record if still there; delete `logon.penko.uk` and the droplet when the chunk is recorded. Delete the test accounts (or leave: throw-away).
- **Front end (small fix chunk):** Register shows "Check your email" on any response and still has the dev wording; Login shows "confirm your email" for any failure (including 409 already logged in). Handle 400, 401, 403 and 409 separately.
- **Test:** a backend test that sends `X-Forwarded-For` with the trusted proxy count set, so the 403 cannot come back unnoticed.
- **Episode material:** six EPCs are committed in this folder (`epc-1` to `epc-6`, generated in house style; the orange hexagon marks the deliberate break). Three gotchas on them are planned, not yet seen: psycopg missing, an `ssl_ecdh_curve` line, key permissions. Prove those on the rehearsal droplet.
- **Next:** run sheet and typer scripts from this log, rehearse on a fresh droplet from a snapshot, tag the chunk. Then via GitHub (deploy key), via Docker (each piece above becomes a container), and a short optional episode on automating the baseline with `cloud-init`.

## Ideas for the episode ("things that go wrong")

Wrong key ticked at creation; forgetting to reload sshd (config valid but not live); agent hides the passphrase prompt; agent refuses to sign in a terminal; agent offers too many keys; wrong permissions on `authorized_keys`; locking yourself out by closing the root window before testing; personal details in the `adduser` prompts; reading and testing a security notice; a laptop command typed in the server window; a silent `adduser --system`; psycopg missing so Postgres fails at start-up; nginx 403 because the app folder is closed to it; a missing `sites-enabled` link with `nginx -t` passing; a bare Django 403 that is really allauth refusing because it has no client IP behind the proxy; `DJANGO_HTTPS` turned on before the certificate; an `ssl_ecdh_curve` line that removes the hybrid group (checked: not present with certbot's file); `server_tokens` only set in one server block; a DNS record left pointing at a released IP; a front end that shows a friendly message for a failure it has not understood.
