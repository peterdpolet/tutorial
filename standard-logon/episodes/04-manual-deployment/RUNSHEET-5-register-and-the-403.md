# Run sheet: 04e, first registration and the 403

Diagram: `epc-5-register-and-the-403.svg`. Log: `DEPLOY-LOG.md` (section First browser test and the registration 403).

Starts from snapshot `04d-after-nginx`. Windows: **LAPTOP** (and a browser), **DROPLET** (as `sysadmin`).

No typer files. The one code change, `ALLAUTH_TRUSTED_PROXY_COUNT`, is already committed (`69f2909`) and reads the environment, defaulting to 0. So the **bug reproduces by itself**: the droplet's env file has no such line yet, and the setting stays at 0. That is the break.

## Before recording

- Restore `04d-after-nginx`. Make sure `/etc/standard-logon.env` has NO `ALLAUTH_TRUSTED_PROXY_COUNT` line: `sudo grep -c ALLAUTH /etc/standard-logon.env` must print `0`.
- Use a throwaway email address and password. This is a plain-HTTP site at this point.

## 1. Register in the browser (browser)

- **Flow:** Person submits the Register form, Send sign-up.
- **Do:** open `http://logon.penko.uk/register`, fill in a throwaway email and password, and submit.
- **Expect:** the page says "Check your email".
- **Say:** that message is wrong. It will show whatever happens, which is a front-end bug for a later chunk. Do not trust the page, trust the server's log.

## 2. The server's own answer (DROPLET)

- **Flow:** Request arrives, Find the client address, then the XOR: No client address.
- **Type:** `sudo journalctl -u standard-logon -n 20 --no-pager`.
- **Expect (EPC: bare 403 page):** `POST /api/auth/browser/v1/auth/signup` with status **403**, and no email block anywhere in the log.
- **Say:** the first place to look is always the server's log, not the browser. In the browser's dev tools, Network, Response, the body is 135 bytes of `403 Forbidden`: Django's bare default page, not a CSRF failure (that one is much longer).

## 3. Rule out the browser (DROPLET)

- **Say:** replay the request with curl, so the browser, extensions and cookies are out of the picture.
- **Type, one at a time:**
  - `curl -si -c /tmp/jar http://logon.penko.uk/api/auth/browser/v1/config | head -20`. Expect `200` and `Set-Cookie: csrftoken=...`.
  - `TOKEN=$(grep csrftoken /tmp/jar | awk '{print $7}'); curl -si -b /tmp/jar -H "X-CSRFToken: $TOKEN" -H "Origin: http://logon.penko.uk" -H "Content-Type: application/json" -d '{"email":"curltest@example.com","password":"CHOOSE-A-LONG-THROWAWAY"}' http://logon.penko.uk/api/auth/browser/v1/auth/signup`.
- **Expect:** `403` again, same 135 bytes. So not the browser, not the cookie.

## 4. Into allauth (DROPLET)

- **Say:** nothing in our own code raises this. Search our code first, then the library: `sudo grep -rn "PermissionDenied" /srv/standard-logon/backend --include=*.py` finds nothing on the signup path.
- **Type:** `sudo grep -rn "PermissionDenied\|is_open_for_signup" /srv/standard-logon/venv/lib/python3.14/site-packages/allauth/headless /srv/standard-logon/venv/lib/python3.14/site-packages/allauth/account/adapter.py`. Say: the venv is under `/srv`, which is closed, so reading it needs `sudo`.
- **Find:** `account/adapter.py`: `get_client_ip()` raises `PermissionDenied("Unable to determine client IP address")` when it has no address. Sign-up asks for the address to rate-limit.
- **Type:** `sudo sed -n 185,215p /srv/standard-logon/venv/lib/python3.14/site-packages/allauth/core/internal/httpkit.py`.
- **Say:** allauth reads `X-Forwarded-For` ONLY if `ALLAUTH_TRUSTED_PROXY_COUNT` is above 0 (the default is 0), otherwise it uses `REMOTE_ADDR`. Gunicorn on a Unix socket gives an empty `REMOTE_ADDR`. No address, so a 403. The library is being careful on purpose: a forged `X-Forwarded-For` could dodge its rate limits.
- **Say, why dev never showed it:** the dev server listens on TCP and sees `127.0.0.1`.

## 5. The fix (DROPLET)

- **Flow:** Trust one proxy, Env file is updated, Restart gunicorn.
- **Say:** the setting is already in `settings.py` and reads the environment (`int(env("ALLAUTH_TRUSTED_PROXY_COUNT", "0"))`), default 0, so dev and tests are unchanged. The server opts in with one line: one proxy, nginx. allauth then reads the address nginx appended to `X-Forwarded-For`, which a client cannot forge. Never set it higher than the real number of proxies.
- **Type:** `echo 'ALLAUTH_TRUSTED_PROXY_COUNT=1' | sudo tee -a /etc/standard-logon.env`.
- **Type:** `sudo systemctl restart standard-logon`. Say: gunicorn reads code and environment only at start-up.

## 6. Prove it (DROPLET)

- **Flow:** Address is known, Create the account.
- **Type:** repeat the second curl from step 3.
- **Expect:** **401**, with `{"flows": [... {"id": "verify_email", "is_pending": true}]}`. That is the success answer for sign-up with mandatory verification: the account exists and is waiting.

## 7. Confirm and log in (DROPLET, then browser)

- **Flow:** Account waits, Print the link, Link is in the log, Open the link, Email is confirmed, Log in, Logged in.
- **Type:** `sudo journalctl -u standard-logon -n 40 --no-pager | grep verify-email`.
- **Say:** there is no mailbox. The console email backend writes the message into the service log, so the link is in the journal.
- **Do:** copy the whole address, including the `%3A` parts, into the browser. Expect "Thank you, ... is confirmed."
- **Test (mandatory verification works):** before opening the link, try to log in. Expect "Please confirm your email address first". Then confirm, and log in again. Expect "Your account", and the Health page showing ok.
- **Say:** log out and in once more. Be careful: if you are already logged in, submitting the login form returns **409 Conflict**, and the front end currently shows the wrong message for that (a known bug).

## After recording

- Delete the cookie jar (`rm /tmp/jar`). Snapshot `04e-after-register`. Tag: `standard-logon-4e-register-and-the-403`.
- Next: `RUNSHEET-6-tls-and-post-quantum.md`.
