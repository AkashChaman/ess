from collections.abc import Awaitable, Callable
from unittest.mock import MagicMock, patch

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_id
from app.models.document import Document
from app.models.employee import Employee
from app.models.enums import DocumentVisibility, Role

# ── helpers ────────────────────────────────────────────────────────────────

async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _mock_s3() -> MagicMock:
    return patch("app.services.storage._s3_client")


def _mock_presign(url: str = "https://s3.example.com/signed") -> MagicMock:
    import datetime
    future = datetime.datetime.utcnow() + datetime.timedelta(minutes=5)
    return patch("app.api.v1.documents.generate_presigned_url", return_value=(url, future))


_PDF = b"%PDF-1.4 fake"  # minimal content that passes content-type check


async def _insert_doc(
    db_session: AsyncSession,
    *,
    uploaded_by: str,
    employee_id: str | None = None,
    visibility: DocumentVisibility = DocumentVisibility.PRIVATE,
    doc_type: str = "Policy",
) -> Document:
    doc = Document(
        id=generate_id("doc"),
        employee_id=employee_id,
        type=doc_type,
        file_url=f"documents/{generate_id('doc')}/test.pdf",
        uploaded_by=uploaded_by,
        visibility=visibility,
    )
    db_session.add(doc)
    await db_session.commit()
    await db_session.refresh(doc)
    return doc


# ── upload ────────────────────────────────────────────────────────────────

async def test_employee_can_upload_own_document(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)

    with _mock_s3():
        resp = await client.post(
            "/api/v1/documents",
            headers=_auth(token),
            files={"file": ("id_proof.pdf", _PDF, "application/pdf")},
            data={"type": "ID Proof"},
        )
    assert resp.status_code == 201
    body = resp.json()
    assert body["visibility"] == "PRIVATE"
    assert body["employee_id"] == emp.id
    assert body["uploaded_by"] == emp.id


