#!/usr/bin/env bash
# Starts the container image the way the live site runs, and checks that it works.
# Usage: bash scripts/check-container.sh IMAGE
set -euo pipefail

image=$1
# Git Bash on Windows rewrites paths like /tmp unless told not to.
docker() { MSYS_NO_PATHCONV=1 command docker "$@"; }
fail() { echo "FAILED: $1"; docker logs "$container" 2>&1 | tail -30; exit 1; }

# Invented values. The limits match Azure's: a quarter of a CPU and 0.5 GB.
container=$(docker run --detach --publish 127.0.0.1::8000 \
  --cpus 0.25 --memory 512m --read-only --tmpfs /tmp --cap-drop ALL \
  --env SECRET_KEY=invented-for-this-check-abcdefghijklmnopqrstuvwxyz0123456789 \
  --env ALLOWED_HOSTS=books.example.com \
  --env CSRF_TRUSTED_ORIGINS=https://books.example.com \
  --env DATABASE_URL=postgres://user:pass@db.invalid/name \
  --env OIDC_ISSUER=https://login.example.com/ \
  --env OIDC_CLIENT_ID=check --env OIDC_CLIENT_SECRET=check \
  "$image")
trap 'docker rm --force "$container" >/dev/null' EXIT

address=http://$(docker port "$container" 8000/tcp | head -n 1)
# Ask the way Azure's proxy does: plain HTTP, with headers describing the visitor.
ask() { curl --silent --show-error --max-time 20 --header "Host: books.example.com" "$@"; }
https=(--header "X-Forwarded-Proto: https")

for _ in $(seq 60); do
  ask "${https[@]}" --output /dev/null "$address/" 2>/dev/null && break
  sleep 1
done

page=$(ask "${https[@]}" --fail "$address/") || fail "the home page doesn't load"
grep --quiet "Bespoke Library" <<<"$page" || fail "the home page has the wrong contents"
echo "ok: the home page loads"

status=$(ask --output /dev/null --write-out "%{http_code} %{redirect_url}" "$address/")
[ "$status" = "301 https://books.example.com/" ] || fail "HTTP isn't redirected to HTTPS: $status"
echo "ok: HTTP is redirected to HTTPS"

css=$(docker exec "$container" python -c "
import django; django.setup()
from django.contrib.staticfiles.storage import staticfiles_storage as files
print(files.url('admin/css/base.css'))")
headers=$(ask "${https[@]}" --fail --output /dev/null --dump-header - "$address$css") || fail "$css doesn't load"
grep --quiet --ignore-case "^content-type: text/css" <<<"$headers" || fail "$css isn't CSS"
grep --quiet --ignore-case "^cache-control:.*immutable" <<<"$headers" || fail "$css isn't cached"
echo "ok: the admin's styles load"

[ "$(docker exec "$container" id -u)" = 10001 ] || fail "it isn't running as the app user"
if docker exec "$container" sh -c 'touch /app/config/x' 2>/dev/null; then fail "it can change its own code"; fi
echo "ok: it runs as a limited user"

found=$(docker exec "$container" sh -c 'ls -d /app/.env* /app/.git /app/docs /app/tests 2>/dev/null' || true)
[ -z "$found" ] || fail "the image contains files it shouldn't: $found"
echo "ok: no secrets, history or tests in the image"

docker exec "$container" python manage.py check --deploy --fail-level WARNING >/dev/null || fail "Django's deployment check"
echo "ok: Django's deployment check is clean"
