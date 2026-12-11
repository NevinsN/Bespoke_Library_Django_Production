-- Creates `bespoke_app`, the limited database role the site uses on Neon (roadmap 1.8b).
--
-- It can read and write rows, but it can't create, change or drop tables:
-- only the owner role (neondb_owner) can, and only migrations use that one.
--
-- How to run it, once per Neon project:
--   1. In Neon's SQL Editor, choose database `neondb` and role `neondb_owner`.
--   2. Replace the temporary password below with any random text you don't
--      need to remember (12+ characters, mixed case, digits and symbols).
--      It lands in the editor's history, which is why step 4 replaces it.
--   3. Run the whole file. The last query should show `false` in every column.
--   4. In Neon's console, open Roles, find bespoke_app and choose Reset password.
--      Save the password it shows in your password manager. Never commit it.
--
-- Roles made on Neon's Roles page get administrator rights (neon_superuser),
-- so this role must be made here, with SQL. A password reset doesn't change that.

CREATE ROLE bespoke_app LOGIN PASSWORD 'REPLACE-ME-with-temporary-text';

GRANT CONNECT ON DATABASE neondb TO bespoke_app;
GRANT USAGE ON SCHEMA public TO bespoke_app;

-- Already the default on Postgres 15 and later; stated so nobody relies on it.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Tables and sequences that migrations create later get these rights automatically.
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO bespoke_app;
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO bespoke_app;

-- Check: every column should be false.
SELECT
    rolsuper AS superuser,
    rolcreaterole AS can_create_roles,
    rolcreatedb AS can_create_databases,
    rolbypassrls AS bypasses_row_security,
    pg_has_role('bespoke_app', 'neon_superuser', 'member') AS neon_superuser,
    has_schema_privilege('bespoke_app', 'public', 'CREATE') AS can_create_tables
FROM pg_roles
WHERE rolname = 'bespoke_app';
