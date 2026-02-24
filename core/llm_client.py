import json
import logging
from typing import Optional, Dict, Any
import requests
from rich.console import Console

from .config import LLMConfig

console = Console()
logger = logging.getLogger(__name__)


class LLMClient:
    """Client for interacting with LLM providers (Ollama, OpenAI)."""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.session = requests.Session()
        
    def generate(self, prompt: str) -> str:
        """
        Generate response from LLM.
        
        Args:
            prompt: Input prompt for the LLM
            
        Returns:
            Generated response text
        """
        if self.config.provider == "ollama":
            return self._generate_ollama(prompt)
        elif self.config.provider == "openai":
            return self._generate_openai(prompt)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.config.provider}")
    
    def _generate_ollama(self, prompt: str) -> str:
        """Generate response using Ollama."""
        try:
            response = self.session.post(
                f"{self.config.ollama_host}/api/generate",
                json={
                    "model": self.config.model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "")
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama request failed: {e}")
            return self._fallback_response()
        except Exception as e:
            logger.error(f"Ollama response parsing failed: {e}")
            return self._fallback_response()
    
    def _generate_openai(self, prompt: str) -> str:
        """Generate response using OpenAI API."""
        if not self.config.openai_api_key:
            raise ValueError("OpenAI API key not configured")
        
        try:
            headers = {
                "Authorization": f"Bearer {self.config.openai_api_key}",
                "Content-Type": "application/json"
            }
            
            response = self.session.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json={
                    "model": self.config.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 1000,
                    "temperature": 0.7
                },
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI request failed: {e}")
            return self._fallback_response()
        except Exception as e:
            logger.error(f"OpenAI response parsing failed: {e}")
            return self._fallback_response()
    
    def _fallback_response(self) -> str:
        """Return fallback response when LLM is unavailable."""
        return """{
    "infrastructure": {
        "web_servers": 1,
        "database_servers": 0,
        "network": "private",
        "image": "ubuntu",
        "storage_gb": 10
    }
}"""
    
    def is_available(self) -> bool:
        """Check if the LLM service is available."""
        try:
            if self.config.provider == "ollama":
                response = self.session.get(f"{self.config.ollama_host}/api/tags", timeout=5)
                return response.status_code == 200
            elif self.config.provider == "openai":
                # Simple check by making a minimal request
                headers = {
                    "Authorization": f"Bearer {self.config.openai_api_key}",
                    "Content-Type": "application/json"
                }
                response = self.session.post(
                    "https://api.openai.com/v1/models",
                    headers=headers,
                    timeout=5
                )
                return response.status_code == 200
        except:
            return False
        return False