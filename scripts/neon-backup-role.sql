-- Creates `bespoke_backup`, the read-only database role the nightly backup uses
-- on Neon (roadmap 1.9).
--
-- It can read every table in `public`, which is all pg_dump needs, and nothing
-- else: it can't add, change or delete rows, or create, change or drop tables.
-- Its sessions are also read-only by default, as a second safeguard.
--
-- How to run it, once per Neon project:
--   1. In Neon's SQL Editor, choose database `neondb` and role `neondb_owner`.
--   2. Replace the temporary password below with any random text you don't
--      need to remember (12+ characters, mixed case, digits and symbols).
--      It lands in the editor's history, which is why step 4 replaces it.
--   3. Run the whole file. The last query should show `false` in every column.
--   4. In Neon's console, open Roles, find bespoke_backup and choose Reset password.
--      Save the password it shows in your password manager. Never commit it.
--
-- Roles made on Neon's Roles page get administrator rights (neon_superuser),
-- so this role must be made here, with SQL. A password reset doesn't change that.

CREATE ROLE bespoke_backup LOGIN PASSWORD 'REPLACE-ME-with-temporary-text';
ALTER ROLE bespoke_backup SET default_transaction_read_only = on;

GRANT CONNECT ON DATABASE neondb TO bespoke_backup;
GRANT USAGE ON SCHEMA public TO bespoke_backup;

-- Tables and sequences that exist now.
GRANT SELECT ON ALL TABLES IN SCHEMA public TO bespoke_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO bespoke_backup;

-- Tables and sequences that migrations create later.
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
    GRANT SELECT ON TABLES TO bespoke_backup;
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
    GRANT SELECT ON SEQUENCES TO bespoke_backup;

-- Check: every column should be false.
SELECT
    rolsuper AS superuser,
    rolcreaterole AS can_create_roles,
    rolcreatedb AS can_create_databases,
    rolbypassrls AS bypasses_row_security,
    pg_has_role('bespoke_backup', 'neon_superuser', 'member') AS neon_superuser,
    has_schema_privilege('bespoke_backup', 'public', 'CREATE') AS can_create_tables,
    has_table_privilege('bespoke_backup', 'public.django_migrations', 'INSERT') AS can_add_rows
FROM pg_roles
WHERE rolname = 'bespoke_backup';