async def test_hr_admin_uploads_org_wide_document(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    token = await _login(client, hr.email, hr_pw)

    with _mock_s3():
        resp = await client.post(
            "/api/v1/documents",
            headers=_auth(token),
            files={"file": ("policy.pdf", _PDF, "application/pdf")},
            data={"type": "Leave Policy"},
        )
    assert resp.status_code == 201
    assert resp.json()["visibility"] == "ORG_WIDE"
    assert resp.json()["employee_id"] is None


async def test_hr_admin_uploads_to_specific_employee_vault(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    emp, _ = await make_employee()
    token = await _login(client, hr.email, hr_pw)

    with _mock_s3():
        resp = await client.post(
            "/api/v1/documents",
            headers=_auth(token),
            files={"file": ("offer.pdf", _PDF, "application/pdf")},
            data={"type": "Offer Letter", "employee_id": emp.id},
        )
    assert resp.status_code == 201
    assert resp.json()["visibility"] == "PRIVATE"
    assert resp.json()["employee_id"] == emp.id


async def test_upload_rejects_wrong_type(
    client: AsyncClient,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    token = await _login(client, emp.email, pw)

    with _mock_s3():
        resp = await client.post(
            "/api/v1/documents",
            headers=_auth(token),
            files={"file": ("data.csv", b"a,b,c", "text/csv")},
            data={"type": "Other"},
        )
    assert resp.status_code == 400


# ── list visibility ─────────────────────────────────────────────────────────

async def test_employee_cannot_see_another_employees_private_document(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp1, pw1 = await make_employee()
    emp2, pw2 = await make_employee()

    # doc scoped to emp1's vault (uploaded by HR, employee_id = emp1)
    await _insert_doc(db_session, uploaded_by=emp1.id, employee_id=emp1.id, visibility=DocumentVisibility.PRIVATE)

    token2 = await _login(client, emp2.email, pw2)
    resp = await client.get("/api/v1/documents", headers=_auth(token2))
    assert resp.status_code == 200
    ids = [d["id"] for d in resp.json()]
    # emp1's private doc must not appear for emp2
    assert len(ids) == 0 or all(d["employee_id"] != emp1.id for d in resp.json() if d["visibility"] == "PRIVATE")


async def test_employee_sees_own_docs_and_org_wide(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, _ = await make_employee(role=Role.HR_ADMIN)
    emp, pw = await make_employee()

    own_doc = await _insert_doc(db_session, uploaded_by=emp.id, employee_id=emp.id)
    org_doc = await _insert_doc(db_session, uploaded_by=hr.id, visibility=DocumentVisibility.ORG_WIDE)
    # Private doc belonging to a different employee
    other, _ = await make_employee()
    private_doc = await _insert_doc(db_session, uploaded_by=other.id, employee_id=other.id)

    token = await _login(client, emp.email, pw)
    resp = await client.get("/api/v1/documents", headers=_auth(token))
    assert resp.status_code == 200
    ids = {d["id"] for d in resp.json()}
    assert own_doc.id in ids
    assert org_doc.id in ids
    assert private_doc.id not in ids


# ── download security ────────────────────────────────────────────────────────

async def test_employee_cannot_download_another_employees_private_doc(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp1, _ = await make_employee()
    emp2, pw2 = await make_employee()
    doc = await _insert_doc(db_session, uploaded_by=emp1.id, employee_id=emp1.id)

    token2 = await _login(client, emp2.email, pw2)
    with _mock_presign():
        resp = await client.get(f"/api/v1/documents/{doc.id}/download", headers=_auth(token2))
    assert resp.status_code == 403


async def test_employee_can_download_org_wide_doc(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, _ = await make_employee(role=Role.HR_ADMIN)
    emp, pw = await make_employee()
    doc = await _insert_doc(db_session, uploaded_by=hr.id, visibility=DocumentVisibility.ORG_WIDE)

    token = await _login(client, emp.email, pw)
    with _mock_presign("https://s3.example.com/org-doc"):
        resp = await client.get(f"/api/v1/documents/{doc.id}/download", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["url"] == "https://s3.example.com/org-doc"


# ── delete ────────────────────────────────────────────────────────────────────

async def test_uploader_can_delete_own_document(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, pw = await make_employee()
    doc = await _insert_doc(db_session, uploaded_by=emp.id, employee_id=emp.id)
    token = await _login(client, emp.email, pw)

    resp = await client.delete(f"/api/v1/documents/{doc.id}", headers=_auth(token))
    assert resp.status_code == 204


async def test_non_uploader_cannot_delete_private_document(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp1, _ = await make_employee()
    emp2, pw2 = await make_employee()
    doc = await _insert_doc(db_session, uploaded_by=emp1.id, employee_id=emp1.id)
    token2 = await _login(client, emp2.email, pw2)

    resp = await client.delete(f"/api/v1/documents/{doc.id}", headers=_auth(token2))
    assert resp.status_code == 403


async def test_hr_admin_can_delete_any_document(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    emp, _ = await make_employee()
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    doc = await _insert_doc(db_session, uploaded_by=emp.id, employee_id=emp.id)
    hr_token = await _login(client, hr.email, hr_pw)

    resp = await client.delete(f"/api/v1/documents/{doc.id}", headers=_auth(hr_token))
    assert resp.status_code == 204


# ── admin list ────────────────────────────────────────────────────────────────

async def test_admin_documents_list_filters_by_employee(
    client: AsyncClient,
    db_session: AsyncSession,
    make_employee: Callable[..., Awaitable[tuple[Employee, str]]],
) -> None:
    hr, hr_pw = await make_employee(role=Role.HR_ADMIN)
    emp1, _ = await make_employee()
    emp2, _ = await make_employee()
    doc1 = await _insert_doc(db_session, uploaded_by=hr.id, employee_id=emp1.id)
    doc2 = await _insert_doc(db_session, uploaded_by=hr.id, employee_id=emp2.id)
    hr_token = await _login(client, hr.email, hr_pw)

    resp = await client.get(f"/api/v1/admin/documents?employee_id={emp1.id}", headers=_auth(hr_token))
    assert resp.status_code == 200
    ids = {d["id"] for d in resp.json()}
    assert doc1.id in ids
    assert doc2.id not in ids
