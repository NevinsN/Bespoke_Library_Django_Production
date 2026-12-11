"""The admin uses the same sign-in as the rest of the site."""

import pytest
from django.utils import timezone

from accounts.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin():
    return User.objects.create_user("Wren", is_staff=True)


def test_signed_out_people_go_to_our_sign_in_and_back(client):
    reply = client.get("/admin/")
    assert reply["Location"] == "/admin/login/?next=/admin/"
    assert client.get(reply["Location"])["Location"] == "/sign-in/?next=/admin/"


def test_admins_can_open_it(client, admin):
    client.force_login(admin)
    assert client.get("/admin/").status_code == 200
    assert client.get("/admin/login/")["Location"] == "/admin/"


def test_ordinary_people_get_a_404(client):
    client.force_login(User.objects.create_user("Heron"))
    assert client.get("/admin/", follow=True).status_code == 404


def test_suspended_admins_get_a_404(client, admin):
    admin.suspended_at = timezone.now()
    admin.save()
    client.force_login(admin)
    assert client.get("/admin/", follow=True).status_code == 404


def test_signing_out_of_the_admin_signs_out_of_the_site(client, admin, settings):
    settings.OIDC_CLIENT_ID = ""  # No provider here. test_sign_in.py covers that part.
    client.force_login(admin)
    assert client.get("/admin/logout/").status_code == 405
    assert client.post("/admin/logout/")["Location"] == "/"
    assert client.get("/").context["user"].is_anonymous


def test_there_are_no_password_pages(client, admin):
    client.force_login(admin)
    assert client.get("/admin/password_change/").status_code == 404
    assert b"password" not in client.get("/admin/").content.lower()
