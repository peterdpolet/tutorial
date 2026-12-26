# Run sheet: 04d, nginx in front of the app

Diagram: `epc-4-nginx-in-front.svg`. Log: `DEPLOY-LOG.md` (sections DNS, nginx on plain HTTP).

Starts from snapshot `04c-after-app`. Windows: **LAPTOP**, **DROPLET** (as `sysadmin`), plus the DigitalOcean DNS page in the browser.

Typer file: `script-1-nginx.txt` types `standard-logon-site.conf` and `standard-logon-proxy.conf` in VS Code on the laptop.

## Before recording

- Restore `04c-after-app`. The droplet's IP may have changed, so fix the DNS record in step 1.
- Empty `standard-logon-site.conf` and `standard-logon-proxy.conf` open in VS Code.

## 1. A name for the site (browser, then LAPTOP)

- **Flow:** App answers on the socket (the start event), and the name for it.
- **Do:** DigitalOcean, Networking, Domains, `penko.uk`. Add an A record: host `logon`, pointing at the droplet, TTL 300 (five minutes, so a mistake fixes itself quickly). Do not touch the other records.
- **Test (LAPTOP):** `getent hosts logon.penko.uk` prints the droplet's IP.
- **Say:** the orange "Email before nameservers" banner is about moving nameservers and does not apply.
- **Teaching point, while there:** a record pointing at an address you no longer own is a subdomain-takeover risk, because whoever is given that IP serves content under your name. We found `clubforge.penko.uk` pointing at a deleted droplet. Look for one in your own list and delete it.

## 2. Put the public files where nginx can read them (LAPTOP, then DROPLET)

- **Flow:** Copy public files, nginx can read them.
- **Say:** nginx cannot enter `/srv/standard-logon` (mode 750 from sheet 3). That is on purpose: the app code stays private, and only public files live in `/var/www`, owned by root and readable by everyone.
- **Type (LAPTOP):** build the Vue app, `cd /home/websites/tutorial_final/standard-logon/frontend && npm run build`. There is no Node on the server, so it is built here and the result is sent over. Expect `dist/` with `index.html` (0.40 kB), a CSS file and a JS file.
- **Type (LAPTOP):** `SSH_AUTH_SOCK= rsync -av --mkpath -e "ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_standard_logon" dist/ sysadmin@DROPLET_IP:incoming/dist/`. Check first with `ls ~/incoming` on the droplet that something arrives.
- **Type (DROPLET):** *reconstructed from the log, confirm on the rehearsal run:* `sudo install -d -m 755 /var/www/standard-logon/site /var/www/standard-logon/static`, then `sudo cp -r ~/incoming/dist/. /var/www/standard-logon/site/` and `sudo cp -r /srv/standard-logon/backend/staticfiles/. /var/www/standard-logon/static/`, then `sudo chown -R root:root /var/www/standard-logon`.
- **Test:** `ls -lR /var/www/standard-logon | head -30`. Directories `drwxr-xr-x`, files `-rw-r--r--`, owner `root root`. If a file shows `rw-r-----`, fix its mode.
- **Real mistake to mention:** the first "copy done" was never actually run, and `~/incoming` held only `backend`. Always `ls` before copying from a staging folder.

## 3. Write the nginx site (LAPTOP, then DROPLET)

- **Flow:** Write the nginx site, Site file is in place.
- **Typer:** types `standard-logon-site.conf` (`server_name`, `server_tokens off`, the Vue `root`, `/static/` from the folder, `/api/` and `/admin/` to the proxy file, `try_files $uri $uri/ /index.html` for everything else) and `standard-logon-proxy.conf` (`proxy_pass http://unix:/run/standard-logon.sock;` plus `Host`, `X-Real-IP`, `X-Forwarded-For` and `X-Forwarded-Proto`).
- **Say:** the `try_files` line is for the Vue router. A refresh on `/account` has no file of that name, so nginx falls back to `index.html` and lets Vue take over. The `X-Forwarded-*` headers are how Django learns who really called and over which scheme; they come back in sheets 5 and 6.
- **Type (LAPTOP):** `scp` both files to `~/`.
- **Type (DROPLET):** `sudo install -m 644 -o root -g root ~/standard-logon-site.conf /etc/nginx/sites-available/standard-logon` and `sudo install -m 644 -o root -g root ~/standard-logon-proxy.conf /etc/nginx/standard-logon-proxy.conf`.

## 4. Open port 80 (DROPLET)

- **Flow:** Open port 80, Port 80 is open.
- **Type:** `sudo ufw allow 'Nginx HTTP'`.
- **Say:** the firewall is opened only now, once there is something worth reaching.

## 5. Check, reload and ask, without the link (DROPLET)

- **Flow:** Check the config, Config is valid, Reload nginx, nginx has reloaded, Ask for the health URL.
- **Break on purpose:** skip the symlink for now. Run `sudo nginx -t`, then `sudo systemctl reload nginx`.
- **Expect:** `nginx -t` PASSES. It checks what is *enabled*, and the default site is.
- **Type (LAPTOP):** `curl -si http://logon.penko.uk/api/health/ | head -5`.
- **Expect (EPC: Ubuntu default 404):** a `404` and `Server: nginx/1.28.3 (Ubuntu)`.
- **Say:** the clue is the `Server` header. Our site says just `nginx` because of `server_tokens off`, so a version number means the DEFAULT site answered. The header tells you which server block replied.

## 6. Link the site on, and prove it (DROPLET, then LAPTOP)

- **Flow:** Link the site on, Site is enabled, Check, reload, retry, then the XOR, then the final event.
- **Say, the model:** there is only ever ONE real file, in `sites-available`. `sites-enabled` holds a *symlink* to it, and nginx reads only what is linked. Turning a site off is removing the link, not the file.
- **Type:** `sudo ln -s /etc/nginx/sites-available/standard-logon /etc/nginx/sites-enabled/standard-logon`, then `sudo ls -l /etc/nginx/sites-enabled/` to see the arrow.
- **Type:** `sudo nginx -t`, then `sudo systemctl reload nginx`. **Say:** a valid config is not a live config.
- **Test (LAPTOP):** `curl -si http://logon.penko.uk/api/health/ | head -12` gives `200`, `Server: nginx` with no version, and `{"status": "ok", "database": "ok"}`.
- **Test:** also open `http://logon.penko.uk` in a browser: the Vue app loads, and the Health page shows ok.

## After recording

- Snapshot `04d-after-nginx`. Tag: `standard-logon-4d-nginx-in-front`.
- Next: `RUNSHEET-5-register-and-the-403.md`.
