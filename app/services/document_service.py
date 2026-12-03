import io
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from app.db import get_connection
from app.config import settings

class DocumentService:
    CHUNK_SIZE = 600
    CHUNK_OVERLAP = 100

    @classmethod
    def _chunk_text(cls, text: str) -> List[str]:
        cleaned = text.strip()
        if not cleaned:
            return []
        chunks = []
        start = 0
        text_len = len(cleaned)
        while start < text_len:
            end = min(start + cls.CHUNK_SIZE, text_len)
            chunk = cleaned[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end >= text_len:
                break
            start += (cls.CHUNK_SIZE - cls.CHUNK_OVERLAP)
        return chunks

    @classmethod
    def extract_text_from_pdf(cls, file_bytes: bytes) -> List[Dict[str, Any]]:
        pages_content = []
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            for idx, page in enumerate(reader.pages):
                extracted = page.extract_text() or ""
                pages_content.append({"page": idx + 1, "text": extracted})
        except ImportError:
            try:
                raw_text = file_bytes.decode("latin-1", errors="ignore")
                import re
                clean = re.sub(r'[^a-zA-Z0-9\s.,?!;:()\n-]', ' ', raw_text)
                pages_content.append({"page": 1, "text": clean[:8000]})
            except Exception:
                pages_content.append({"page": 1, "text": ""})
        except Exception as exc:
            pages_content.append({"page": 1, "text": f"Error parsing PDF: {str(exc)}"})
        return pages_content

    @classmethod
    def process_and_store_document(cls, filename: str, content_bytes: bytes) -> Dict[str, Any]:
        max_bytes = settings.max_upload_mb * 1024 * 1024
        if len(content_bytes) > max_bytes:
            raise ValueError(f"File size exceeds maximum allowed size of {settings.max_upload_mb}MB")

        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        if ext not in ("txt", "md", "pdf"):
            raise ValueError("Unsupported file type. Only .txt, .md, and .pdf files are accepted.")

        doc_id = str(uuid.uuid4())
        created_at = datetime.utcnow().isoformat()
        chunks_to_insert = []

        if ext == "pdf":
            file_type = "pdf"
            pages = cls.extract_text_from_pdf(content_bytes)
            for page_info in pages:
                page_num = page_info["page"]
                text = page_info["text"]
                for chunk in cls._chunk_text(text):
                    chunks_to_insert.append({
                        "id": str(uuid.uuid4()),
                        "document_id": doc_id,
                        "chunk_index": len(chunks_to_insert),
                        "page": page_num,
                        "content": chunk
                    })
        else:
            file_type = ext
            text = content_bytes.decode("utf-8", errors="replace")
            for chunk in cls._chunk_text(text):
                chunks_to_insert.append({
                    "id": str(uuid.uuid4()),
                    "document_id": doc_id,
                    "chunk_index": len(chunks_to_insert),
                    "page": None,
                    "content": chunk
                })

        conn = get_connection()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO documents (id, filename, file_type, size_bytes, chunk_count, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, filename, file_type, len(content_bytes), len(chunks_to_insert), created_at)
                )

                for c in chunks_to_insert:
                    conn.execute(
                        """
                        INSERT INTO document_chunks (id, document_id, chunk_index, page, content)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (c["id"], c["document_id"], c["chunk_index"], c["page"], c["content"])
                    )
                    try:
                        conn.execute(
                            """
                            INSERT INTO document_chunks_fts (chunk_id, document_id, content)
                            VALUES (?, ?, ?)
                            """,
                            (c["id"], c["document_id"], c["content"])
                        )
                    except Exception:
                        pass
        finally:
            conn.close()

        return {
            "id": doc_id,
            "filename": filename,
            "file_type": file_type,
            "size_bytes": len(content_bytes),
            "chunk_count": len(chunks_to_insert),
            "message": f"Successfully ingested {len(chunks_to_insert)} chunks."
        }

    @classmethod
    def list_documents(cls) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            cursor = conn.execute(
                "SELECT id, filename, file_type, size_bytes, chunk_count, created_at FROM documents ORDER BY created_at DESC"
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def delete_document(cls, document_id: str) -> bool:
        conn = get_connection()
        try:
            with conn:
                cursor = conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
                deleted = cursor.rowcount > 0
                if deleted:
                    try:
                        conn.execute("DELETE FROM document_chunks_fts WHERE document_id = ?", (document_id,))
                    except Exception:
                        pass
                return deleted
        finally:
            conn.close()

    @classmethod
    def search_chunks(cls, query: str, document_ids: Optional[List[str]] = None, limit: int = 4) -> Dict[str, Any]:
        cleaned_query = query.strip()
        if not cleaned_query:
            return {"query": query, "results": []}

        conn = get_connection()
        results = []
        try:
            words = [w for w in cleaned_query.split() if len(w) > 1]
            fts_worked = False

            if words:
                fts_query = " OR ".join(f'"{w}"' for w in words[:6])
                try:
                    if document_ids:
                        placeholders = ",".join("?" for _ in document_ids)
                        sql = f"""
                        SELECT dc.id, dc.document_id, dc.chunk_index, dc.page, dc.content, d.filename
                        FROM document_chunks_fts f
                        JOIN document_chunks dc ON f.chunk_id = dc.id
                        JOIN documents d ON dc.document_id = d.id
                        WHERE document_chunks_fts MATCH ? AND dc.document_id IN ({placeholders})
                        LIMIT ?
                        """
                        params = [fts_query] + list(document_ids) + [limit]
                    else:
                        sql = """
                        SELECT dc.id, dc.document_id, dc.chunk_index, dc.page, dc.content, d.filename
                        FROM document_chunks_fts f
                        JOIN document_chunks dc ON f.chunk_id = dc.id
                        JOIN documents d ON dc.document_id = d.id
                        WHERE document_chunks_fts MATCH ?
                        LIMIT ?
                        """
                        params = [fts_query, limit]

                    cursor = conn.execute(sql, params)
                    rows = cursor.fetchall()
                    for r in rows:
                        results.append({
                            "chunk_id": r["id"],
                            "document_id": r["document_id"],
                            "filename": r["filename"],
                            "page": r["page"],
                            "chunk_index": r["chunk_index"],
                            "excerpt": r["content"]
                        })
                    fts_worked = True
                except Exception:
                    fts_worked = False

            if not fts_worked or not results:
                target_word = words[0] if words else cleaned_query
                like_pattern = f"%{target_word}%"
                if document_ids:
                    placeholders = ",".join("?" for _ in document_ids)
                    sql = f"""
                    SELECT dc.id, dc.document_id, dc.chunk_index, dc.page, dc.content, d.filename
                    FROM document_chunks dc
                    JOIN documents d ON dc.document_id = d.id
                    WHERE dc.content LIKE ? AND dc.document_id IN ({placeholders})
                    LIMIT ?
                    """
                    params = [like_pattern] + list(document_ids) + [limit]
                else:
                    sql = """
                    SELECT dc.id, dc.document_id, dc.chunk_index, dc.page, dc.content, d.filename
                    FROM document_chunks dc
                    JOIN documents d ON dc.document_id = d.id
                    WHERE dc.content LIKE ?
                    LIMIT ?
                    """
                    params = [like_pattern, limit]

                cursor = conn.execute(sql, params)
                rows = cursor.fetchall()
                for r in rows:
                    results.append({
                        "chunk_id": r["id"],
                        "document_id": r["document_id"],
                        "filename": r["filename"],
                        "page": r["page"],
                        "chunk_index": r["chunk_index"],
                        "excerpt": r["content"]
                    })
        finally:
            conn.close()

        return {"query": cleaned_query, "results": results}
