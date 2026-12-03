"""
Registration and login, through django-allauth's JSON API.

These tests do what the Vue pages do: talk to /api/auth/browser/v1/... with
JSON. Between them they follow one person from "no account" to "logged out
again", and check the two things that matter most for a login system:
nothing works without the CSRF token, and no secret is ever written to a trace.
"""
import json
import re
from urllib.parse import unquote

from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase as DjangoTestCase, override_settings

from tracker.models import RuntimeEvent, TraceRun
from tracker.tests import ANON, FAKE_PASSWORD, ON



class TestCase(DjangoTestCase):
    """allauth limits how often it emails one address (one every three
    minutes) and remembers that in the cache. The cache outlives a single
    test, so each test starts with it empty."""

    def setUp(self):
        super().setUp()
        cache.clear()


BASE = "/api/auth/browser/v1"
EMAIL = "learner@example.com"
PASSWORD = FAKE_PASSWORD


def post(client, path, data, **extra):
    return client.post(BASE + path, json.dumps(data), content_type="application/json", **extra)


def sign_up(client, email=EMAIL, password=PASSWORD, **extra):
    # allauth sends the email once the database transaction commits. A test
    # wraps everything in a transaction that never commits, so we ask Django to
    # run those "after commit" steps for us.
    with DjangoTestCase.captureOnCommitCallbacks(execute=True):
        return post(client, "/auth/signup", {"email": email, "password": password}, **extra)


def key_from_email():
    """The verification key from the last email, as the Vue page receives it."""
    body = mail.outbox[-1].body
    match = re.search(r"/account/verify-email/(\S+)", body)
    return unquote(match.group(1))


def verify(client, key):
    return post(client, "/auth/email/verify", {"key": key})


class SignUpTests(TestCase):
    def test_sign_up_sends_a_verification_email_and_does_not_log_in(self):
        response = sign_up(self.client)
        # 401 is allauth's way of saying "not logged in yet: one step left".
        self.assertEqual(response.status_code, 401)
        flows = response.json()["data"]["flows"]
        pending = [f for f in flows if f["id"] == "verify_email" and f.get("is_pending")]
        self.assertTrue(pending)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [EMAIL])

    def test_the_emailed_link_opens_a_vue_page(self):
        sign_up(self.client)
        self.assertIn("http://localhost:5274/account/verify-email/", mail.outbox[0].body)

    def test_a_weak_password_is_refused(self):
        response = sign_up(self.client, password="123")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"][0]["param"], "password")

    def test_signing_up_twice_looks_the_same_from_outside(self):
        """No account enumeration: a stranger can't learn who is registered."""
        first = sign_up(self.client)
        second = sign_up(Client())
        self.assertEqual(first.status_code, second.status_code)
        self.assertEqual(first.json()["data"]["flows"], second.json()["data"]["flows"])


class LoginTests(TestCase):
    def setUp(self):
        super().setUp()
        sign_up(self.client)
        self.key = key_from_email()

    def test_login_is_refused_until_the_email_is_verified(self):
        response = post(Client(), "/auth/login", {"email": EMAIL, "password": PASSWORD})
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("user", response.json().get("data", {}))

    def test_verifying_the_email_does_not_log_in(self):
        response = verify(self.client, self.key)
        self.assertEqual(response.status_code, 401)
        session = self.client.get(BASE + "/auth/session")
        self.assertEqual(session.status_code, 401)

    def test_full_cycle_sign_up_verify_log_in_session_log_out(self):
        verify(self.client, self.key)

        login = post(self.client, "/auth/login", {"email": EMAIL, "password": PASSWORD})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()["data"]["user"]["email"], EMAIL)

        session = self.client.get(BASE + "/auth/session")
        self.assertEqual(session.status_code, 200)
        self.assertEqual(session.json()["data"]["user"]["email"], EMAIL)

        logout = self.client.delete(BASE + "/auth/session")
        self.assertEqual(logout.status_code, 401)
        self.assertEqual(self.client.get(BASE + "/auth/session").status_code, 401)

    def test_a_wrong_password_is_refused(self):
        verify(self.client, self.key)
        response = post(Client(), "/auth/login", {"email": EMAIL, "password": "not-the-password"})
        self.assertEqual(response.status_code, 400)

    def test_the_verify_page_can_read_the_key_before_confirming(self):
        response = self.client.get(BASE + "/auth/email/verify", HTTP_X_EMAIL_VERIFICATION_KEY=self.key)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["email"], EMAIL)


class CsrfTests(TestCase):
    def test_a_post_without_the_csrf_token_is_refused(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(sign_up(client).status_code, 403)

    def test_config_hands_out_the_csrf_cookie_and_then_the_post_works(self):
        client = Client(enforce_csrf_checks=True)
        client.get(BASE + "/config")
        token = client.cookies["csrftoken"].value
        response = sign_up(client, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 401)  # signed up, verification pending


@override_settings(DEBUG=True, TRACKER_ENABLED=True)
class TracingTests(TestCase):
    def test_a_traced_sign_up_and_login_show_the_steps(self):
        sign_up(self.client, **ON, **ANON)
        verify(self.client, key_from_email())
        post(self.client, "/auth/login", {"email": EMAIL, "password": PASSWORD}, **ON, **ANON)

        names = set(RuntimeEvent.objects.values_list("qualname", flat=True))
        self.assertIn("Sign up: save user", names)
        self.assertIn("Log in: check credentials", names)
        self.assertEqual(TraceRun.objects.count(), 2)

    def test_no_password_email_key_or_session_is_ever_stored_in_a_trace(self):
        sign_up(self.client, **ON, **ANON)
        key = key_from_email()
        verify(self.client, key)
        post(self.client, "/auth/login", {"email": EMAIL, "password": PASSWORD}, **ON, **ANON)

        stored = ""
        for event in RuntimeEvent.objects.all():
            stored += json.dumps(
                {f.name: str(getattr(event, f.name)) for f in event._meta.fields}
            )
        for run in TraceRun.objects.all():
            stored += json.dumps({f.name: str(getattr(run, f.name)) for f in run._meta.fields})
        self.assertGreater(len(stored), 100)  # we really did look at something
        self.assertNotIn(PASSWORD, stored)
        self.assertNotIn(key, stored)
        self.assertNotIn(self.client.cookies["sessionid"].value, stored)
