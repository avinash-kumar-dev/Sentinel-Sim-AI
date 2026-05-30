"""Unified LLM client with automatic fallback and demo mode."""
import json
import logging
import time
from typing import Any, Dict, List, Optional

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from backend.config import settings

logger = logging.getLogger(__name__)


class MockLLMClient:
    """Mock LLM client for local development without API keys."""
    
    def chat(self, messages, model=None, json_mode=False, temperature=0.7, max_retries=2):
        """Return a mock response based on the prompt content."""
        user_msg = messages[-1]["content"] if messages else ""
        
        # Simple pattern matching for common operations
        if "relation" in user_msg.lower() and json_mode:
            return {
                "content": json.dumps({
                    "relations": [
                        {"source": "Entity1", "target": "Entity2", "relation": "MENTIONS", "evidence": "Mock evidence"}
                    ]
                }),
                "model": "mock-model",
                "latency_ms": 100,
                "input_tokens": len(user_msg),
                "output_tokens": 50,
                "source": "mock",
            }
        elif json_mode:
            return {
                "content": json.dumps({"result": "mock result"}),
                "model": "mock-model",
                "latency_ms": 100,
                "input_tokens": len(user_msg),
                "output_tokens": 30,
                "source": "mock",
            }
        else:
            return {
                "content": "This is a mock response. Set GEMINI_API_KEY in .env for real LLM outputs.",
                "model": "mock-model",
                "latency_ms": 100,
                "input_tokens": len(user_msg),
                "output_tokens": 20,
                "source": "mock",
            }


class LLMClient:
    """Client that wraps Gemini (primary) and OpenRouter (fallback)."""
    
    def __init__(self):
        self.primary = None
        self.fallback = None
        self.mock = MockLLMClient()
        
        if not OPENAI_AVAILABLE:
            logger.warning("OpenAI package not installed. Using mock LLM client.")
            return
        
        # Only create real clients if API keys are configured
        if settings.gemini_api_key:
            try:
                self.primary = OpenAI(
                    api_key=settings.gemini_api_key,
                    base_url=settings.primary_base_url
                )
            except Exception as e:
                logger.warning(f"Failed to initialize primary LLM client: {e}")
        else:
            logger.warning("GEMINI_API_KEY not set. Using mock LLM responses.")
        
        if settings.openrouter_api_key:
            try:
                self.fallback = OpenAI(
                    api_key=settings.openrouter_api_key,
                    base_url=settings.fallback_base_url
                )
            except Exception as e:
                logger.warning(f"Failed to initialize fallback LLM client: {e}")
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_mode: bool = False,
        temperature: float = 0.7,
        max_retries: int = 2
    ) -> Dict[str, Any]:
        """Send chat completion with automatic fallback on rate limits."""
        
        # Use mock if no real clients available
        if self.primary is None and self.fallback is None:
            return self.mock.chat(messages, model, json_mode, temperature, max_retries)
        
        primary_model = model or settings.primary_model
        fallback_model = settings.fallback_model
        
        last_error = None
        
        for attempt in range(max_retries):
            # Try primary first
            if self.primary:
                try:
                    kwargs = {
                        "model": primary_model,
                        "messages": messages,
                        "temperature": temperature,
                    }
                    if json_mode:
                        kwargs["response_format"] = {"type": "json_object"}
                    
                    start = time.time()
                    response = self.primary.chat.completions.create(**kwargs)
                    latency = time.time() - start
                    
                    return {
                        "content": response.choices[0].message.content,
                        "model": primary_model,
                        "latency_ms": round(latency * 1000, 2),
                        "input_tokens": response.usage.prompt_tokens if response.usage else 0,
                        "output_tokens": response.usage.completion_tokens if response.usage else 0,
                        "source": "primary",
                    }
                except Exception as e:
                    last_error = e
                    
                    # Try fallback if available
                    if self.fallback and attempt == max_retries - 1:
                        try:
                            kwargs = {
                                "model": fallback_model,
                                "messages": messages,
                                "temperature": temperature,
                            }
                            if json_mode:
                                kwargs["response_format"] = {"type": "json_object"}
                            
                            start = time.time()
                            response = self.fallback.chat.completions.create(**kwargs)
                            latency = time.time() - start
                            
                            return {
                                "content": response.choices[0].message.content,
                                "model": fallback_model,
                                "latency_ms": round(latency * 1000, 2),
                                "input_tokens": response.usage.prompt_tokens if response.usage else 0,
                                "output_tokens": response.usage.completion_tokens if response.usage else 0,
                                "source": "fallback",
                            }
                        except Exception as fallback_error:
                            last_error = fallback_error
                    
                    time.sleep(1)
        
        # All retries exhausted - fall back to mock
        logger.warning(f"All LLM retries exhausted. Falling back to mock. Last error: {last_error}")
        return self.mock.chat(messages, model, json_mode, temperature, max_retries)
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings using local sentence-transformers (not API)."""
        raise NotImplementedError("Use KnowledgeStore.embed() for local embeddings")
