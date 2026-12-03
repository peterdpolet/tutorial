# Run sheet: 03-login-register

Three scripts, one per commit of the chunk. The setup and the way a block lands are the same as in `02-spadetrack-hook`; only the tables differ.

| Script | Folder to start typer from | Commit it recreates |
| --- | --- | --- |
| `script-1-backend.txt` (16 blocks) | this folder | `fe9933e` allauth in the back end |
| `script-2-frontend.txt` (37 blocks) | this folder | `6f3ab0e` Vue pages |
| `script-3-links-htmx.txt` (2 blocks) | this folder | `0c16b4f` link styling and the HTMX test |

## Before you start

1. VS Code: set **Editor: Auto Closing Quotes** and **Editor: Auto Closing Brackets** to **never**.
2. VS Code, new for this chunk because part 2 types `.vue` files full of tags: turn **Html: Auto Closing Tags** off (search "auto closing tags" in Settings), and check `.vue` files are not getting a closing tag added when you type `>`. If a typed file comes out with doubled closing tags, this setting is the cause.
3. Caps Lock off, Tab Moves Focus off (Ctrl+M toggles it).
4. Start typer from this folder with the separator switched off, in a separate terminal window (not VS Code's own):

```
python3 /home/utilities/typer/typer.py --no-block-separator script-1-backend.txt
```

5. Click into the editor before every tap, and touch nothing until typer prints `done`. Save each file with Ctrl+S as you finish with it.

## How a block lands

A code block: put the cursor at the END of the line named in the table (click the line, press End), then tap Right Ctrl. Typer opens a new line below and types there. The tables give a line number as well as the text, because lines such as `]` and `}` appear many times in a file. The numbers are for the file as it looks when you reach that block (everything above it is already typed).

A red-line pair: select the line (Home, Shift+End), tap, and the old line comes back in red. Select it again, tap, and the new line replaces it.

A new file: create it empty, click in, tap. The first block of a run is the one exception for existing files: press Enter once yourself, then Backspace once, then tap. (Script 1 starts that way. Scripts 2 and 3 start with a new empty file, so they need neither.)

## Reset and rehearsal

Rehearse in a clean copy of the chunk-2 tag, with absolute paths (a relative `../rehearsal` from this folder ends up inside the repository):

```
git -C /home/websites/tutorial_final worktree add /home/websites/rehearsal standard-logon-2-spadetrack
```

Copy the editor settings in (they are git-ignored, and the red lines need them), then open `/home/websites/rehearsal` in VS Code:

```
cp -r /home/websites/tutorial_final/.vscode /home/websites/rehearsal/
```

In a rehearsal skip the TERMINAL steps: everything is already installed. Remove the copy afterwards:

```
git -C /home/websites/tutorial_final worktree remove --force /home/websites/rehearsal
```

# Part 1: back end (script 1)

`standard-logon/backend/`. After block 2 run `pip install -r requirements.txt`.

| # | File | Where the cursor goes | Types |
| --- | --- | --- | --- |
| 1 | `backend/requirements.txt` | end of line 1: `asgiref==3.13.0` | `cffi==2.1.1` (2 lines) |
| 2 | `backend/requirements.txt` | end of line 4: `Django==5.2.19` | `django-allauth[headless]==65.23.0` (3 lines) |
| T | TERMINAL | | `pip install -r requirements.txt` (in the activated `.venv`), then `pip check` should say `No broken requirements found.` |
| 3 | `backend/config/settings.py` | end of line 79: `"django.contrib.staticfiles",` | `"allauth",           # django-allauth: registr...` (3 lines) |
| 4 | `backend/config/settings.py` | end of line 96: `"django.contrib.messages.middleware.MessageMid...` | `"allauth.account.middleware.AccountMiddleware"...` |
| 5 | `backend/config/settings.py` | the empty line 183 | `# --- Accounts (django-allauth) --------------...` (35 lines) |
| 6 | `backend/config/settings.py` | line 234: `# health check needs no login, so it is the fi...` | the old line back in red |
| 7 | `backend/config/settings.py` | line 234 | the new line: `# health check needs no login, and neither do ...` |
| 8 | `backend/config/settings.py` | end of line 234: `# health check needs no login, and neither do ...` | `# nobody is logged in until they have finished...` |
| 9 | `backend/config/settings.py` | line 236: `TRACKER_DEV_ANON_PREFIXES = ["/api/health/"]` | the old line back in red |
| 10 | `backend/config/settings.py` | line 236 | the new line: `TRACKER_DEV_ANON_PREFIXES = ["/api/health/", "...` |
| 11 | `backend/config/urls.py` | end of line 10: `path("api/", include("core.urls")),` | `# django-allauth's JSON API: sign-up, log-in, ...` (3 lines) |
| 12 | `backend/.env.example` | end of line 12: `# DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1` | `# The Vue pages are served from port 5274 whil...` (4 lines) |
| 13 | `backend/.env.example` | line 17: `# DJANGO_CSRF_TRUSTED_ORIGINS=https://example....` | the old line back in red |
| 14 | `backend/.env.example` | line 17 | the new line: `DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:5...` |
| T | TERMINAL | | `echo 'DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:5274,http://127.0.0.1:5274' >> .env` (your real `.env` is ignored by git, so the example file change does not reach it) |
| 15 | `backend/core/adapters.py` | new file | the whole file (47 lines) |
| 16 | `backend/core/tests/test_auth.py` | new file | the whole file (173 lines) |
| T | TERMINAL | | `python manage.py migrate` (creates the allauth tables), then `python manage.py test -v 2`: **77 tests, OK** |

Check after a rehearsal (one line; only `finished` means a perfect run):

```
for f in requirements.txt config/settings.py config/urls.py .env.example core/adapters.py core/tests/test_auth.py; do diff /home/websites/rehearsal/standard-logon/backend/$f /home/websites/tutorial_final/standard-logon/backend/$f; done; echo finished
```

# Part 2: front end (script 2)

`standard-logon/frontend/`. Create the `src/stores` folder first (`mkdir src/stores`).

| # | File | Where the cursor goes | Types |
| --- | --- | --- | --- |
| 1 | `frontend/src/api/auth.js` | new file | the whole file (78 lines) |
| 2 | `frontend/src/stores/session.js` | new file | the whole file (27 lines) |
| 3 | `frontend/src/views/RegisterView.vue` | new file | the whole file (61 lines) |
| 4 | `frontend/src/views/VerifyEmailView.vue` | new file | the whole file (64 lines) |
| 5 | `frontend/src/views/LoginView.vue` | new file | the whole file (64 lines) |
| 6 | `frontend/src/views/AccountView.vue` | new file | the whole file (22 lines) |
| 7 | `frontend/src/router.js` | line 3: `// follows. Pages that do not exist yet use St...` | the old line back in red |
| 8 | `frontend/src/router.js` | line 3 | the new line: `// follows. `show` limits a menu entry to peop...` |
| 9 | `frontend/src/router.js` | line 4: `// that will build the real one.` | the old line back in red |
| 10 | `frontend/src/router.js` | line 4 | the new line: `// or logged in ('user'); `requiresLogin` send...` |
| 11 | `frontend/src/router.js` | end of line 8: `import FlowView from '@/views/FlowView.vue'` | `import LoginView from '@/views/LoginView.vue'` (3 lines) |
| 12 | `frontend/src/router.js` | line 12: `import StubView from '@/views/StubView.vue'` | the old line back in red |
| 13 | `frontend/src/router.js` | line 12 | the new line: `import AccountView from '@/views/AccountView.v...` |
| 14 | `frontend/src/router.js` | end of line 12: `import AccountView from '@/views/AccountView.v...` | `import { loadSession, session } from '@/stores...` |
| 15 | `frontend/src/router.js` | line 20: `component: StubView,` | the old line back in red |
| 16 | `frontend/src/router.js` | line 20 | the new line: `component: LoginView,` |
| 17 | `frontend/src/router.js` | line 21: `meta: { label: 'Log in', title: 'Log in', epis...` | the old line back in red |
| 18 | `frontend/src/router.js` | line 21 | the new line: `meta: { label: 'Log in', show: 'guest' },` |
| 19 | `frontend/src/router.js` | line 26: `component: StubView,` | the old line back in red |
| 20 | `frontend/src/router.js` | line 26 | the new line: `component: RegisterView,` |
| 21 | `frontend/src/router.js` | line 27: `meta: { label: 'Register', title: 'Register', ...` | the old line back in red |
| 22 | `frontend/src/router.js` | line 27 | the new line: `meta: { label: 'Register', show: 'guest' },` |
| 23 | `frontend/src/router.js` | end of line 28: `},` | `// The page the emailed link opens. No menu en...` (2 lines) |
| 24 | `frontend/src/router.js` | line 34: `component: StubView,` | the old line back in red |
| 25 | `frontend/src/router.js` | line 34 | the new line: `component: AccountView,` |
| 26 | `frontend/src/router.js` | line 35: `meta: { label: 'Account', title: 'Your account...` | the old line back in red |
| 27 | `frontend/src/router.js` | line 35 | the new line: `meta: { label: 'Account', show: 'user', requir...` |
| 28 | `frontend/src/router.js` | line 45: `.map((route) => ({ name: route.name, path: rou...` | the old line back in red |
| 29 | `frontend/src/router.js` | line 45 | the new line: `.map((route) => ({ name: route.name, path: rou...` |
| 30 | `frontend/src/router.js` | line 47: `export default createRouter({` | the old line back in red |
| 31 | `frontend/src/router.js` | line 47 | the new line: `const router = createRouter({` |
| 32 | `frontend/src/router.js` | the empty line 51 | `// Runs before every page change. The first ti...` (17 lines) |
| 33 | `frontend/src/App.vue` | end of line 1: `<script setup>` | `import { computed } from 'vue'` |
| 34 | `frontend/src/App.vue` | end of line 3: `import { menuItems } from '@/router.js'` | `import { session } from '@/stores/session.js'` (8 lines) |
| 35 | `frontend/src/App.vue` | line 19: `<RouterLink v-for="item in menuItems" :key="it...` | the old line back in red |
| 36 | `frontend/src/App.vue` | line 19 | the new line: `<RouterLink v-for="item in visibleItems" :key=...` |
| 37 | `frontend/src/style.css` | the empty line 99 | `/* Forms (log in, register) */` (18 lines) |
| T | TERMINAL | | `npm run dev` in `frontend`, Django running in another terminal (`python manage.py runserver 8201` in `backend`). Walk through: Register, copy the link from the Django terminal, Confirm, Log in, refresh, Log out. |

Check after a rehearsal. `style.css` is left out here because it gets its last change in part 3:

```
for f in src/api/auth.js src/stores/session.js src/views/RegisterView.vue src/views/VerifyEmailView.vue src/views/LoginView.vue src/views/AccountView.vue src/router.js src/App.vue; do diff /home/websites/rehearsal/standard-logon/frontend/$f /home/websites/tutorial_final/standard-logon/frontend/$f; done; echo finished
```

# Part 3: link styling and the HTMX check (script 3)

Start from this folder. Block 1 is in `backend`, block 2 in `frontend`.

| # | File | Where the cursor goes | Types |
| --- | --- | --- | --- |
| 1 | `backend/core/tests/test_htmx_trace.py` | new file | the whole file (85 lines) |
| 2 | `frontend/src/style.css` | end of line 56: `main { padding-top: 2rem; padding-bottom: 2rem...` | `/* Links inside a page. The menu links above h...` (5 lines) |
| T | TERMINAL | | `python manage.py test` in `backend`: **81 tests, OK** |

Check after a rehearsal (this also covers `style.css`, now complete):

```
for f in backend/core/tests/test_htmx_trace.py frontend/src/style.css; do diff /home/websites/rehearsal/standard-logon/$f /home/websites/tutorial_final/standard-logon/$f; done; echo finished
```

What to say about the HTMX test: it proves spadetrack can follow HTMX requests. `<body hx-headers='{"X-Tracker": "1"}'>` adds the tracker header to every request HTMX makes, and the `X-Tracker-Run` id comes back in the response headers. No HTMX front end exists yet; that is a later chunk.
