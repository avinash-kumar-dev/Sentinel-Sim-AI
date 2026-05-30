"""Unified knowledge layer: Kùzu (graph) + Chroma (vectors) + local embeddings."""
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import chromadb
import kuzu

from backend.config import settings
from backend.utils.urdu_normalize import urdu_normalizer

logger = logging.getLogger(__name__)

# Try to import sentence-transformers, fallback to simple embeddings if not available
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("sentence-transformers not installed. Using fallback embeddings. "
                   "Install with: pip install sentence-transformers torch")


class SimpleEmbeddingModel:
    """Fallback embedding using TF-IDF-like statistical features."""
    
    def __init__(self, dim: int = 384):
        self.dim = dim
        import random
        random.seed(42)
        # Pre-generate random projection matrix
        self.projection = [[random.gauss(0, 0.1) for _ in range(dim)] for _ in range(256)]
    
    def encode(self, texts, normalize_embeddings: bool = True):
        import math
        import numpy as np
        
        embeddings = []
        for text in texts:
            # Simple character n-gram frequency features
            features = [0.0] * 256
            text_lower = text.lower()
            for i in range(len(text_lower) - 2):
                tri = text_lower[i:i+3]
                idx = hash(tri) % 256
                features[idx] += 1.0
            
            # Project to target dimension
            vec = [0.0] * self.dim
            for j in range(self.dim):
                for i in range(256):
                    vec[j] += features[i] * self.projection[i][j]
            
            # Normalize
            if normalize_embeddings:
                norm = math.sqrt(sum(v * v for v in vec)) + 1e-8
                vec = [v / norm for v in vec]
            
            embeddings.append(vec)
        
        return np.array(embeddings)


