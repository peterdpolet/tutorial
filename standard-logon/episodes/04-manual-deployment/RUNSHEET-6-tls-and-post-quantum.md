# Run sheet: 04f, TLS and the post-quantum check

Diagram: `epc-6-tls-and-post-quantum.svg`. Log: `DEPLOY-LOG.md` (sections TLS, certificate and the post-quantum check; Admin, renewal and tidy-up).

Starts from snapshot `04e-after-register`. Windows: **DROPLET** (as `sysadmin`), **LAPTOP** and a browser. The `logon.penko.uk` record must already point at the droplet, because Let's Encrypt checks it.

No typer files: the env edits are one-line `sed` commands typed live.

## Before recording

- Restore `04e-after-register`. Confirm `http://logon.penko.uk/api/health/` answers 200 from the laptop.
- Have a real email address ready for certbot (used only for expiry warnings).

## 1. Open port 443 (DROPLET)

- **Flow:** Open port 443, Port 443 is open.
- **Type:** `sudo ufw allow 'Nginx Full'`.
- **Say:** `Nginx Full` is ports 80 and 443 together. Port 80 stays open on purpose: Let's Encrypt's challenge and the redirect to HTTPS both use it.

## 2. Get the certificate (DROPLET)

- **Flow:** Get a certificate, Certificate is issued.
- **Type:** `sudo apt install -y certbot python3-certbot-nginx`, then `sudo certbot --nginx -d logon.penko.uk`.
- **Answer:** email (expiry warnings only), Terms of Service `Y`, EFF mailing list `N`.
- **Say:** certbot proves to Let's Encrypt that you control the name by answering a challenge over port 80, which is why DNS and the firewall had to be right first. The certificate lasts 90 days and certbot installs its own renewal timer.
- **Expect:** "Successfully received certificate", "Successfully deployed certificate ... to /etc/nginx/sites-enabled/standard-logon", and an expiry date about 90 days away.

## 3. What certbot changed (DROPLET)

- **Flow:** Certbot edits the site, Site serves HTTPS.
- **Type:** `sudo cat /etc/nginx/sites-enabled/standard-logon`.
- **Say:** our block now also listens on 443 with the certificate lines, `include .../options-ssl-nginx.conf` and `ssl_dhparam`; a second block on port 80 returns `301` to HTTPS (and 404 for any other name). Every added line is tagged `# managed by Certbot`, so renewals know what they may touch. The comment at the top of our file still says "plain HTTP for now": leave it as a talking point, or tidy it.
- **Test (DROPLET):** `curl -si https://logon.penko.uk/api/health/ | head -12` gives `200` and `{"status": "ok", "database": "ok"}`, then `curl -sI http://logon.penko.uk/api/health/ | head -5` gives `301 Moved Permanently`.

## 4. Read the TLS settings, and the trap (DROPLET)

- **Flow:** Read the TLS settings, then the XOR: No curve line is set.
- **Type:** `grep -n "ecdh\|ssl_protocols\|ssl_ciphers\|ssl_prefer" /etc/letsencrypt/options-ssl-nginx.conf`.
- **Expect:** protocols, a cipher list and `ssl_prefer_server_ciphers off`, and **no** `ssl_ecdh_curve` line.
- **Say:** with nothing set, nginx uses OpenSSL's own defaults, and OpenSSL 3.5 includes the hybrid post-quantum group in them. `ssl_ciphers` affects TLS 1.2 only; the hybrid exchange happens in TLS 1.3.
- **Break (EPC: ssl_ecdh_curve is set):** add `ssl_ecdh_curve X25519:secp384r1:prime256v1;` to the 443 block, then `sudo nginx -t` PASSES and `sudo systemctl reload nginx`. The hybrid group is silently gone and nothing complains. This is why we prove it by handshake in the next step, not by reading config. *Not yet proven on a droplet: run it on the rehearsal and confirm the handshake in step 5 fails.*
- **Fix (EPC: Remove the line):** delete the line, `sudo nginx -t`, reload.

## 5. Prove the hybrid key exchange (DROPLET)

- **Flow:** Offer only the hybrid, Hybrid group chosen.
- **Type:** `openssl s_client -connect logon.penko.uk:443 -servername logon.penko.uk -groups X25519MLKEM768 </dev/null 2>&1 | grep -i "protocol\|negotiated\|group\|verify return"`.
- **Expect:** `Negotiated TLS1.3 group: X25519MLKEM768`, `Protocol: TLSv1.3` and `Verify return code: 0 (ok)`.
- **Say:** the client offered ONLY the hybrid group. If the server could not do it, the handshake would fail, so success is proof. Say "hybrid post-quantum key exchange", **never** "quantum-safe": the certificate signature (ECDSA or RSA) is still classical, and only the key exchange is hybrid.
- **Say, why 26.04:** this works because the base image already has OpenSSL 3.5, so there was nothing to build.

