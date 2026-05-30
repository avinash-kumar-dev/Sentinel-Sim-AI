"""Ingestion service: manual upload, text paste, event templates, Firecrawl URLs."""
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import fitz  # PyMuPDF
import httpx

from backend.config import settings
from backend.utils.urdu_normalize import urdu_normalizer

logger = logging.getLogger(__name__)


class TextExtractor:
    """Extract plain text from PDF, TXT, MD files."""
    
    @staticmethod
    def from_pdf(file_bytes: bytes) -> str:
        """Extract text from PDF bytes."""
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    
    @staticmethod
    def from_txt(file_bytes: bytes) -> str:
        """Extract text from TXT bytes."""
        return file_bytes.decode("utf-8", errors="ignore")
    
    @staticmethod
    def from_md(file_bytes: bytes) -> str:
        """Extract text from Markdown bytes (strip basic formatting)."""
        text = file_bytes.decode("utf-8", errors="ignore")
        # Very basic markdown stripping
        import re
        text = re.sub(r'[#*`]', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        return text
    
    @classmethod
    def extract(cls, file_bytes: bytes, filename: str) -> str:
        """Auto-detect format and extract text."""
        ext = Path(filename).suffix.lower()
        if ext == ".pdf":
            return cls.from_pdf(file_bytes)
        elif ext == ".md":
            return cls.from_md(file_bytes)
        else:
            return cls.from_txt(file_bytes)


class FirecrawlClient:
    """Fetch article text from URLs using Firecrawl API."""
    
    def __init__(self):
        self.api_key = settings.firecrawl_api_key
        self.base_url = "https://api.firecrawl.dev/v1"
    
    async def scrape(self, url: str) -> str:
        """Scrape a URL and return clean markdown text."""
        if not self.api_key:
            raise ValueError("Firecrawl API key not configured")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/scrape",
                headers=headers,
                json={"url": url, "formats": ["markdown"]}
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("success"):
                return data["data"]["markdown"]
            else:
                raise RuntimeError(f"Firecrawl failed: {data.get('error', 'Unknown error')}")


class EventTemplates:
    """Pre-built event templates with ontology hints and persona biases."""
    
    TEMPLATES = {
        "budget-2024": {
            "name": "Pakistan Federal Budget 2024-25",
            "description": "Annual budget announcement and public reaction simulation",
            "ontology_hints": [
                "FinanceMinister",
                "TaxPolicy", 
                "IMF",
                "OppositionParty",
                "PublicSector",
                "Inflation",
                "Deficit"
            ],
            "seed_topics": [
                "salary increase",
                "tax burden",
                "IMF conditions",
                "deficit target",
                "subsidy removal"
            ],
            "persona_bias": {
                "Urban Liberal": -0.3,
                "Religious Conservative": 0.0,
                "Karachi Business": -0.5,
                "PTI Partisan": -0.4,
                "PML-N Partisan": 0.2,
                "PPP Partisan": -0.1
            }
        },
        "election-2024": {
            "name": "Pakistan General Election 2024",
            "description": "Election week simulation with rigging allegations and protests",
            "ontology_hints": [
                "PoliticalParty",
                "ElectionCommission",
                "PollingStation",
                "Protest",
                "Coalition",
                "CaretakerGovernment"
            ],
            "seed_topics": [
                "rigging allegations",
                "vote count delay",
                "coalition talks",
                "protest march",
                "independent candidates"
            ],
            "persona_bias": {
                "Urban Liberal": -0.5,
                "Religious Conservative": 0.1,
                "PTI Partisan": -0.6,
                "PML-N Partisan": 0.3,
                "PPP Partisan": 0.0
            }
        },
        "imf-deal": {
            "name": "IMF Bailout Deal Approval",
            "description": "IMF deal negotiation and public reaction to austerity measures",
            "ontology_hints": [
                "IMF",
                "FinanceMinister",
                "Austerity",
                "Loan",
                "Conditionality",
                "OppositionParty"
            ],
            "seed_topics": [
                "austerity measures",
                "loan conditions",
                "inflation impact",
                "privatization",
                "tax reform"
            ],
            "persona_bias": {
                "Urban Liberal": -0.2,
                "Religious Conservative": -0.3,
                "Karachi Business": -0.4,
                "PTI Partisan": -0.5,
                "PML-N Partisan": 0.1
            }
        }
    }
    
    @classmethod
    def get_template(cls, template_id: str) -> Optional[Dict[str, Any]]:
        """Get a template by ID."""
        return cls.TEMPLATES.get(template_id)
    
    @classmethod
    def list_templates(cls) -> List[Dict[str, str]]:
        """List all available templates."""
        return [
            {"id": k, "name": v["name"], "description": v["description"]}
            for k, v in cls.TEMPLATES.items()
        ]
    
    @classmethod
    def apply_template_hints(cls, template_id: str, base_prompt: str) -> str:
        """Inject template ontology hints into a prompt."""
        template = cls.get_template(template_id)
        if not template:
            return base_prompt
        
        hints = ", ".join(template["ontology_hints"])
        topics = ", ".join(template["seed_topics"])
        
        enhanced = f"""{base_prompt}

Event context: {template['name']}
Suggested entity types to extract: {hints}
Key topics in this event: {topics}
"""
        return enhanced


class IngestionPipeline:
    """Main ingestion pipeline: normalize and prepare text for downstream processing."""
    
    @staticmethod
    def process_text(text: str, source: str = "manual") -> Dict[str, Any]:
        """Process raw text through normalization pipeline."""
        
        # Normalize Urdu/Roman Urdu
        normalized = urdu_normalizer.normalize(text)
        
        # Detect language mix
        language_mix = urdu_normalizer.detect_language_mix(text)
        
        # Basic chunking (300 chars, 30 overlap for Urdu)
        chunks = IngestionPipeline._chunk_text(normalized, chunk_size=300, overlap=30)
        
        return {
            "original_text": text,
            "normalized_text": normalized,
            "language_mix": language_mix,
            "chunks": chunks,
            "source": source,
            "char_count": len(text),
            "chunk_count": len(chunks)
        }
    
    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 300, overlap: int = 30) -> List[str]:
        """Split text into overlapping chunks."""
        if not text:
            return []
        
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = min(start + chunk_size, text_len)
            
            # Try to break at sentence boundary
            if end < text_len:
                # Look for sentence endings in the overlap region
                search_start = max(start + chunk_size - overlap, start)
                for i in range(end - 1, search_start, -1):
                    if text[i] in '.!?' and (i + 1 >= text_len or text[i + 1].isspace()):
                        end = i + 1
                        break
            
            chunks.append(text[start:end].strip())
            start = end - overlap if end < text_len else end
        
        return chunks


# Global instances
text_extractor = TextExtractor()
firecrawl_client = FirecrawlClient()
event_templates = EventTemplates()
ingestion_pipeline = IngestionPipeline()
