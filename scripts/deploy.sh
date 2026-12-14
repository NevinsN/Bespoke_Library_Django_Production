#!/usr/bin/env bash
# Deploys an image to Azure: runs the migration job with it, then gives it to the app.
# If the migrations fail, it stops, and the app keeps running the old version.
# Run by .github/workflows/publish-image.yml after signing in to Azure.
# Usage: bash scripts/deploy.sh IMAGE
set -euo pipefail

image=$1
group=bespoke-library
app=bespoke-library
job=bespoke-library-migrate
job_container=migrate
app_container=bespoke-library

summary() { echo "$1"; echo "$1" >> "${GITHUB_STEP_SUMMARY:-/dev/null}"; }
fail() { summary "FAILED: $1"; exit 1; }

# 1. Migrations. The new image is given to the job for this one run only, so the
# job's stored settings, including its secret, never change.
summary "Migrating with $image"
execution=$(az containerapp job start --name "$job" --resource-group "$group" \
  --image "$image" --container-name "$job_container" --query name --output tsv)
[ -n "$execution" ] || fail "the migration job didn't start"
echo "Migration run: $execution"

# The job gives up after 600 seconds by itself, so 15 minutes is plenty.
status=""
for _ in $(seq 90); do
  status=$(az containerapp job execution show --name "$job" --resource-group "$group" \
    --job-execution-name "$execution" --query properties.status --output tsv)
  case "$status" in
    Succeeded) break ;;
    Failed | Stopped | Degraded) break ;;
  esac
  sleep 10
done
# Logs aren't saved (see 1.8c), so the error itself shows only in the job's
# Log stream while it runs. Run it by hand from the portal to see it.
[ "$status" = Succeeded ] || fail "migrations ended with status '${status:-none}'. The app still runs the old version."
summary "Migrations succeeded"

# 2. The new version. Azure keeps the old revision serving until the new one is ready.
az containerapp update --name "$app" --resource-group "$group" \
  --container-name "$app_container" --image "$image" --output none

ready=""
for _ in $(seq 60); do
  revisions=$(az containerapp show --name "$app" --resource-group "$group" \
    --query "[properties.latestRevisionName, properties.latestReadyRevisionName]" --output tsv)
  latest=$(sed -n 1p <<<"$revisions")
  ready=$(sed -n 2p <<<"$revisions")
  [ "$latest" = "$ready" ] && break
  sleep 10
done
[ "$latest" = "$ready" ] || fail "the new revision $latest didn't become ready. Check it under Revisions and replicas."
summary "New revision ready: $latest"

# 3. Check it answers. The first request may wake it, which took about 23 seconds.
host=$(az containerapp show --name "$app" --resource-group "$group" \
  --query properties.configuration.ingress.fqdn --output tsv)
page=$(curl --silent --show-error --fail --max-time 120 --retry 3 --retry-delay 10 "https://$host/") \
  || fail "the home page doesn't load"
grep --quiet "Bespoke Library" <<<"$page" || fail "the home page has the wrong contents"
summary "Deployed $image; the home page loads"
