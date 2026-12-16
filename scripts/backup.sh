#!/usr/bin/env bash
# Backs up the database: dumps it, encrypts it, and uploads it to Cloudflare R2.
# Run nightly by .github/workflows/backup.yml.
#
# The dump goes straight from pg_dump into age, so the unencrypted copy is never
# written to disk. age encrypts it to a public key; only the private key, which
# the owner keeps offline, can decrypt it. Nothing in this job can.
#
# Every day's copy goes under daily/, and Sunday's (UTC) also under weekly/.
# The bucket's lifecycle rules delete daily/ after 7 days and weekly/ after 28,
# so this script never deletes anything.
#
# Needs these environment variables:
#   BACKUP_DATABASE_URL    the read-only bespoke_backup role's address (secret)
#   AGE_RECIPIENT          the age public key, starting age1 (not secret)
#   R2_ENDPOINT            https://ACCOUNT_ID.r2.cloudflarestorage.com (secret)
#   R2_BUCKET              the bucket's name
#   AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY   the R2 API token's keys (secret)
#   WEEKLY=true            optional: also store this copy under weekly/
set -euo pipefail

: "${BACKUP_DATABASE_URL:?is not set}" "${AGE_RECIPIENT:?is not set}"
: "${R2_ENDPOINT:?is not set}" "${R2_BUCKET:?is not set}"

# Same major version as Neon, so pg_dump understands the server.
postgres_image=${POSTGRES_IMAGE:-postgres:18}

summary() { echo "$1"; echo "$1" >> "${GITHUB_STEP_SUMMARY:-/dev/null}"; }
fail() { summary "FAILED: $1"; exit 1; }

stamp=$(date -u +%Y-%m-%dT%H%MZ)
name="bespoke-$stamp.dump.age"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# 1. Dump and encrypt. -e passes the address from this environment into the
# container without putting it on a command line. Sessions are left out: they
# are only sign-ins, useless after a restore.
docker run --rm -e BACKUP_DATABASE_URL "$postgres_image" sh -c '
  exec pg_dump --dbname="$BACKUP_DATABASE_URL" --format=custom --schema=public \
    --no-owner --no-privileges --exclude-table-data=public.django_session' \
  | age --encrypt --recipient "$AGE_RECIPIENT" > "$work/$name" \
  || fail "the dump or its encryption failed"

size=$(wc -c < "$work/$name")
# An empty database still dumps to a few kilobytes; much less means something broke.
[ "$size" -gt 2000 ] || fail "the backup is only $size bytes"

# 2. Upload. R2 doesn't accept every checksum newer AWS tools add by default.
export AWS_DEFAULT_REGION=auto
export AWS_REQUEST_CHECKSUM_CALCULATION=WHEN_REQUIRED
export AWS_RESPONSE_CHECKSUM_VALIDATION=WHEN_REQUIRED
upload() {
  aws s3api put-object --endpoint-url "$R2_ENDPOINT" --bucket "$R2_BUCKET" \
    --key "$1" --body "$work/$name" --output text --query ETag > /dev/null \
    || fail "uploading $1 failed"
  summary "Stored $1 ($size bytes)"
}

upload "daily/$name"
if [ "$(date -u +%u)" = 7 ] || [ "${WEEKLY:-}" = true ]; then
  upload "weekly/$name"
fi
