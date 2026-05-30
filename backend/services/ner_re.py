"""NER/RE pipeline: GLiNER for entities, Gemini for relations."""
import json
import logging
from typing import Any, Dict, List

from backend.services.llm_client import LLMClient
from backend.utils.urdu_normalize import urdu_normalizer

logger = logging.getLogger(__name__)

# Lazy-loaded GLiNER model
try:
    from gliner import GLiNER
    GLINER_AVAILABLE = True
except ImportError:
    GLINER_AVAILABLE = False
    logger.warning("GLiNER not installed. Using fallback rule-based NER. "
                   "Install with: pip install gliner")

_gliner_model = None


def get_gliner_model():
    """Lazy-load GLiNER model."""
    global _gliner_model
    if _gliner_model is None:
        if not GLINER_AVAILABLE:
            raise ImportError("GLiNER not installed")
        logger.info("Loading GLiNER model (first call)...")
        _gliner_model = GLiNER.from_pretrained("urchade/gliner_multi_large-v2.1")
    return _gliner_model


class FallbackNERExtractor:
    """Rule-based NER fallback when GLiNER is not available."""
    
    COMMON_NAMES = [
        "imran khan", "nawaz sharif", "shehbaz sharif", "asif zardari",
        "bilawal bhutto", "maryam nawaz", "fazlur rehman",
        "shaukat tarin", "miftah ismail", "ishaq dar"
    ]
    
    ORG_KEYWORDS = [
        "imf", "world bank", "supreme court", "election commission",
        "pti", "pml-n", "ppp", "jamiat", "pakistan", "government"
    ]
    
    def extract(self, text: str, labels: List[str] = None) -> List[Dict[str, Any]]:
        """Extract entities using simple rules."""
        text_lower = text.lower()
        entities = []
        seen = set()
        
        # Extract names
        for name in self.COMMON_NAMES:
            if name in text_lower:
                if name not in seen:
                    seen.add(name)
                    entities.append({
                        "name": name.title(),
                        "type": "Person",
                        "score": 0.7,
                        "summary": f"Political figure mentioned in text."
                    })
        
        # Extract organizations
        for org in self.ORG_KEYWORDS:
            if org in text_lower:
                if org not in seen:
                    seen.add(org)
                    entities.append({
                        "name": org.upper() if len(org) <= 4 else org.title(),
                        "type": "Organization",
                        "score": 0.6,
                        "summary": f"Organization or institution mentioned in text."
                    })
        
        # Extract capitalized phrases (potential proper nouns)
        import re
        for match in re.finditer(r'[A-Z][a-zA-Z\s]{2,20}(?:\s[A-Z][a-zA-Z]+)*', text):
            phrase = match.group().strip()
            if phrase.lower() not in seen and len(phrase) > 3:
                seen.add(phrase.lower())
                # Don't add if it's a sentence start
                start_pos = match.start()
                if start_pos == 0 or text[start_pos - 1] in '.!?\n':
                    continue
                entities.append({
                    "name": phrase,
                    "type": "Entity",
                    "score": 0.5,
                    "summary": f"Entity mentioned in text."
                })
        
        return entities


