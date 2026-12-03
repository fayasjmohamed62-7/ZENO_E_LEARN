import io
from fastapi.testclient import TestClient

def test_upload_and_search_text_document(client: TestClient):
    file_content = b"ZENO AI is a local agent studio. It specializes in offline privacy and deterministic tool usage."
    file_tuple = ("test_notes.txt", io.BytesIO(file_content), "text/plain")

    upload_res = client.post("/api/documents", files={"file": file_tuple})
    assert upload_res.status_code == 200
    data = upload_res.json()
    assert data["filename"] == "test_notes.txt"
    assert data["chunk_count"] >= 1
    doc_id = data["id"]

    docs_list = client.get("/api/documents")
    assert docs_list.status_code == 200
    assert any(d["id"] == doc_id for d in docs_list.json())

    del_res = client.delete(f"/api/documents/{doc_id}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

def test_upload_invalid_extension(client: TestClient):
    file_content = b"Binary content"
    file_tuple = ("test.exe", io.BytesIO(file_content), "application/octet-stream")
    upload_res = client.post("/api/documents", files={"file": file_tuple})
    assert upload_res.status_code == 400
