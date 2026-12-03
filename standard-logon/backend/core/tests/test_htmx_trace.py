"""
Can spadetrack follow an HTMX request?

HTMX makes ordinary browser requests that return a piece of HTML instead of
JSON. The tracker never looks at the view, only at the request headers, so the
question is whether HTMX can send them. It can: <body hx-headers='{"X-Tracker": "1"}'>
adds the header to every request HTMX makes. These tests make requests that
look exactly like HTMX's (the HX-Request header, an HTML answer, a form POST)
against a tiny page of their own, and check three things: the request is
traced, the answer still carries the trace id, and a password in a posted form
never reaches a stored trace.
"""
import json

from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import path

from tracker.models import RuntimeEvent, TraceRun
from tracker.tests import FAKE_PASSWORD, ON, allow_all
from tracker.tracker import checkpoint, traced

HTMX = {"HTTP_HX_REQUEST": "true"}


@traced("Render the todo fragment")
def render_item(*, text):
    checkpoint("rendered", length=len(text))
    return f"<li>{text}</li>"


@traced("Check the sign-in form")
def check_form(*, email, password):
    checkpoint("form_checked", email=email, password=password)
    return bool(email and password)


def fragment_view(request):
    # What an hx-get gets back: a piece of HTML, not a whole page.
    return HttpResponse(render_item(text="Buy milk"))


def form_view(request):
    ok = check_form(email=request.POST["email"], password=request.POST["password"])
    return HttpResponse("<p>ok</p>" if ok else "<p>no</p>", status=200 if ok else 422)


urlpatterns = [path("fragment/", fragment_view), path("form/", form_view)]


@override_settings(
    ROOT_URLCONF="core.tests.test_htmx_trace",
    MIDDLEWARE=["tracker.middleware.TrackerMiddleware"],
    TRACKER_ENABLED=True,
    TRACKER_AUTHORISE="tracker.tests.allow_all",
)
class HtmxTraceTests(TestCase):
    def test_an_htmx_fragment_request_is_traced(self):
        response = self.client.get("/fragment/", **HTMX, **ON)
        self.assertEqual(response.content, b"<li>Buy milk</li>")
        run = TraceRun.objects.get()
        self.assertEqual(response["X-Tracker-Run"], str(run.pk))
        self.assertIn("Render the todo fragment", RuntimeEvent.objects.values_list("qualname", flat=True))

    def test_an_htmx_request_without_the_header_is_not_traced(self):
        response = self.client.get("/fragment/", **HTMX)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(TraceRun.objects.count(), 0)
        self.assertNotIn("X-Tracker-Run", response)

    def test_a_refused_form_is_still_traced(self):
        """HTMX does not swap a 4xx answer into the page, so the trace is the
        only place to see what happened."""
        response = self.client.post("/form/", {"email": "", "password": FAKE_PASSWORD}, **HTMX, **ON)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(TraceRun.objects.count(), 1)

    def test_a_posted_password_never_reaches_a_stored_trace(self):
        self.client.post("/form/", {"email": "a@example.com", "password": FAKE_PASSWORD}, **HTMX, **ON)
        stored = ""
        for event in RuntimeEvent.objects.all():
            stored += json.dumps({f.name: str(getattr(event, f.name)) for f in event._meta.fields})
        self.assertGreater(len(stored), 100)
        self.assertNotIn(FAKE_PASSWORD, stored)
