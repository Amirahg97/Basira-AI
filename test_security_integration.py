"""Real PostgreSQL privileges, sessions, RBAC, RLS, audit and tenant access tests."""
import os
import secrets
from uuid import uuid4
from unittest.mock import patch

import pytest
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.security import auth
from backend.app.storage.postgres import StoreRepository, connect, migrate
from test_upload_route import build_workbook

DSN = os.getenv("BASIRA_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DSN, reason="requires disposable PostgreSQL")
PASS = "synthetic-integration-password"


@pytest.fixture(scope="module")
def provisioned():
    migrate(DSN)
    role="rt_"+uuid4().hex[:16]
    password=secrets.token_urlsafe(32)
    a,b=(StoreRepository(DSN,"auth-"+uuid4().hex) for _ in range(2))
    for repo in (a,b):
        repo.create_synthetic_store("Test synthetic store")
        repo.save_snapshot("snapshot",{"orders":[{"id":1,"total":55,"status":"Completed"}]})
    a.save_report("a-only","store A",{"total_orders":1,"total_sales":55,"delayed_orders":0})
    b.save_report("b-only","store B",{"total_orders":1,"total_sales":66,"delayed_orders":0})
    a.save_turn("a-conversation","1","sample","A answer",[])
    b.save_turn("b-conversation","1","sample","B answer",[])
    users={}
    with connect(DSN) as conn:
        conn.execute(sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD {}").format(sql.Identifier(role),sql.Literal(password)))
        conn.execute(sql.SQL("GRANT basira_runtime TO {}").format(sql.Identifier(role)))
        for label,repo,user_role in (("owner",a,"owner"),("analyst",a,"analyst"),("viewer",a,"viewer"),("other",b,"owner")):
            user_id=uuid4()
            email=f"{label}-{uuid4().hex}@example.test"
            conn.execute("""INSERT INTO basira.auth_users(user_id,store_id,email,password_hash,role)
             VALUES (%s,%s,%s,%s,%s)""",(user_id,repo.store_id,email,auth.hash_password(PASS),user_role))
            users[label]=auth.Principal(user_id,repo.store_id,email,user_role)
    runtime=make_conninfo(DSN,user=role,password=password)
    yield runtime,users
    with connect(DSN) as conn:
        conn.execute("DELETE FROM basira.security_audit WHERE store_id IN (%s,%s)",(a.store_id,b.store_id))
        conn.execute("DELETE FROM basira.auth_users WHERE store_id IN (%s,%s)",(a.store_id,b.store_id))
        conn.execute("DELETE FROM basira.stores WHERE store_id IN (%s,%s)",(a.store_id,b.store_id))
        conn.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))


@pytest.fixture
def environment(provisioned,monkeypatch):
    runtime,users=provisioned
    monkeypatch.setenv("BASIRA_AUTH_DATABASE_URL",runtime)
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY","0")
    monkeypatch.delenv("BASIRA_LOCAL_WORKBOOKS",raising=False)
    return TestClient(create_app()),users


def sign_in(client,principal):
    r=client.post("/auth/login",json={"email":principal.email,"password":PASS})
    assert r.status_code==200, r.text
    assert r.headers["cache-control"]=="no-store"
    return r.json()["access_token"]


def bearer(token):
    return {"Authorization":f"Bearer {token}"}


def test_real_session_hash_expiry_revocation_and_inactive(environment):
    client,users=environment
    user=users["owner"]
    token=sign_in(client,user)
    with connect(DSN) as conn:
        stored=conn.execute("SELECT token_hash FROM basira.auth_sessions WHERE token_hash=%s",(auth.token_digest(token),)).fetchone()
        assert stored["token_hash"]==auth.token_digest(token) and stored["token_hash"]!=token
    assert client.get("/auth/me",headers=bearer(token)).json()["role"]=="owner"
    assert client.post("/auth/logout",headers=bearer(token),content=b"").status_code==200
    assert client.get("/auth/me",headers=bearer(token)).status_code==401
    token=sign_in(client,user)
    with connect(DSN) as conn:
        conn.execute("UPDATE basira.auth_sessions SET expires_at=now()-interval '1 second' WHERE token_hash=%s",(auth.token_digest(token),))
    assert client.get("/auth/me",headers=bearer(token)).status_code==401
    token=sign_in(client,user)
    with connect(DSN) as conn:
        conn.execute("UPDATE basira.auth_users SET active=false WHERE user_id=%s",(user.user_id,))
    try:
        assert client.get("/auth/me",headers=bearer(token)).status_code==401
    finally:
        with connect(DSN) as conn:
            conn.execute("UPDATE basira.auth_users SET active=true WHERE user_id=%s",(user.user_id,))


