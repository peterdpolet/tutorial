# Running log: Standard logon

Decisions and commands, in order, so work can be picked up after a pause.

## 10 Nov 2026: chunk 1, the template

### Decisions

1. New work lives in `standard-logon/`. `auth/` and its eight episode tags are untouched.
2. Fresh environment-driven `settings.py`; nothing copied from `auth/accounts`.
3. Django 5.2 LTS, pinned exactly in `backend/requirements.txt` (`pip freeze`). The old series only said `Django>=5.2`.
4. One virtualenv at `standard-logon/.venv`, ignored by git.
5. Ports 5274 (Vite) and 8201 (Django), so this project can run beside `auth/` (5273 and 8200).
6. Secure by default: `DEBUG` off, no built-in secret key. Postgres is chosen by setting `DB_NAME`. HTTPS-only cookies sit behind their own `DJANGO_HTTPS` switch.
7. Business logic in `core/services/`; views are thin. Proved with the health check.
8. Menu driven by the route list in `router.js`; one `StubView` for pages not built yet.
9. `vue-router` added (the old series switched views by hand).
10. Work in small chunks: finish, tag, script and record each one before starting the next.
11. Positioning: lead with security and the end-to-end path (secure logon to secure server in one series), not with "deploy Django on DigitalOcean", which is crowded. See the deployment search below.
12. Deployment sequence: manual to the server over SSH (episode 3), then deploy via GitHub (episode 4), then deploy via GitHub with Docker (episode 5). Whether episode 5 builds images on the server or in GitHub Actions is decided when we get there.
13. Launch plan: release the Django + Vue logon series with the three deployment episodes, watch uptake, and say that HTMX and React versions will follow. HTMX can be promised more firmly (after checking spadetrack can trace HTMX requests); React stays conditional on interest, as it needs learning first.

### Commits

| Commit | What |
| --- | --- |
| `e495dfa` | Django 5.2 LTS skeleton, environment-driven settings, pinned requirements |
| `8860af7` | `core` app: health service, thin view, `/api/health/`, 6 tests |
| `21fb065` | Vue 3 template: menu from the route list, stubs, Health page |

### Checked

- `manage.py check` clean; `migrate` applied the built-in apps to SQLite.
- 6 tests, all passing:
  - `HealthServiceTests`: `test_reports_ok_when_the_database_answers`, `test_reports_degraded_when_the_database_is_down`
  - `HealthViewTests`: `test_returns_200_and_the_service_result`, `test_returns_503_when_the_service_reports_degraded`, `test_calls_the_service_exactly_once`, `test_rejects_post`
- Browser: http://localhost:5274 shows the menu; Health shows `ok` / `ok` through the Vite proxy to Django.

### Still to do for this chunk

- Optional tracker (spadetrack) in the template. Check how `auth/backend/tracker` is copied in and what `auth/spadetrack.json` does.
- Style the in-page links (they use the browser default; the menu links are styled).

### YouTube gap search (10 Nov 2026)

