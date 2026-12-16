# Setting up backups

Every night, `.github/workflows/backup.yml` runs `scripts/backup.sh`. It dumps the live database as a read-only role, encrypts the dump with [age](https://age-encryption.org/), and uploads it to a Cloudflare R2 bucket. It keeps 7 daily and 4 weekly copies. `scripts/restore_backup.py` loads one into your local database.

Four keys keep this safe. Each can do only one thing:

| Key | Where it lives | What it can do |
|---|---|---|
| `bespoke_backup` database password | GitHub secret | Read the database. Nothing else. |
| R2 API token | GitHub secret | Read and write files in the backup bucket only |
| age **public** key | GitHub variable (not secret) | Encrypt. It can't decrypt. |
| age **private** key | Offline, with you only | Decrypt backups. Never on GitHub, in R2 or in this repo. |

If you lose the private key, every backup is unreadable. Keep two copies.

## 1. Cloudflare R2

1. In the Cloudflare dashboard, open **R2 Object Storage**. If it asks for a card, charges above the free limits become possible: under **Billing > Notifications**, add a usage alert.
2. **Create bucket** named `bespoke-library-backups`. Choose the **Standard** storage class, not Infrequent Access, which charges for reading files back and for files deleted early.
3. In the bucket's **Settings > Object lifecycle rules**, add two rules:
   - `daily`, prefix `daily/`, delete objects 7 days after upload
   - `weekly`, prefix `weekly/`, delete objects 28 days after upload
4. Recommended: in **Settings > Bucket lock rules**, add a rule for the whole bucket that keeps objects for 7 days. Then even a leaked R2 token can't delete the last week's backups. Lock rules come before lifecycle rules, so the 7-day deletion still works.
5. Under **R2 > Manage API tokens**, create an API token:
   - Permission: **Object Read & Write**
   - Apply to **specific buckets only**: `bespoke-library-backups`
   - No expiry date, or put the date in your calendar
6. Save the **Access Key ID**, the **Secret Access Key** and the **S3 endpoint** (`https://ACCOUNT_ID.r2.cloudflarestorage.com`) in your password manager. The secret is shown only once.

## 2. The age keys

From your own terminal (not Claude's):

```powershell
winget install FiloSottile.age
```

Open a new terminal so `age` is on PATH, go to a folder **outside this repo**, and run:

```powershell
age-keygen -o bespoke-backup-key.txt
```

It prints `Public key: age1pq1...`, about 2,000 characters long. That public key goes to GitHub in step 4. Recent versions of age make post-quantum keys (`age1pq1`), which need age 1.3 or newer to encrypt and decrypt; the workflow installs v1.3.1 for that reason.

The file holds the private key. Store its whole contents in your password manager, and a second copy somewhere offline, such as a USB stick. Then delete the file from this PC; put it back only to restore.

## 3. The read-only database role

1. Follow the steps at the top of `scripts/neon-backup-role.sql`: run it in Neon's SQL Editor, then set the real password with Neon's **Reset password**.
2. In Neon's **Connect** dialog, choose role `bespoke_backup` and turn **connection pooling off** (the direct address). Copy the address. It's the `BACKUP_DATABASE_URL`.
3. Check the role: copy `.env.neon-app` to `.env.neon-backup` (Git ignores it), change only its `DATABASE_URL` to the new address, rebuild the image (`docker build -t bespoke-library .`) and run:

   ```powershell
   docker run --rm --env-file .env.neon-backup bespoke-library python manage.py check_database_role --read-only
   ```

   All three lines should start with `ok:`.

## 4. GitHub

In the repo's **Settings > Environments**, create the environment `backups`:

1. **Deployment branches and tags:** Selected branches only, add `main`.
2. **Environment secrets:**
   - `BACKUP_DATABASE_URL`: the address from step 3
   - `R2_ENDPOINT`: the S3 endpoint from step 1
   - `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY`: the token's keys
3. **Environment variables:**
   - `BACKUP_AGE_RECIPIENT`: the `age1...` public key
   - `R2_BUCKET`: `bespoke-library-backups`

## 5. First run

Once the workflow is on `main`: **Actions > Nightly backup > Run workflow**, with "Also keep this copy as a weekly one" ticked. Then check the bucket has one file in `daily/` and one in `weekly/`.

A failed run emails you. If GitHub pauses the schedule after 60 quiet days, nothing tells you, so look at the newest file's date now and then.

## Restoring to your PC

This replaces your **local** database. It never touches Neon.

1. Download a backup file from the bucket in the Cloudflare dashboard.
2. Put the private key back in a file outside the repo, from your password manager.
3. Start the local database (`docker compose up -d --wait`), then from the repo folder:

   ```powershell
   python scripts/restore_backup.py PATH\TO\bespoke-....dump.age PATH\TO\bespoke-backup-key.txt
   ```

4. Run `uv run python manage.py migrate --check`, then `uv run python manage.py runserver`, and sign in. The development Auth0 application is in the same tenant as the live one, so your live account works.
5. Delete the key file and the downloaded backup.

Sign-in sessions aren't backed up, so everyone signs in again after a restore.
