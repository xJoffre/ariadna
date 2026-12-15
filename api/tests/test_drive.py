import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx

from ariadna import drive_connector, google
from ariadna.api import GOOGLE_STATE_COOKIE, app, database, organization_database

DOC = {
    "id": "doc-1",
    "name": "Guía de guardias",
    "mimeType": google.GOOGLE_DOC,
    "modifiedTime": "2026-12-01T10:00:00.000Z",
    "webViewLink": "https://docs.google.com/document/d/doc-1/edit",
}
PDF_FILE = {**DOC, "id": "pdf-1", "name": "Contrato.pdf", "mimeType": google.PDF}


def pdf_with(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
            b" /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>"
        ),
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    body = b"%PDF-1.4\n"
    offsets = []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += b"%d 0 obj\n%s\nendobj\n" % (number, content)
    xref = len(body)
    body += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    body += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    body += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objects) + 1)
    return body + b"startxref\n%d\n%%%%EOF\n" % xref


def drive(responses: dict[str, httpx.Response]) -> httpx.Client:
    def respond(request: httpx.Request) -> httpx.Response:
        key = request.url.path + (
            f"?pageToken={request.url.params['pageToken']}"
            if "pageToken" in request.url.params
            else ""
        )
        return responses[key]

    return httpx.Client(
        base_url=google.DRIVE_URL, transport=httpx.MockTransport(respond)
    )


def test_files_are_listed_across_pages():
    client = drive(
        {
            "/drive/v3/files": httpx.Response(
                200, json={"files": [DOC], "nextPageToken": "next"}
            ),
            "/drive/v3/files?pageToken=next": httpx.Response(
                200, json={"files": [PDF_FILE]}
            ),
        }
    )
    assert [file["id"] for file in google.list_files(client)] == ["doc-1", "pdf-1"]


def test_docs_and_pdfs_become_documents_with_their_text():
    client = drive(
        {
            "/drive/v3/files/doc-1/export": httpx.Response(200, text="# Guardias"),
            "/drive/v3/files/pdf-1": httpx.Response(
                200, content=pdf_with("Clausula de pago")
            ),
        }
    )
    document = drive_connector.drive_document(client, DOC)
    assert document.content == "# Guardias"
    assert document.modified_at == datetime(2026, 12, 1, 10, tzinfo=UTC)
    assert (
        "Clausula de pago" in drive_connector.drive_document(client, PDF_FILE).content
    )


def test_a_file_that_cannot_be_downloaded_is_skipped_until_the_next_sync():
    client = drive(
        {"/drive/v3/files/doc-1/export": httpx.Response(403, json={"error": "limit"})}
    )
    assert drive_connector.drive_document(client, DOC) is None


def test_an_unreadable_pdf_yields_no_text_instead_of_failing_the_sync():
    assert google.pdf_text(b"not a pdf") == ""


def test_only_files_modified_since_the_last_sync_are_fetched():
    known = {"doc-1": datetime(2026, 12, 1, 10, tzinfo=UTC)}
    assert not drive_connector.changed(DOC, known)
    assert drive_connector.changed(
        {**DOC, "modifiedTime": "2026-12-02T08:00:00Z"}, known
    )
    assert drive_connector.changed(PDF_FILE, known)


def test_changes_are_watched_on_a_channel_that_carries_its_token():
    sent = {}

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/startPageToken"):
            return httpx.Response(200, json={"startPageToken": "42"})
        sent.update(json.loads(request.content), page=request.url.params["pageToken"])
        return httpx.Response(
            200, json={"resourceId": "r-1", "expiration": str(sent["expiration"])}
        )

    client = httpx.Client(
        base_url=google.DRIVE_URL, transport=httpx.MockTransport(respond)
    )
    channel_id = uuid4()
    channel = google.watch_changes(client, channel_id, "secret")
    assert (sent["id"], sent["token"], sent["page"]) == (
        str(channel_id),
        "secret",
        "42",
    )
    assert sent["address"] == google.GOOGLE_WEBHOOK_URL
    assert channel.resource_id == "r-1"
    assert channel.expires_at > datetime.now(UTC) + google.CHANNEL_TTL / 2


def test_install_redirects_to_google_asking_for_offline_drive_access(signed_in):
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "T"}).json(),
    )
    response = ana.get("/connections/google/install", follow_redirects=False)
    location = response.headers["location"]
    assert location.startswith(google.AUTHORIZE_URL)
    assert "access_type=offline" in location
    assert f"state={response.cookies[GOOGLE_STATE_COOKIE]}" in location


def test_callback_rejects_a_forged_state(signed_in):
    ana = signed_in(1)
    ana.put(
        "/session/organization",
        json=ana.post("/organizations", json={"name": "T"}).json(),
    )
    app.dependency_overrides[database] = lambda: None
    app.dependency_overrides[organization_database] = lambda: None
    ana.cookies.set(GOOGLE_STATE_COOKIE, "expected")
    response = ana.get(
        "/connections/google/callback",
        params={"code": "any", "state": "forged"},
        follow_redirects=False,
    )
    assert (response.status_code, response.json()) == (
        400,
        {"detail": "invalid_oauth_state"},
    )
