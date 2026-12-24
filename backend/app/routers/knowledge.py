"""Knowledge Base & RAG query API routes."""

from __future__ import annotations

import re
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import KnowledgeDocument
from app.schemas import KnowledgeDocCreate, KnowledgeDocResponse, KnowledgeSearchResult
from app.services.knowledge_base import chunk_document, retrieve_relevant_chunks

router = APIRouter(prefix="/api/knowledge", tags=["Knowledge Base"])


def _serialize_doc(doc: KnowledgeDocument) -> KnowledgeDocResponse:
    return KnowledgeDocResponse(
        id=doc.id,
        slug=doc.slug,
        title=doc.title,
        category=doc.category,
        source_url=doc.source_url,
        content=doc.content,
        keywords=doc.keywords,
        verified=doc.verified,
        chunk_count=len(chunk_document(doc.content)),
        updated_at=doc.updated_at,
    )


@router.get("", response_model=list[KnowledgeDocResponse])
def list_knowledge_docs(db: Session = Depends(get_db)):
    docs = db.query(KnowledgeDocument).order_by(KnowledgeDocument.id.asc()).all()
    return [_serialize_doc(d) for d in docs]


@router.post("", response_model=KnowledgeDocResponse, status_code=201)
def create_knowledge_doc(payload: KnowledgeDocCreate, db: Session = Depends(get_db)):
    base_slug = re.sub(r"[^a-z0-9]+", "-", payload.title.lower()).strip("-") or "custom-doc"
    slug = base_slug
    counter = 1
    while db.query(KnowledgeDocument).filter(KnowledgeDocument.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    doc = KnowledgeDocument(
        slug=slug,
        title=payload.title.strip(),
        category=payload.category.strip(),
        source_url=payload.source_url.strip() or "https://sahahly.com/",
        content=payload.content.strip(),
        keywords=payload.keywords.strip(),
        verified=payload.verified,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.delete("/{doc_id}", status_code=204)
def delete_knowledge_doc(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")
    db.delete(doc)
    db.commit()


@router.get("/search", response_model=list[KnowledgeSearchResult])
def search_knowledge_base(
    q: str = Query(..., min_length=1),
    top_k: int = Query(default=4, ge=1, le=10),
    db: Session = Depends(get_db),
):
    chunks = retrieve_relevant_chunks(db, q, top_k=top_k)
    return [
        KnowledgeSearchResult(
            doc_id=c.doc_id,
            title=c.title,
            category=c.category,
            source_url=c.source_url,
            chunk_text=c.chunk_text,
            score=c.score,
        )
        for c in chunks
    ]
