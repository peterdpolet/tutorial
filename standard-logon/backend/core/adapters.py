"""
Our hook into django-allauth.

allauth does the real work of registration and login. It has a supported way
to add behaviour at each step: an "adapter" class, named in the
ACCOUNT_ADAPTER setting. Each method below calls allauth's own method with
super() and changes nothing; the only addition is @traced, so a traced request
shows these steps in order. Without a trace the decorator does nothing.

Not marked on purpose: clean_password(). The tracker hides a secret by the
NAME of the argument, and a plain positional password has no name it can
recognise. test_auth.py proves no password reaches a stored trace.
"""
from allauth.account.adapter import DefaultAccountAdapter

from tracker.tracker import checkpoint, traced


class AccountAdapter(DefaultAccountAdapter):
    @traced("Sign up: save user")
    def save_user(self, request, user, form, commit=True):
        user = super().save_user(request, user, form, commit)
        checkpoint("user_created", user_id=user.pk)
        return user

    @traced("Sign up: send confirmation email")
    def send_confirmation_mail(self, request, emailconfirmation, signup):
        return super().send_confirmation_mail(request, emailconfirmation, signup)

    @traced("Confirm email address")
    def confirm_email(self, request, email_address):
        return super().confirm_email(request, email_address)

    @traced("Log in: check credentials")
    def authenticate(self, request, **credentials):
        user = super().authenticate(request, **credentials)
        checkpoint("credentials_accepted", accepted=user is not None)
        return user

    @traced("Log in: start session")
    def post_login(self, request, user, **kwargs):
        return super().post_login(request, user, **kwargs)

    @traced("Log out")
    def logout(self, request):
        return super().logout(request)