def test_cross_tenant_api_and_role_authorization(environment):
    client,users=environment
    owner=bearer(sign_in(client,users["owner"]))
    other=bearer(sign_in(client,users["other"]))
    viewer=bearer(sign_in(client,users["viewer"]))
    analyst=bearer(sign_in(client,users["analyst"]))
    assert client.get("/private/reports/b-only",headers=owner).status_code==404
    assert client.get("/private/reports/a-only",headers=other).status_code==404
    assert client.get("/private/conversations/b-conversation",headers=owner).status_code==404
    assert client.get("/private/conversations/a-conversation",headers=owner).status_code==200
    assert client.get("/private/reports/a-only",headers=viewer).status_code==200
    assert client.post("/private/reports",headers=viewer,json={"snapshot_id":"snapshot"}).status_code==403
    assert client.post("/private/reports",headers=analyst,json={"snapshot_id":"snapshot","store_id":users["other"].store_id}).status_code==422
    created=client.post("/private/reports",headers=analyst,json={"snapshot_id":"snapshot"})
    assert created.status_code==201 and created.json()["payload"]["total_sales"]==55
    assert client.get("/private/reports/"+created.json()["report_id"],headers=other).status_code==404
    assert client.get("/private/audit",headers=viewer).status_code==403
    records=client.get("/private/audit",headers=owner)
    assert records.status_code==200
    assert any(e["action"]=="report_create" and e["outcome"]=="success" for e in records.json()["events"])
    assert "password" not in records.text and "access_token" not in records.text


def test_database_rls_without_application_where_clause(provisioned):
    runtime,users=provisioned
    with auth.runtime_connection(runtime) as conn:
        assert conn.execute("SELECT store_id FROM basira.reports").fetchall()==[]
        auth.scope(conn,users["owner"])
        scoped=conn.execute("SELECT DISTINCT store_id FROM basira.reports").fetchall()
        assert scoped==[{"store_id":users["owner"].store_id}]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("INSERT INTO basira.reports(store_id,report_id,title,payload) VALUES (%s,'forbidden','x','{}')",(users["other"].store_id,))
        auth.scope(conn,users["viewer"])
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("INSERT INTO basira.reports(store_id,report_id,title,payload) VALUES (%s,'forbidden','x','{}')",(users["viewer"].store_id,))
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("DELETE FROM basira.security_audit")
    with pytest.raises(auth.AuthUnavailable):
        auth.runtime_connection(DSN)


def test_viewer_upload_rejected_and_analyst_upload_never_uses_external_llm(environment):
    client,users=environment
    viewer=bearer(sign_in(client,users["viewer"]))
    analyst=bearer(sign_in(client,users["analyst"]))
    with patch("backend.app.services.excel_service.ExcelService.read_store_file") as read:
        assert client.post("/upload/ask",headers=viewer,data={"question":"حلل متجري"},files={"file":("private.xlsx",b"bad")}).status_code==403
        read.assert_not_called()
    with patch("backend.app.routes.upload.LLMService") as llm:
        r=client.post("/upload/ask",headers=analyst,data={"question":"حلل متجري بالكامل"},files={"file":("synthetic.xlsx",build_workbook())})
        assert r.status_code==200, r.text
        llm.assert_not_called()


def test_unknown_login_has_generic_response(environment):
    client,users=environment
    unknown=client.post("/auth/login",json={"email":"unknown@example.test","password":PASS})
    wrong=client.post("/auth/login",json={"email":users["owner"].email,"password":"wrong"})
    assert unknown.status_code==wrong.status_code==401
    assert unknown.json()==wrong.json()


def test_restricted_runtime_can_read_only_scoped_vectors(provisioned,monkeypatch):
    from backend.app.intelligence import retrieval
    runtime,users=provisioned
    store=StoreRepository(DSN,users["owner"].store_id)
    store.seed_passages()
    monkeypatch.setenv("BASIRA_AUTH_DATABASE_URL",runtime)
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY","0")
    monkeypatch.setenv("BASIRA_ENABLE_VECTOR_DB","1")
    monkeypatch.setattr(retrieval,"DEMO_STORE_ID",store.store_id)
    # Diagnose database/permission/score issues directly instead of relying only
    # on the intentionally silent application fallback.
    from backend.app.intelligence.semantic import embed_query, local_candidates
    vector, _ = embed_query("رفوف المحل فاضية")
    direct = StoreRepository(runtime, store.store_id).nearest(vector, connection_factory=auth.runtime_connection)
    expected = {r["id"]: r for r in local_candidates(vector)}
    assert len(direct) == len(expected), "Restricted runtime returned incomplete scope"
    assert {r["id"] for r in direct} == set(expected)
    for row in direct:
        assert row["sha256"] == expected[row["id"]]["sha256"]
        assert abs(row["score"] - expected[row["id"]]["score"]) <= 1e-4
    docs,mode=retrieval.search("رفوف المحل فاضية")
    assert mode=="hybrid_pgvector" and docs[0]["id"]=="inventory-action"
    monkeypatch.setattr(retrieval,"DEMO_STORE_ID",users["other"].store_id)
    docs,mode=retrieval.search("رفوف المحل فاضية")
    assert mode=="hybrid_local_fallback" and docs[0]["id"]=="inventory-action"