Seven searches, restricted to youtube.com, via a web search tool (not YouTube's own search). Titles and descriptions only: no view counts, no transcripts, so absence from the results is not proof of absence.

- Nothing found that combines a Django back end, all three front ends (Vue, HTMX, React) and login. The nearest are generic "HTMX vs React vs Vue" opinion videos with no shared back end or login, and a DjangoCon 2022 talk on migrating one product from React to htmx.
- Django + React JWT login is crowded: several full series, mostly 700 to 1500+ days old. Django + Vue auth has a few (one session-based "no tokens, no DRF", one Djoser JWT). Django + HTMX + allauth has a couple of starter-style videos.
- 2FA/TOTP results were mostly django-two-factor and the Django admin, 755 to 2741 days old. Nothing found on allauth.mfa, TOTP behind a SPA, or JWT + TOTP.
- Session vs JWT comparisons exist but are generic, not Django-specific.
- Reading: the gap is strongest at (a) TOTP/MFA with the current standard tools and (b) the same login across front ends with one shared back end. The React slot is the most crowded, which supports deciding on release 3 only after the Vue release.
- To do by hand before relying on it: search YouTube itself sorted by upload date, and note view counts for the top Django + Vue and Django + React auth videos.

### YouTube deployment and security search (10 Nov 2026)

Four more youtube.com searches, same method and same limits (titles only, no view counts). This tested the idea that "dev to deploy with security as the focus, in one place" is less well covered.

- Deploying Django to a DigitalOcean droplet with Nginx, Gunicorn and HTTPS is crowded, including recent videos and a long free course covering server creation through Let's Encrypt.
- Bundled deployment with CI/CD exists, including recent Django + React videos (about 135 to 280 days old).
- The security pieces exist separately: `check --deploy` checklists (mostly 4 to 6 years old), a generic Linux hardening checklist (about 4 months old), and stand-alone videos on Docker bypassing UFW.
- Not found: one series that follows a single app from login through deployment with security as the thread, on Vue. Docker/UFW appears only as stand-alone "fix it" videos, not as part of a deployment series.
- Reading: the opening is the integrated, security-led path, not deployment on its own. Titles and the series introduction should lead with security and the end-to-end angle.

### Before filming

- Confirm the JWT + TOTP mechanism against current allauth docs, and say on camera that it is an assembled pattern, not a library default.

### Open questions

Domain for HTTPS; where the front end is built; real email for resets; when to move to Postgres; filming order.

## 17 to 22 Nov 2026: the spadetrack hook and the first EPC (done, tagged `standard-logon-2-spadetrack`)

Next chunk: spadetrack hook, then the first EPC diagram (the health-check flow, Vue to Django to service to database). The hook, the code map, the Vue Flow view, the EPC and both typer scripts are done, rehearsed, tagged and pushed.

### Decisions

1. **The repo folder moved** from `/home/websites/tutorial` to `/home/websites/tutorial_final`. Same GitHub repo and `origin`. Steps: stop Django and Vite, `mv -T tutorial tutorial_final`, delete and rebuild `standard-logon/.venv` (its scripts hardcode the old path), then `manage.py check` and the tests. `git grep "websites/tutorial"` found only two lines, both in `auth/README.md` (lines 114 and 124). Left alone: `auth/` is finished and tagged.
2. **The tracker is taken from `auth/backend/tracker`, not from `/opt/websites/spadetrack/tracker`.** `diff -rq` showed one difference, `redaction.py`. The `auth` copy (2 Nov) also redacts `"otp"` and `"recovery"`; the stand-alone copy (29 Oct) does not. The TOTP chunk needs that. Parked: back-port those two names to the stand-alone `spadetrack`.
3. **`policy.py` needed no change.** It is generic and is configured entirely by settings. The tracker reads exactly five settings: `TRACKER_ENABLED`, `TRACKER_AUTHORISE`, `TRACKER_DEV_ANON_PREFIXES`, `TRACKER_DEV_ALLOW_VIEWER`, `TRACKER_DEV_LOOPBACK_ONLY`. `TRACKER_AUTHORISE` takes a dotted-path string (copied from the working `auth` settings).
4. **Tracker settings in `standard-logon`:**
   - `TRACKER_ENABLED` comes from the environment and is off by default (the old series tied it to `DEBUG`). `.env.example` and the local `.env` set `TRACKER_ENABLED=1` for development.
   - `TRACKER_AUTHORISE = "tracker.policy.dev_authorise"`. With `DEBUG` off it behaves like the staff-only default, so it is safe to name on every server.
   - `TRACKER_DEV_ANON_PREFIXES = ["/api/health/"]`: nobody logs in at this stage.
   - `TRACKER_DEV_ALLOW_VIEWER = DEBUG and "test" not in sys.argv`. Held shut while tests run: three of the tracker's own tests expect the viewer to be closed unless a test opens it, and failed when `.env` had `DEBUG` on. Same pattern as the fast password hasher in `settings.py`.
5. **Marking the health check.** `@traced("Check health")` on `check_health` with a `checkpoint("database_checked", database=...)`; `@traced("Health view")` on `health_view` with a `checkpoint("http_status_chosen", status=..., status_code=...)`. `@require_GET` stays outermost. The architecture rule holds: rules in the service, a thin view.
6. **Showing a change on camera.** Lines starting `#-` or `//-` show red (Highlight extension, `.vscode/settings.json` in the repo root, ignored by git). The change is two `[[overwrite]]` blocks: first the old line typed back as `#- ...` over the selected line, then the new line typed over the red one. `#-` (like the minus on a removed line in a git diff) was chosen over a bare `#` because every ordinary comment, including narration and the comments already in files like `settings.py`, would otherwise turn red. The first form, `# DEL`, still works.
7. **The code map describes the project in `standard-logon/spadetrack.json`:** project `standard-logon`, backend `backend`, apps `["core"]`, frontend `frontend`, API client `client`. `discover.py init` guessed these; `discover.py` then writes `.spadetrack/graph.json` (9 entities, 4 relations) and `manage.py load_graph` loads it into the database.
8. **`.spadetrack/` is git-ignored** (`standard-logon/.gitignore`), because `discover.py` rebuilds it.
9. **The Flow view** is the sample's `FlowView.vue` unchanged, plus `api/graph.js` and `api/traces.js`, a `/flow` route labelled Flow, and `@dagrejs/dagre`. `api/client.js` now exports `toError()`, which keeps the status, the server's detail and the `X-Tracker-Run` id. It draws the code map and overlays a stored trace, so a traced health check lights up the Health view and Check health boxes.
10. **The first EPC** (health check): events are hexagons, functions are rounded boxes, XOR is an oval. Drawn on a Whiteboard, with the real code names (`health_view`, `check_health`) as a second line. Proposed home in the repo: a plain `.svg` beside the typer script in `standard-logon/episodes/NN-name/` (not decided).
11. **Typer scripts live in `standard-logon/episodes/02-spadetrack-hook/`:** `script-1-backend.txt` (12 blocks: tracker settings, middleware, URLs, `.env.example`, and the traced marks on the health service and view), `script-2-frontend.txt` (6 blocks: `spadetrack.json` typed into a new file, the `client.js` change with a red-line replacement, the `FlowView` import and `/flow` route) and `RUNSHEET.md` (where to put the cursor for each block, the terminal steps between them, and the check command). The new Vue files are copied from `/opt/websites/spadetrack/sample/frontend/src`, with the import in `graph.js` and `traces.js` changed to `@/api/client.js` by `sed`. `package.json` changes through `npm install @dagrejs/dagre@^1.1.8`.
12. **Pin the dagre version.** Plain `npm install @dagrejs/dagre` now fetches version 3, and `FlowView.vue` is written for 1.x. The rehearsal showed `package.json` differing from the commit.
13. **The EPC is `epc-health-check.svg`** in the same episode folder: a plain file, with the layout of the Whiteboard drawing. Events are hexagons, functions are rounded boxes, XOR is an oval.

### Commits

| Commit | What |
| --- | --- |
| `a4af601` | Add the spadetrack tracker and mark the health check for tracing |
| `db56ecc` | Update LOG.md for the spadetrack hook |
| `25248f4` | Add code map and Flow view for the health check |
| `2655d22` | Ignore the generated spadetrack code map |
| `2ac9a2f` | Update LOG.md for the code map, Flow view and first EPC |
| `2db6452` | Add the typer script for the backend half of the spadetrack hook |
| `f604bc0` | Add the typer script for the front half of the spadetrack hook |
| `0fbfbb2` | Add the health-check EPC as an SVG |
| `2c23094` | Update LOG.md for the typer scripts and the EPC |

Pushed to `main` and tagged `standard-logon-2-spadetrack`.

### Checked

- `manage.py check` clean after adding the app, middleware and URLs.
- `showmigrations tracker`: `0001_initial` and `0002_code_graph` were unapplied; `migrate` applied both (the built-in apps were already migrated).
- 64 tests, all passing: 6 core health tests (as above) and 58 tracker tests:
  - `AnonymousRegisterTraceTests` (7), `ArmedTriggerTests` (6), `DevAuthorisePolicyTests` (13), `GraphApiTests` (4), `GraphLoadTests` (7), `GraphQueryTests` (6), `MiddlewareTests` (9), `PolicyTests` (1), `PruneTests` (1), `ReadApiTests` (4).
- First run had 3 failures, all "the viewer should be closed": `test_viewer_is_closed_unless_switched_on`, `test_never_opens_the_trace_viewer_itself`, `test_anonymous_cannot_read_traces`. Cause: our settings turned the viewer door on whenever `.env` had `DEBUG` on. Fixed as in decision 4.
- A traced request: `curl` with `X-Tracker: 1` against `/api/health/` returned the `X-Tracker-Run` header, and the stored trace showed Health view > Check health with both checkpoint values.
- The Flow page in the browser: the code map renders, and the dropdown overlay of the stored trace lights up the traced boxes.
- Both typer scripts, rehearsed in a clean `git worktree` of `standard-logon-1-template`: every typed file was identical to the committed one (`diff` printed nothing). Part 1: `settings.py`, `urls.py`, `.env.example`, `health.py`, `views.py`. Part 2: `spadetrack.json`, `client.js`, `router.js`, `graph.js`, `traces.js`, `FlowView.vue`, `package.json`.
- `diff -rq` between the two tracker copies after copying: identical apart from `__pycache__` (deliberately removed from the copy).

### Commands, in order

1. `diff -rq auth/backend/tracker /opt/websites/spadetrack/tracker -x __pycache__ -x '*.pyc'`, then `diff -u` on `redaction.py`.
2. Stop Django and Vite; `git status --short`; `cd /home/websites && mv -T tutorial tutorial_final`.
3. In `standard-logon`: `rm -rf .venv && python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt`.
4. In `backend`: `manage.py check` and `manage.py test -v 2`.
5. `git grep -n "websites/tutorial"`.
6. `cp -r auth/backend/tracker standard-logon/backend/tracker`, then remove `__pycache__` from the copy; `diff -rq` to compare.
7. `grep -rho "TRACKER_[A-Z_]*" ... | sort | uniq -c` to list the settings the tracker reads.
8. Drop-in `settings.py` and `urls.py`, then `.env.example`, `health.py`, `views.py` (each moved from `~/Downloads`, then checked with `grep`).
9. `manage.py showmigrations tracker`, then `manage.py migrate`.
10. `printf '\nTRACKER_ENABLED=1\n' >> .env` (local only).
11. `git add standard-logon`, `git commit -F ~/Downloads/commit-msg-tracker.txt`.
12. `runserver`, then `curl -i -H "X-Tracker: 1" .../api/health/` and a read of `/api/tracker/runs/<id>/`.
13. `discover.py init`, then `discover.py`, then `manage.py load_graph`.
14. In `frontend`: `npm install @dagrejs/dagre`; drop-in `client.js`, `graph.js`, `traces.js`, `router.js`, `FlowView.vue`; `npm run dev`.
15. Commits `25248f4` (`git add` with the eight files named, then `git commit -F commit-msg-flow.txt`) and `2655d22` (`.gitignore`, using `git commit -m` with `--trailer` for the attribution lines).

### Tooling notes (VS Code and typer)

- **Red lines.** The Highlight extension matches the pattern against the whole document, so `^` and `$` only match at the start and end of the file. The patterns avoid them and use a lookbehind for "start of a line": `(?<![^\n])[ \t]*(?:#|//)-[^\n]*` for `#-` and `//-` (19 Nov), and `(?<![^\n])[ \t]*(?:#|//|<!--)[ \t]*DEL\b[^\n]*` for the earlier `# DEL` form. Both use `isWholeLine`, so they work on any line. The `DEL` pattern ignores case. A background colour was tried and dropped: red text only.
- **Typer: `[[overwrite]]` did not replace a selection** unless it was the very first block of the run. Typer sent Escape, Enter and Shift+Home before every line except the first of the run. Escape cancels a selection in VS Code. Fix in `/home/utilities/typer/typer.py`, line 608 (the `type_block` call): `is_first_block=not first_type_done or block["tag"] == "overwrite"` and `add_separator=args.block_separator and block["tag"] != "overwrite"`. Backups: `typer.py.bak` (before the separator edit) and `typer.py.bak2` (before the second edit). The `test_*.py` files in the typer folder are sample input scripts, not automated tests.
- **Script rules.** A blank line ends a block; use `[[break]]` for a blank line inside one. `[[narrate]]` text is typed into the file, so never put instructions to the presenter in a script.
- **Presenter gotchas.** Tab Moves Focus mode (Ctrl+M toggles it; the status bar shows it). Caps Lock inverts typed case. A screenshot between selecting and tapping clears the selection. If the hash key gives a backslash, typer left its layout switched: `pkill -INT -f typer.py` restores `gb`.

### Typer scripts for changing existing files (how it works)

- **Method.** Turn each run of `+` lines in `git diff <tag> HEAD -- <files>` into one `[[code]]` block. Each block has an anchor line: put the cursor at the end of it and tap Right Ctrl; typer opens a new line below and types the block there. A leading `[[break]]` leaves a blank line before the text; a blank line inside a block is also `[[break]]`. A changed line is the red-line pair of `[[overwrite]]` blocks (`#-` or `//-`). No `[[narrate]]` blocks in a script that is checked, because they are typed into the file.
- **Run with `--no-block-separator`.** Without it typer adds a blank line before every block.
- **First block is special.** Typer opens the new line and clears the auto-indent for every block except the first, so for the first block press Enter then Backspace by hand (not needed in an empty new file).
- **VS Code settings:** Editor: Auto Closing Quotes and Auto Closing Brackets both set to `never`. The quotes setting fixed a stray `"` at the end of one line.
- **Focus.** Typer types into whichever window has focus. Click into the editor before every tap, and touch nothing until the terminal prints `done`. Clicking the Claude chat mid-block sent half the text there; run typer in a separate terminal window, not VS Code's own.
- **Saving.** Typing does not save: Ctrl+S on each file before running the check.
- **Rehearsal.** `git worktree add ../rehearsal <tag>`, type into that, then `diff` each file against the committed one; remove it with `git worktree remove --force ../rehearsal`. The worktree has no `.vscode/settings.json` (git-ignored), so the red lines do not show there; they will in the real folder.
- **Git pager.** `git diff` opened `less`, which ignores Ctrl+C. Fixed with `git config --global core.pager cat`.
- **Downloads.** Files sometimes take a moment to arrive: `ls -lt ~/Downloads | head` shows the newest.

### Carried forward from this chunk

- Optional: a "trace this action" toggle on the Health page so the Vue boxes light up.
- Parked: back-port the `otp` / `recovery` redaction to `/opt/websites/spadetrack`; add a one-line note to `auth/README.md` about the moved path if wanted.
- Done later, in chunk 3: the HTMX trace check and the in-page link styling.

## 3 Dec 2026: allauth session login and registration (chunk 3)

Logon A, part one: registration, email confirmation, log in, log out and a guarded Account page, on the Vue front end, using django-allauth's headless API. Planned tag: `standard-logon-3-login-register` (after the typer rehearsal). TOTP comes in a later chunk.

### Decisions

1. **django-allauth headless, browser client.** The session is a Django session cookie plus a CSRF token, so the browser holds no token in JavaScript. Pinned `django-allauth[headless]==65.23.0`, `PyJWT==2.15.1`, and the packages the extra pulls in (`cffi==2.1.1`, `cryptography==51.0.0`, `pycparser==3.12`). A clean venv built from `requirements.txt` gave the same set and `pip check` was clean.
2. **Email-only login, mandatory email confirmation** by an emailed link. No username. In development the console email backend prints the email in the Django terminal.
3. **allauth is mounted at `/api/auth/`** (endpoints under `/api/auth/browser/v1/`), so the Vite proxy needed no change. No `accounts/` include is needed without social login.
4. **Emailed links open Vue pages.** `HEADLESS_FRONTEND_URLS` is built from `FRONTEND_URL`. The verify page reads the key first (GET) and confirms only on a click (POST), so a mail scanner that opens the link cannot confirm an address. The reset-password URL is listed now for a later chunk.
5. **CSRF in the browser.** `GET /config` sets the `csrftoken` cookie; axios repeats it as `X-CSRFToken` (`xsrfCookieName: 'csrftoken'`, `xsrfHeaderName: 'X-CSRFToken'`). `validateStatus` accepts anything below 500, because allauth uses 400 and 401 as normal answers ("bad form", "one more step").
6. **`DJANGO_CSRF_TRUSTED_ORIGINS` is needed in development.** The first real browser POST was refused with "Origin checking failed - http://127.0.0.1:5274 does not match any trusted origins". `.env.example` now sets `http://localhost:5274,http://127.0.0.1:5274`. A real `.env` does not pick that up: add the line by hand.
7. **Tracing allauth.** `core/adapters.py` (`AccountAdapter`, named in `ACCOUNT_ADAPTER`) puts `@traced` on `save_user`, `send_confirmation_mail`, `confirm_email`, `authenticate`, `post_login` and `logout`, with checkpoints `user_created` and `credentials_accepted`. `clean_password` is deliberately NOT traced: the tracker hides a secret by argument name and a positional password is called `arg0`. `/api/auth/` is in `TRACKER_DEV_ANON_PREFIXES` (nobody is logged in until they finish).
8. **Router guard and menu.** `beforeEach` asks Django once who is logged in. `/account` has `requiresLogin` and sends anonymous visitors to `/login?next=/account`. Only on-site `next` paths are followed (`//evil` is ignored). Menu entries carry `show: 'guest'` or `'user'`.
9. **No account enumeration.** A second sign-up with the same address gets the same answer as a first one (tested).
10. **`AccountView` has a `v-if`.** On log out the user is cleared a moment before the router leaves the page; without the guard the page read `null.email` (found by the browser run, not by the unit tests).
11. **HTMX check.** spadetrack can trace HTMX requests with one attribute, `<body hx-headers='{"X-Tracker": "1"}'>`; the `X-Tracker-Run` id comes back in the response headers. Proved with four tests shaped like HTMX requests and by hand with the real htmx library through the Vite proxy. There is still no HTMX front end.
12. **Links styled:** links inside a page use the accent colour (visited or not) and darken on hover.
13. **Two EPCs** in `standard-logon/episodes/03-login-register/`: `epc-register-confirm.svg` and `epc-login-session.svg`, same shapes as the health-check one.
14. **Three typer scripts**, one per commit (`script-1-backend.txt` 16 blocks, `script-2-frontend.txt` 37, `script-3-links-htmx.txt` 2) and `RUNSHEET.md`. They were generated by diffing each file against its chunk-2 version, and a replay simulator proved each script reproduces the committed files exactly. Each block names its line number as well as the anchor text. New files are typed whole into an empty file.
15. **Out of scope here:** password reset, two-factor, social login.

### Commits

| Commit | What |
| --- | --- |
| `fe9933e` | Add allauth headless sign-up and login (backend, chunk 3a) |
| `6f3ab0e` | Add Vue register, verify-email, log in, account and log out pages (chunk 3b) |
| `0c16b4f` | Style in-page links and prove spadetrack can trace HTMX requests (chunk 3c) |

### Checked

- 81 tests, all passing: 64 from before, 13 in `core/tests/test_auth.py` (`SignUpTests` 4, `LoginTests` 5, `CsrfTests` 2, `TracingTests` 2) and 4 in `core/tests/test_htmx_trace.py`.
- A headless browser run against the real Django and Vite: guard redirect, weak password, unverified login refused, wrong password, emailed link, used link refused, login honouring `next`, refresh keeping the session, log out, `//evil` ignored, no JavaScript errors.
- Peter's own run in the browser: register, confirm, log in, refresh, log out, all as expected.
- Typer scripts: replayed on the chunk-2 files by the simulator (identical). NOT yet typed with the real typer.

### Gotchas met

- **Allauth emails each address at most once every three minutes**, remembered in the cache. In tests the cache outlives a test, so the tests clear it first. In production with several workers the cache must be shared (Redis), or the limits apply per worker.
- **allauth sends the confirmation email after the database commit.** Django's `TestCase` never commits, so the tests wrap sign-up in `captureOnCommitCallbacks(execute=True)`.
- **Debian's `pip` refuses to install into the system Python** ("externally managed"). Activate the project venv first: `source ../.venv/bin/activate` from `backend`.
- **A downloaded dotfile (`.env.example`) did not arrive.** Send it under a plain name and `mv` it to the dotted name.
- **Trace fields:** the traced function's name is stored in `RuntimeEvent.qualname`; `label` holds checkpoint names.
- **Playwright and the venv:** Playwright is installed for the system Python, so run browser scripts outside the activated venv.

### Typer rehearsal: what went wrong the first time (Peter, 3 Dec) and the fixes

- Part 1 of the rehearsal reproduced all six back-end files exactly (`diff` printed only `finished`) after the fixes below. The mistakes were in the instructions and the setup, not in the scripts.
- **Enter then Backspace for the first block** is for a file that auto-indents. In `requirements.txt` the Backspace removed the new line again. Now: Enter once for that file.
- **Typing into the wrong file.** Blocks are typed wherever the cursor is. The run sheet table now says "(open it first)" at every change of file.
- **Pressing Enter before a tap** gave blank lines. Typer opens the new line itself.
- **Red-line pairs.** If the line is not fully selected when you tap, the red text goes on the end of the line (or half the line is left behind). Select with Home then Shift+End, check the shading covers the whole line, and click nothing afterwards.
- **Focus.** Clicking in the Claude chat during a long block sent the rest of the block there and left corrupted lines. Ask questions after `done`. One block can be retyped on its own: `awk '/^\[\[(code|overwrite)\]\]$/{n++} n==N' script > /tmp/blockN.txt`.
- **Trailing indent in a new Python file.** The typed final newline left VS Code's auto-indent (eight spaces) and then, once trimmed, no final newline. Fix: turn on **Files: Insert Final Newline**, and the scripts now type new `.py` files without the last `[[break]]`; Ctrl+S adds the newline.
- **Open the top folder** in VS Code (the repository or the rehearsal copy), not `backend`: the red lines come from the top-level `.vscode`.
- **A stale `/home/websites/rehearsal` folder** blocked `git worktree add` ("already exists"). Move it aside.

### Second rehearsal (12 Dec): all three scripts proven, with hand fixes

Run in a fresh `git worktree` of `standard-logon-2-spadetrack` at `/home/websites/rehearsal`, with `.vscode` copied into its top folder. Final `diff` of every file against the committed one printed only `finished`.

- **Script 1 (back end): exact, after one repair.** Block 5 (the accounts section) was tapped while the cursor was in the `MIDDLEWARE` list, and my instruction had not made clear which line to start from. Repair: delete the misplaced text, check `git diff` shows only block 3's lines, extract the remaining blocks (`awk ... n>=4`) and restart typer there. A restarted run counts from 1, so it is three behind the run sheet, and its first block needs an opening Enter (and Backspace in an auto-indenting file).
- **Script 2 (front end): needed hand fixes.** Found by the `diff` loop, not by eye:
  - blank first line in every new file except the first block of the run;
  - a stray closing `-->` at the end of `AccountView.vue` (VS Code adds its own when `<!--` is typed);
  - autocomplete turned `@/api/auth.js` into `@/api/AuthenticatorAssertionResponse.js` in two files (the `.` is a commit character). Cure: Accept Suggestion On Commit Character off, On Enter off;
  - seven closing lines had lost two spaces of indent (`} catch {`, `} finally {`, `}` in three views, `</section>` in three views, `),` in `App.vue`, `.map(...)` in `router.js`);
  - an extra `>` at the end of the `RouterLink` line in `App.vue`;
  - `router.js` and `style.css` looked wrong at first only because they were not saved (Ctrl+S).
- **Script 3 (HTMX test and link rule): exact.**
- **Reading `diff`:** `57a58,62` means "after line 57 of the first file add lines 58 to 62 of the second"; `<` lines are only in the first file, `>` only in the second, `c` is a change.
- **Two copies of some files.** The old hand-built `auth/` folder has its own `auth.js`; one run started by looking at that one. Collapse `auth` in the tree and check the breadcrumb.
- **Typer, read from `typer.py`:** before each typed line (except the very first of a run) it sends Escape, Enter, Shift+Home, then types the line with its leading spaces over the selection. That explains the blank first line in a new file (typer opens a new line even in an empty file). The lost indents are not explained: the theory is that VS Code re-indents a line when its first typed character is a closing bracket or tag. Untested fixes to try: `"editor.autoIndent": "none"` and `"editor.formatOnType": false` in `.vscode/settings.json`; and a `[[new]]` tag in typer (like `[[overwrite]]`, no leading Enter) so new files start clean.

### Typer fixes tested (12 Dec, after the tag)

- **`"editor.autoIndent": "none"` (plus `"editor.formatOnType": false`) fixes the lost indents.** Retyped `RegisterView.vue` into the rehearsal copy with the setting on: the only `diff` line left was a dropped keystroke (`emai`), so all four indents that had been lost came out right. Checked on one file only.
- **`[[new]]` tag added to `/home/utilities/typer/typer.py`** (backup `typer.py.bak3`). Tested with a two-block script: the block after the first typed into an empty file with no blank first line and its leading spaces intact. The generator (`mkscript.py`) now writes `[[new]]` for new files and the three scripts were regenerated; the replay simulator still reproduces every file. The regenerated scripts have not yet been typed with the real typer.
- **Typing went into the chat window** once, because focus was in the chat box when the tap came. Ctrl+C in the typer terminal stops it. Click into the editor first.
- **A dropped keystroke** (`emai`) was seen once. The `diff` catches it.
- `TYPER.md` added: how typer works, the format, the recipes, a symptom table and recovery recipes.

### Regenerated script 2 proven (12 Dec, evening)

Fresh worktree of `standard-logon-2-spadetrack`, patched typer, `autoIndent` none. The whole of script 2 matched the committed files after two hand fixes (the two `.vue` quirks below) and one accidental paste of mine (Ctrl+V of `auth.js` into `VerifyEmailView.vue`, retyped from its block).

- **Settled:** no blank first line in any new file (`[[new]]`); no lost indents (`autoIndent` none); no autocomplete filename changes (commit-character setting).
- **Not fixed, now marked in the run sheet at their blocks:** the extra `>` at the end of the `RouterLink` line (block 36, seen twice) and the stray `-->` after the `<!--` comment in `AccountView.vue` (block 6). `autoSurround: never` was tried for the `>` and did not help.
- **Extract command:** the `awk` tag pattern must include `new` (`code|overwrite|new`) or `[[new]]` blocks are skipped. Fixed in the run sheet and `TYPER.md`.
- **Typer counter after a restart:** run sheet block minus the number skipped. I gave one wrong label mid-run; go by the block number and the file.
- Scripts 1 and 3 regenerated but not retyped with `[[new]]` (the two new Python files in script 1, one in script 3).

### Typer: block replace (13 Dec)

New tag `[[replace:N]]`: the cursor goes on the first old line, typer presses Ctrl+L N times (Expand Line Selection), waits 1.5 seconds so the viewer sees the highlighted lines (`--replace-delay`, Space skips), types the block over the selection with no opening Enter, then presses Enter because the selection swallowed the line break. A bare `[[replace:N]]` deletes N lines (Ctrl+L, then Delete). Installed on the laptop (backups `typer.py.bak4` before the tag, `typer.py.bak5` before the delay).

- Tested in a scratch file (`/tmp/rt`), first without and then with the delay and a red selection colour: replace 4 lines with 1, replace 1 with 1, delete 2. Matched the expected file exactly both times. Peter's verdict on 1.5 seconds: right. (One apparent failure was a missed tap, not a fault.)
- Red selection colour (`editor.selectionBackground`) proven in the scratch folder only; not yet in the tutorial's `.vscode/settings.json`.
- Correction to something I said on 12 Dec: `[[overwrite]]` already replaced a multi-line selection if you selected it by hand. `[[replace:N]]` just does the selecting.
- Not yet tried: with `[[pause:N]]` active, in a `.vue` file, or N bigger than the lines left in the file.
- The `awk` extract commands in the run sheet and `TYPER.md` now include `replace:N`.
- The script generator still writes red-line pairs and `DELETE` markers. Teaching it to write `[[replace:N]]` is the next typer job.

### Still to do for this chunk

- Optional: retype the new Python files of scripts 1 and 3 (three files) with `[[new]]` to prove them. Look at the Vue and HTML extension settings for the extra `>` and the stray `-->`.
- Tag `standard-logon-3-login-register` and push the tag.

### Next

- TOTP with `allauth.mfa` (logon A, part two). Then logon B (JWT + TOTP, an assembled pattern, to be said so on camera). Then the HTMX front end, then React if interest justifies it.
- Deployment episodes. Add a post-quantum TLS check to the TLS episode (OpenSSL 3.5 or later, nginx built against it, the hybrid X25519MLKEM768 group, verify the negotiation). Not app code, and no custom encryption: the "standard tools" rule holds. The real link to app code is the JWT signature algorithm in logon B. Do not claim "quantum-safe".
- Production notes: shared cache for allauth rate limits; set `DJANGO_CSRF_TRUSTED_ORIGINS` to the real https address.
