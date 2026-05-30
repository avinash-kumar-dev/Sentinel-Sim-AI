"""Unified LLM client with automatic fallback."""
import json
import time
from typing import Any, Dict, List, Optional

from openai import OpenAI

from backend.config import settings


class LLMClient:
    """Client that wraps Gemini (primary) and OpenRouter (fallback)."""
    
    def __init__(self):
        self.primary = OpenAI(
            api_key=settings.gemini_api_key,
            base_url=settings.primary_base_url
        )
        self.fallback: Optional[OpenAI] = None
        if settings.openrouter_api_key:
            self.fallback = OpenAI(
                api_key=settings.openrouter_api_key,
                base_url=settings.fallback_base_url
            )
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_mode: bool = False,
        temperature: float = 0.7,
        max_retries: int = 2
    ) -> Dict[str, Any]:
        """Send chat completion with automatic fallback on rate limits."""
        
        primary_model = model or settings.primary_model
        fallback_model = settings.fallback_model
        
        last_error = None
        
        for attempt in range(max_retries):
            # Try primary first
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
        
        raise RuntimeError(f"LLM call failed after {max_retries} attempts: {last_error}")
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings using local sentence-transformers (not API)."""
        # This is a placeholder - actual embedding happens in knowledge.py
        # We keep this here for interface consistency
        raise NotImplementedError("Use KnowledgeStore.embed() for local embeddings")