## 6. Switch Django to HTTPS mode (DROPLET)

- **Flow:** Switch Django to HTTPS, Env file is updated.
- **Say:** `DJANGO_HTTPS` is one switch for the HTTPS-only settings (redirect, secure cookies, HSTS, trust of `X-Forwarded-Proto`). It stays off until the certificate is in, or login breaks.
- **Type, one at a time:**
  - `sudo sed -i 's|^DJANGO_HTTPS=.*|DJANGO_HTTPS=true|' /etc/standard-logon.env`
  - `sudo sed -i 's|^DJANGO_CSRF_TRUSTED_ORIGINS=.*|DJANGO_CSRF_TRUSTED_ORIGINS=https://logon.penko.uk|' /etc/standard-logon.env`
  - `sudo sed -i 's|^FRONTEND_URL=.*|FRONTEND_URL=https://logon.penko.uk|' /etc/standard-logon.env`
- **Test:** `sudo grep -v SECRET_KEY /etc/standard-logon.env` prints all lines except the key. Say: never print the secret key on camera.
- **Optional break (not in the EPC):** switch `DJANGO_HTTPS` on in sheet 4 or 5, before the certificate, and show login failing. It is a strong line for the video, but the EPC only shows the correct order.

## 7. Restart and check (DROPLET)

- **Flow:** Restart, then check, Two HSTS warnings.
- **Type:** `sudo systemctl restart standard-logon`, then the `check --deploy` wrapper from sheet 3.
- **Expect:** the four HTTPS warnings are gone. Two remain: `W005` (`SECURE_HSTS_INCLUDE_SUBDOMAINS`) and `W021` (`SECURE_HSTS_PRELOAD`).
- **Say:** both are left off on purpose. Include-subdomains would force HTTPS on every other subdomain of the domain (`penko.uk` hosts other things), and preload is very hard to undo. `SECURE_HSTS_SECONDS` is only 3600 for now, so a mistake expires in an hour; raise it in steps once sure. "Two warnings, consciously accepted" is the honest finish.

## 8. Log in again over HTTPS (browser)

- **Flow:** Log in again, Logged in over HTTPS.
- **Do:** open `https://logon.penko.uk/login` and log in with the account made in sheet 5.
- **Say:** if you were already logged in, the old session cookie from the HTTP days still works, and submitting the form gives 409. Log out first for a clean test. Cookies are now `Secure` and only travel over HTTPS.

## 9. Hide the version everywhere (DROPLET, then LAPTOP)

- **Flow:** Hide the version, Server header is bare.
- **Show the leak:** `curl -sI http://logon.penko.uk/api/health/ | head -3` still says `Server: nginx/1.28.3 (Ubuntu)`: the port-80 block certbot wrote has no `server_tokens off`.
- **Type:** `grep -n "server_tokens" /etc/nginx/nginx.conf`, which shows `server_tokens build;` on line 22 (Ubuntu's default shows the build name too). Then `sudo sed -i '22s/server_tokens build;/server_tokens off;/' /etc/nginx/nginx.conf`, `sudo nginx -t`, `sudo systemctl reload nginx`.
- **Test:** the same `curl` now shows `Server: nginx`.
- **Say:** set once at the top level, it covers every server block, including ones certbot writes later.

## 10. Wrap up (DROPLET, then browser)

- **Type:** `sudo certbot renew --dry-run`, and `systemctl list-timers | grep certbot`. Expect "all simulated renewals succeeded" and a `certbot.timer` due within a day. Say: it runs twice daily and renews only within 30 days of expiry.
- **Type:** `sudo ufw delete allow 'Nginx HTTP'`. Deleting by name removes both the IPv4 and IPv6 rules and cannot hit the wrong line after renumbering.
- **Optional, the admin:** create a superuser with the `manage.py createsuperuser` wrapper (password typed hidden, never pasted) and open `https://logon.penko.uk/admin/`. A styled page proves nginx serves `/static/`. Say: this login page is open to the internet, so who needs it?
- **Say:** unattended security upgrades are on (`cat /etc/apt/apt.conf.d/20auto-upgrades`), but they do not reboot by default. Check `/var/run/reboot-required`.

## After recording

- Snapshot `04f-final`. Tag: `standard-logon-4f-tls-and-post-quantum`.
- Delete the droplet, the `logon.penko.uk` record and the test accounts when the chunk is finished.
- Next chunks: via GitHub (a deploy key), then via Docker.
