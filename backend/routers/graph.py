"""Graph API router: build and query knowledge graphs."""
import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from backend.services.ingestion import (
    IngestionPipeline,
    TextExtractor,
    event_templates,
    firecrawl_client,
)
from backend.services.knowledge import get_knowledge_store
from backend.services.ner_re import ner_re_pipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/graph", tags=["graph"])


class TextInput(BaseModel):
    text: str
    template_id: Optional[str] = None


class GraphBuildResponse(BaseModel):
    status: str
    doc_id: str
    stats: Dict[str, int]
    entity_count: int
    relation_count: int
    chunk_count: int
    language_mix: str


@router.post("/build", response_model=GraphBuildResponse)
async def build_graph(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    url: Optional[str] = Form(None),
    template_id: Optional[str] = Form(None),
):
    """Build knowledge graph from upload, text, URL, or template."""
    
    raw_text = ""
    doc_id = ""
    source = "manual"
    
    # Priority: file > url > text
    if file:
        contents = await file.read()
        raw_text = TextExtractor.extract(contents, file.filename)
        doc_id = f"upload_{file.filename}"
        source = "upload"
    elif url:
        try:
            raw_text = await firecrawl_client.scrape(url)
            doc_id = f"url_{url.split('/')[-1][:50]}"
            source = "firecrawl"
        except Exception as e:
            logger.error(f"Firecrawl failed for {url}: {e}")
            raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {str(e)}")
    elif text:
        raw_text = text
        doc_id = "manual_text"
        source = "manual"
    else:
        raise HTTPException(status_code=400, detail="Provide file, url, or text")
    
    # Apply template hints if specified
    if template_id:
        template = event_templates.get_template(template_id)
        if template:
            doc_id = f"{template_id}_{doc_id}"
            source = f"template:{template_id}"
            logger.info(f"Applied template: {template['name']}")
    
    # Process through ingestion pipeline
    processed = IngestionPipeline.process_text(raw_text, source=source)
    
    # Run NER/RE
    ner_re_result = ner_re_pipeline.process(processed["normalized_text"])
    
    # Store in knowledge layer
    store = get_knowledge_store()
    store.add_document(
        doc_id=doc_id,
        text=processed["normalized_text"],
        entities=ner_re_result["entities"],
        relations=ner_re_result["relations"],
        chunks=processed["chunks"]
    )
    
    # Get updated stats
    stats = store.get_graph_stats()
    
    return GraphBuildResponse(
        status="success",
        doc_id=doc_id,
        stats=stats,
        entity_count=ner_re_result["entity_count"],
        relation_count=ner_re_result["relation_count"],
        chunk_count=processed["chunk_count"],
        language_mix=processed["language_mix"]
    )


@router.get("/stats")
async def get_graph_stats():
    """Get current graph statistics."""
    store = get_knowledge_store()
    return store.get_graph_stats()


@router.get("/templates")
async def list_templates():
    """List available event templates."""
    return event_templates.list_templates()


@router.get("/search")
async def semantic_search(query: str, n: int = 5):
    """Semantic search over document chunks."""
    store = get_knowledge_store()
    return store.semantic_search(query, n_results=n)
