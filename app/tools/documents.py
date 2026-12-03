from typing import List, Optional, Dict, Any

def search_documents(query: str, document_ids: Optional[List[str]] = None, limit: int = 4) -> Dict[str, Any]:
    from app.services.document_service import DocumentService
    return DocumentService.search_chunks(query=query, document_ids=document_ids, limit=limit)
