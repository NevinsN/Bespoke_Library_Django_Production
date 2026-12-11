"""A quick check that Django, the database and a page all work together."""

import pytest
from django.db import connection


@pytest.mark.django_db
def test_database_is_postgres_18():
    with connection.cursor() as cursor:
        cursor.execute("SHOW server_version_num")
        assert int(cursor.fetchone()[0]) // 10000 == 18


@pytest.mark.django_db
def test_a_page_loads(client):
    assert client.get("/admin/login/").status_code == 200
