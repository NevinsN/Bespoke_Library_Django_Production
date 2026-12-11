import pytest
from django.utils import timezone

from accounts.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def wren(client):
    user = User.objects.create_user("Wren", is_staff=True)
    client.force_login(user)
    return user


def suspend(user):
    User.objects.filter(pk=user.pk).update(suspended_at=timezone.now())


def test_suspension_works_on_the_next_request(client, wren):
    assert client.get("/admin/").status_code == 200
    suspend(wren)
    reply = client.get("/admin/")
    assert reply.status_code == 403
    assert b"Your account is suspended" in reply.content
    assert "no-store" in reply["Cache-Control"]


@pytest.mark.parametrize("address", ["/", "/sign-in/", "/sign-in/username/", "/no-such-page/"])
def test_suspended_people_see_only_that_page(client, wren, address):
    suspend(wren)
    for reply in (client.get(address), client.post(address)):
        assert reply.status_code == 403
        assert b"Your account is suspended" in reply.content


def test_suspended_people_can_sign_out(client, wren, settings):
    settings.OIDC_CLIENT_ID = ""
    suspend(wren)
    assert client.post("/sign-out/")["Location"] == "/"
    assert client.get("/").status_code == 200


def test_lifting_a_suspension_works_on_the_next_request(client, wren):
    suspend(wren)
    assert client.get("/").status_code == 403
    User.objects.filter(pk=wren.pk).update(suspended_at=None)
    assert client.get("/").status_code == 200
