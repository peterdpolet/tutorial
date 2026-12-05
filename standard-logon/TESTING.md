# How the tests are written

This is the method behind `backend/core/tests/` and `backend/tracker/tests.py`. It is a habit written down, not a framework: follow it for each new chunk.

## 1. Start from the EPC, not the code

Each tutorial chunk has an EPC diagram (event, process, condition). Every outcome on the diagram becomes one test. Ask of each box and each branch: "what would a user see if this went right, and if it went wrong?" Write that as a sentence, and the sentence becomes the test name.

Good names read as claims, and you can say them aloud on camera:

- `test_login_is_refused_until_the_email_is_verified`
- `test_a_post_without_the_csrf_token_is_refused`

Poor names describe code: `test_login_view`, `test_adapter`.

## 2. One behaviour per test

One test proves one claim. If the name needs "and", split it. The exception is the full-cycle test (sign up, verify, log in, session, log out), which is deliberately a single story so the whole path is checked end to end.

## 3. Go through the front door

Tests use Django's test client against the real URLs, with real headers, cookies and JSON. They do not call adapters or services directly. That is what the browser does, so a pass means the browser flow works. The one exception is a service-layer unit (the health service), which is tested on its own as well as through its view.

## 4. One file per feature, one class per part of the flow

| File | Classes | Part of the flow |
|---|---|---|
| `core/tests/test_auth.py` | `SignUpTests`, `LoginTests`, `CsrfTests`, `TracingTests` | Register and confirm, log in and session, CSRF, what spadetrack records |
| `core/tests/test_htmx_trace.py` | `HtmxTraceTests` | HTMX requests are traced with one header |
| `core/tests/test_health.py` | service and view tests | Health check, with and without the database |
| `tracker/tests.py` | middleware, read API, policy, prune, armed trigger, graph, dev-authorise, anonymous register | spadetrack itself |

## 5. EPC to test map (chunk 3)

| Step on the diagram | Test |
|---|---|
| Sign up with email and password | `SignUpTests.test_sign_up_sends_a_verification_email_and_does_not_log_in` |
| Password too weak | `SignUpTests.test_a_weak_password_is_refused` |
| Same email again | `SignUpTests.test_signing_up_twice_looks_the_same_from_outside` |
| Link in the email | `SignUpTests.test_the_emailed_link_opens_a_vue_page` |
| Verify page reads the key | `LoginTests.test_the_verify_page_can_read_the_key_before_confirming` |
| Confirm the email | `LoginTests.test_verifying_the_email_does_not_log_in` |
| Log in before confirming | `LoginTests.test_login_is_refused_until_the_email_is_verified` |
| Wrong password | `LoginTests.test_a_wrong_password_is_refused` |
| The whole path | `LoginTests.test_full_cycle_sign_up_verify_log_in_session_log_out` |
| Browser must send the CSRF token | `CsrfTests.test_a_post_without_the_csrf_token_is_refused` |
| `GET /config` hands out the cookie | `CsrfTests.test_config_hands_out_the_csrf_cookie_and_then_the_post_works` |
| spadetrack shows the steps | `TracingTests.test_a_traced_sign_up_and_login_show_the_steps` |
| No secret reaches a trace | `TracingTests.test_no_password_email_key_or_session_is_ever_stored_in_a_trace` |
| HTMX request traced | `HtmxTraceTests.test_an_htmx_fragment_request_is_traced` |
| HTMX without the header | `HtmxTraceTests.test_an_htmx_request_without_the_header_is_not_traced` |
| Refused form still traced | `HtmxTraceTests.test_a_refused_form_is_still_traced` |
| HTMX password not stored | `HtmxTraceTests.test_a_posted_password_never_reaches_a_stored_trace` |

## 6. Patterns that came from allauth

- **Email is sent after the commit.** Wrap sign-up in `captureOnCommitCallbacks(execute=True)` or `mail.outbox` stays empty.
- **Rate limit lives in the cache.** Allauth allows one confirmation email per address per 3 minutes, and the cache outlives a test. The base `TestCase` in `test_auth.py` clears it in `setUp`. Without that, the second test sees no email.
- **401 and 400 are normal answers.** 401 means "one step left" (for example verify email). Assert on status and body, not on exceptions.
- **Find a trace by the function name.** Traced function names are stored in `RuntimeEvent.qualname`.
- **Secrets audit.** One test dumps every stored field of every trace row, checks it really looked at something (`assertGreater(len(stored), 100)`), then asserts the password, key and session id are absent. The length check stops the test passing on an empty table.

## 7. Check that a test can fail

A test that cannot fail proves nothing. After writing a test, break the thing it guards (remove the CSRF header, skip the cache clear, trace `clean_password`) and see the test go red, then put it back. This is the "Fix" step of Process Flow, Understand, Test, Fix, and it is worth showing on camera at least once per chunk. Do it by hand and note it in `LOG.md`: nothing automates it yet.

## 8. Running and reading the results

From `backend` with the venv active:

```
python manage.py test -v 2
```

`-v 2` lists every test name with OK or FAIL. Current total: 81 (chunk 3 added 17: 13 auth and 4 HTMX).