class KnowledgeStore:
    """Facade over Kùzu (structured graph) and Chroma (semantic search)."""
    
    def __init__(self):
        # Ensure directories exist
        settings.kuzu_db_path.parent.mkdir(parents=True, exist_ok=True)
        settings.chroma_persist_dir.parent.mkdir(parents=True, exist_ok=True)
        
        # Kùzu embedded graph DB
        self.kuzu_db = kuzu.Database(str(settings.kuzu_db_path))
        self.kuzu_conn = kuzu.Connection(self.kuzu_db)
        
        # Chroma vector DB
        self.chroma_client = chromadb.PersistentClient(path=str(settings.chroma_persist_dir))
        self.chroma_collection = self.chroma_client.get_or_create_collection("documents")
        
        # Local embedding model (lazy loaded)
        self._embedding_model = None
        self._fallback_model = None
        
        # Initialize schema
        self._init_schema()
    
    def _init_schema(self):
        """Create Kùzu schema if not exists."""
        try:
            self.kuzu_conn.execute("""
                CREATE NODE TABLE IF NOT EXISTS Entity(
                    name STRING,
                    type STRING,
                    summary STRING,
                    PRIMARY KEY (name)
                )
            """)
        except Exception:
            # Table may already exist
            pass
        
        try:
            self.kuzu_conn.execute("""
                CREATE REL TABLE IF NOT EXISTS REL(
                    FROM Entity TO Entity,
                    relation STRING,
                    source_doc STRING,
                    MANY_MANY
                )
            """)
        except Exception:
            pass
    
    @property
    def embedding_model(self):
        """Lazy-load the embedding model (real or fallback)."""
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            if self._embedding_model is None:
                logger.info("Loading BAAI/bge-m3 embedding model (first call may be slow)...")
                from sentence_transformers import SentenceTransformer
                self._embedding_model = SentenceTransformer("BAAI/bge-m3")
            return self._embedding_model
        else:
            if self._fallback_model is None:
                logger.warning("Using fallback statistical embeddings. "
                             "Install sentence-transformers for better quality.")
                self._fallback_model = SimpleEmbeddingModel(dim=384)
            return self._fallback_model
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Embed texts using local model (bge-m3 or fallback)."""
        if not texts:
            return []
        
        # Normalize Urdu text before embedding
        normalized = [urdu_normalizer.normalize(t) for t in texts]
        embeddings = self.embedding_model.encode(normalized, normalize_embeddings=True)
        return embeddings.tolist()
    
    def add_document(
        self,
        doc_id: str,
        text: str,
        entities: List[Dict[str, Any]],
        relations: List[Dict[str, Any]],
        chunks: List[str]
    ):
        """Add a document: store entities/relations in Kùzu, chunks in Chroma."""
        
        # 1. Store entities in Kùzu
        for entity in entities:
            name = entity.get("name", "").replace('"', '"')
            type_ = entity.get("type", "Unknown")
            summary = entity.get("summary", "").replace('"', '"')[:500]
            
            query = f"""
                MERGE (e:Entity {{name: "{name}"}})
                ON CREATE SET e.type = "{type_}", e.summary = "{summary}"
            """
            try:
                self.kuzu_conn.execute(query)
            except Exception as e:
                logger.warning(f"Failed to merge entity {name}: {e}")
        
        # 2. Store relations in Kùzu
        for rel in relations:
            source = rel.get("source", "").replace('"', '"')
            target = rel.get("target", "").replace('"', '"')
            relation = rel.get("relation", "RELATED_TO").replace('"', '"')
            
            query = f"""
                MATCH (a:Entity {{name: "{source}"}}), (b:Entity {{name: "{target}"}})
                MERGE (a)-[r:REL {{relation: "{relation}", source_doc: "{doc_id}"}}]->(b)
            """
            try:
                self.kuzu_conn.execute(query)
            except Exception as e:
                logger.warning(f"Failed to create relation {source}-{relation}-{target}: {e}")
        
        # 3. Store chunks in Chroma
        if chunks:
            chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
            embeddings = self.embed(chunks)
            
            self.chroma_collection.add(
                ids=chunk_ids,
                documents=chunks,
                embeddings=embeddings,
                metadatas=[{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
            )
    
    def graph_search(self, cypher_query: str) -> List[Dict[str, Any]]:
        """Execute a Cypher query against Kùzu."""
        try:
            result = self.kuzu_conn.execute(cypher_query)
            # Convert Kùzu result to list of dicts
            rows = []
            while result.has_next():
                row = result.get_next()
                rows.append(row)
            return rows
        except Exception as e:
            logger.error(f"Graph search failed: {e}")
            return []
    
    def semantic_search(self, query: str, n_results: int = 5) -> Dict[str, Any]:
        """Semantic search over document chunks."""
        q_emb = self.embed([query])[0]
        return self.chroma_collection.query(
            query_embeddings=[q_emb],
            n_results=n_results
        )
    
    def get_graph_stats(self) -> Dict[str, int]:
        """Get entity and relation counts."""
        try:
            entity_result = self.kuzu_conn.execute("MATCH (e:Entity) RETURN COUNT(e) as count")
            entity_count = entity_result.get_next()[0] if entity_result.has_next() else 0
            
            rel_result = self.kuzu_conn.execute("MATCH ()-[r:REL]->() RETURN COUNT(r) as count")
            rel_count = rel_result.get_next()[0] if rel_result.has_next() else 0
            
            return {"entities": entity_count, "relations": rel_count}
        except Exception as e:
            logger.error(f"Failed to get graph stats: {e}")
            return {"entities": 0, "relations": 0}
    
    def get_entities_by_type(self, entity_type: str) -> List[Dict[str, str]]:
        """Get all entities of a given type."""
        query = f'MATCH (e:Entity) WHERE e.type = "{entity_type}" RETURN e.name, e.summary'
        result = self.graph_search(query)
        return [{"name": r[0], "summary": r[1]} for r in result]
    
    def get_entity_neighbors(self, entity_name: str) -> List[Dict[str, Any]]:
        """Get neighbors of an entity (1-hop)."""
        safe_name = entity_name.replace('"', '"')
        query = f'''
            MATCH (e:Entity {{name: "{safe_name}"}})-[r:REL]-(neighbor:Entity)
            RETURN neighbor.name, neighbor.type, r.relation, r.source_doc
        '''
        result = self.graph_search(query)
        return [
            {
                "name": r[0],
                "type": r[1],
                "relation": r[2],
                "source_doc": r[3]
            }
            for r in result
        ]


# Global instance
knowledge_store: Optional[KnowledgeStore] = None


def get_knowledge_store() -> KnowledgeStore:
    """Get or create the global knowledge store."""
    global knowledge_store
    if knowledge_store is None:
        knowledge_store = KnowledgeStore()
    return knowledge_store
