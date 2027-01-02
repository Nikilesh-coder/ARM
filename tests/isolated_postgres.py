"""Only exercise DDL and user isolation on an ephemeral localhost database."""
import os
import uuid
from pathlib import Path

import psycopg2
from psycopg2 import sql
import pytest

NAME = "arm_test_" + uuid.uuid4().hex
SERVER = f"host=127.0.0.1 port={int(os.getenv('ARM_TEST_PG_PORT', '55437'))} user=postgres password=arm_test_only connect_timeout=4"
DB_URL = f"{SERVER} dbname={NAME}"


@pytest.fixture(scope="session")
def migrated_database():
    admin = psycopg2.connect(SERVER + " dbname=arm_test")
    admin.autocommit = True
    cur = admin.cursor()
    for role in ("authenticated", "service_role", "anon"):
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,))
        if not cur.fetchone():
            cur.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(role)))
    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(NAME)))
    try:
        conn = psycopg2.connect(DB_URL)
        try:
            with conn, conn.cursor() as db:
                db.execute("""
                    CREATE SCHEMA auth;
                    CREATE TABLE auth.users (
                        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                        email text, raw_user_meta_data jsonb DEFAULT '{}'
                    );
                    CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS
                        $$ SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
                    GRANT USAGE ON SCHEMA auth TO authenticated;
                """)
                for path in sorted((Path(__file__).resolve().parents[1] / "supabase/migrations").glob("*.sql")):
                    db.execute(path.read_text(encoding="utf-8-sig"))
                db.execute("""
                    GRANT ALL ON ALL TABLES IN SCHEMA public TO authenticated;
                    INSERT INTO auth.users(email) VALUES ('a@example.invalid'), ('b@example.invalid');
                """)
        finally:
            conn.close()
        yield
    finally:
        cur.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(NAME)))
        admin.close()