class NERExtractor:
    """Extract named entities using GLiNER (multilingual) with fallback."""
    
    DEFAULT_LABELS = [
        "Person",
        "Organization", 
        "Location",
        "PoliticalParty",
        "GovernmentBody",
        "Policy",
        "Event",
        "EconomicIndicator",
        "MediaOutlet"
    ]
    
    def __init__(self):
        self.llm = LLMClient()
        self.fallback = FallbackNERExtractor()
    
    def extract(self, text: str, labels: List[str] = None) -> List[Dict[str, Any]]:
        """Extract entities from text using GLiNER or fallback."""
        labels = labels or self.DEFAULT_LABELS
        
        if not GLINER_AVAILABLE:
            logger.info("Using fallback rule-based NER")
            return self.fallback.extract(text, labels)
        
        try:
            model = get_gliner_model()
            
            # GLiNER works better with shorter texts, so we chunk
            max_length = 1000
            if len(text) > max_length:
                chunks = [text[i:i+max_length] for i in range(0, len(text), max_length)]
            else:
                chunks = [text]
            
            all_entities = []
            seen_names = set()
            
            for chunk in chunks:
                entities = model.predict_entities(chunk, labels, threshold=0.5)
                for ent in entities:
                    name = ent["text"].strip()
                    if name.lower() not in seen_names and len(name) > 2:
                        seen_names.add(name.lower())
                        all_entities.append({
                            "name": name,
                            "type": ent["label"],
                            "score": ent.get("score", 0.0),
                            "summary": self._generate_summary(name, ent["label"], chunk)
                        })
            
            return all_entities
            
        except Exception as e:
            logger.error(f"GLiNER extraction failed: {e}")
            return self.fallback.extract(text, labels)
    
    def _generate_summary(self, name: str, entity_type: str, context: str) -> str:
        """Generate a brief summary for an entity from context."""
        # Find sentences containing the entity
        sentences = context.replace('?', '.').replace('!', '.').split('.')
        for sent in sentences:
            if name in sent:
                return sent.strip()[:200]
        return f"{entity_type} mentioned in the document."


class RelationExtractor:
    """Extract relations between entities using Gemini with JSON mode."""
    
    RELATION_TYPES = [
        "SUPPORTS",
        "OPPOSES",
        "WORKS_FOR",
        "LEADS",
        "MENTIONS",
        "CRITICIZES",
        "PROPOSED",
        "IMPLEMENTED",
        "RELATED_TO"
    ]
    
    def __init__(self):
        self.llm = LLMClient()
    
    def extract(self, text: str, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract relations between entities using LLM."""
        
        if len(entities) < 2:
            return []
        
        # Build entity list for prompt
        entity_list = "\n".join([
            f"- {e['name']} ({e['type']})"
            for e in entities[:30]  # Limit to avoid token overflow
        ])
        
        system_prompt = f"""You are a relation extraction assistant. Given a document and a list of entities, identify relations between them.

Available relation types: {', '.join(self.RELATION_TYPES)}

Rules:
- Only extract relations that are EXPLICITLY stated or strongly implied in the text.
- Do not hallucinate relations.
- A relation connects two entities with a specific relationship type.

Respond in JSON format:
{{
  "relations": [
    {{
      "source": "Entity Name",
      "target": "Entity Name", 
      "relation": "RELATION_TYPE",
      "evidence": "Short quote from text supporting this relation"
    }}
  ]
}}"""

        user_prompt = f"""Document text:
{text[:4000]}

Entities:
{entity_list}

Extract all explicit relations between these entities."""

        try:
            result = self.llm.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                json_mode=True,
                temperature=0.3
            )
            
            data = json.loads(result["content"])
            relations = data.get("relations", [])
            
            # Validate relations
            valid_relations = []
            entity_names = {e["name"] for e in entities}
            
            for rel in relations:
                if rel.get("source") in entity_names and rel.get("target") in entity_names:
                    if rel.get("relation", "").upper() in self.RELATION_TYPES:
                        valid_relations.append({
                            "source": rel["source"],
                            "target": rel["target"],
                            "relation": rel["relation"].upper(),
                            "evidence": rel.get("evidence", "")[:200]
                        })
            
            return valid_relations
            
        except Exception as e:
            logger.error(f"Relation extraction failed: {e}")
            return []


class NERREPipeline:
    """Combined NER + RE pipeline."""
    
    def __init__(self):
        self.ner = NERExtractor()
        self.re = RelationExtractor()
    
    def process(self, text: str) -> Dict[str, Any]:
        """Run full NER/RE pipeline on text."""
        logger.info("Starting NER/RE extraction...")
        
        # Step 1: NER
        entities = self.ner.extract(text)
        logger.info(f"Extracted {len(entities)} entities")
        
        # Step 2: RE
        relations = self.re.extract(text, entities)
        logger.info(f"Extracted {len(relations)} relations")
        
        return {
            "entities": entities,
            "relations": relations,
            "entity_count": len(entities),
            "relation_count": len(relations)
        }


# Global instance
ner_re_pipeline = NERREPipeline()
