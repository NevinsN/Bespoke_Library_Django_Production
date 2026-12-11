import pytest
from django.contrib.auth import authenticate
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError
from django.utils import timezone

from accounts.models import Identity, User

pytestmark = pytest.mark.django_db

ISSUER = "https://login.example.com/"


@pytest.fixture
def wren():
    return User.objects.create_user("Wren")


def test_two_identities_can_belong_to_one_user(wren):
    Identity.objects.create(user=wren, issuer=ISSUER, subject="google|1")
    Identity.objects.create(user=wren, issuer=ISSUER, subject="microsoft|1")
    assert wren.identities.count() == 2


def test_one_identity_cannot_belong_to_two_users(wren):
    other = User.objects.create_user("Heron")
    Identity.objects.create(user=wren, issuer=ISSUER, subject="google|1")
    with pytest.raises(IntegrityError, match="identity_belongs_to_one_user"):
        Identity.objects.create(user=other, issuer=ISSUER, subject="google|1")


def test_same_subject_from_another_issuer_is_a_different_identity(wren):
    other = User.objects.create_user("Heron")
    Identity.objects.create(user=wren, issuer=ISSUER, subject="1")
    Identity.objects.create(user=other, issuer="https://other.example.com/", subject="1")


@pytest.mark.parametrize("field", ["email", "password"])
def test_email_and_password_are_not_stored(field):
    with pytest.raises(FieldDoesNotExist):
        User._meta.get_field(field)


def test_nobody_can_sign_in_with_a_password(wren):
    assert authenticate(username="Wren", password="anything") is None  # noqa: S106
    assert not wren.check_password("anything")
    with pytest.raises(NotImplementedError):
        wren.set_password("anything")


def test_username_is_unique_ignoring_capitals(wren):
    with pytest.raises(ValidationError, match="taken"):
        User.objects.create_user("wREN")
    # The database refuses too, even when the checks above are skipped.
    with pytest.raises(IntegrityError):
        User.objects.create(username="wREN")


@pytest.mark.parametrize("username", ["", "ab", "a" * 21, "two words", "wrén", "wren\n", "a-b"])
def test_bad_usernames_are_refused(username):
    with pytest.raises(ValidationError):
        User.objects.create_user(username)


def test_set_role_changes_only_what_was_asked(wren):
    call_command("set_role", "wren", "--admin")
    wren.refresh_from_db()
    assert (wren.is_staff, wren.is_author) == (True, False)

    call_command("set_role", "wren", "--author", "--no-admin")
    wren.refresh_from_db()
    assert (wren.is_staff, wren.is_author) == (False, True)


def test_set_role_explains_mistakes(wren):
    with pytest.raises(CommandError, match="no user called"):
        call_command("set_role", "nobody", "--admin")
    with pytest.raises(CommandError, match="Say what to change"):
        call_command("set_role", "wren")


def test_only_admins_can_open_the_admin_site(client, wren):
    client.force_login(wren)
    assert client.get("/admin/").status_code == 302

    call_command("set_role", "wren", "--admin")
    assert client.get("/admin/").status_code == 200


def test_suspended_admins_have_no_permissions(wren):
    wren.is_staff = True
    assert wren.has_perm("accounts.change_user")
    wren.suspended_at = timezone.now()
    assert not wren.has_perm("accounts.change_user")
    assert not wren.has_module_perms("accounts")
