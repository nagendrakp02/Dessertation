import json
from typing import Dict, Any, Optional
import logging
from rich.console import Console
from rich.panel import Panel

from .config import LLMConfig
from .llm_client import LLMClient

console = Console()
logger = logging.getLogger(__name__)


class IntentParser:
    """Parse natural language requests into structured infrastructure requirements."""
    
    def __init__(self, llm_config: LLMConfig):
        self.llm_client = LLMClient(llm_config)
        
    def parse_intent(self, user_request: str) -> Dict[str, Any]:
        """
        Parse natural language request into structured infrastructure requirements.
        
        Args:
            user_request: Natural language infrastructure request
            
        Returns:
            Structured infrastructure requirements
        """
        prompt = self._build_intent_parsing_prompt(user_request)
        
        try:
            response = self.llm_client.generate(prompt)
            return self._parse_llm_response(response)
        except Exception as e:
            logger.error(f"Failed to parse intent: {e}")
            return self._fallback_intent_parsing(user_request)
    
    def _build_intent_parsing_prompt(self, user_request: str) -> str:
        """Build prompt for intent parsing."""
        return f"""Parse the following natural language infrastructure request into structured JSON format.

Request: "{user_request}"

Extract the following information:
- Number of web servers
- Number of database servers
- Network requirements (private/public)
- Image preferences (ubuntu, centos, etc.)
- Storage requirements
- Any other infrastructure components

Return ONLY valid JSON with the following structure:
{{
    "infrastructure": {{
        "web_servers": <number>,
        "database_servers": <number>,
        "network": "private" or "public",
        "image": "ubuntu" or "centos" or "fedora" or "debian",
        "storage_gb": <number>
    }}
}}

If information is not specified, use reasonable defaults or null values."""
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response into structured format."""
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            json_str = response[json_start:json_end]
            
            parsed = json.loads(json_str)
            
            # Validate and normalize
            infrastructure = parsed.get("infrastructure", {})
            
            return {
                "web_servers": infrastructure.get("web_servers", 1),
                "database_servers": infrastructure.get("database_servers", 0),
                "network": infrastructure.get("network", "private"),
                "image": infrastructure.get("image", "ubuntu"),
                "storage_gb": infrastructure.get("storage_gb", 10),
                "raw_request": infrastructure
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            return self._fallback_intent_parsing(response)
    
    def _fallback_intent_parsing(self, user_request: str) -> Dict[str, Any]:
        """Fallback intent parsing using simple keyword matching."""
        request_lower = user_request.lower()
        
        # Simple keyword matching
        web_servers = self._extract_number(request_lower, ["web server", "webserver", "web"])
        database_servers = self._extract_number(request_lower, ["database", "db", "mysql", "postgres"])
        
        # Network type
        network = "private" if "private" in request_lower else "public"
        
        # Image type
        image = "ubuntu"
        if any(img in request_lower for img in ["centos", "cent os"]):
            image = "centos"
        elif "fedora" in request_lower:
            image = "fedora"
        elif "debian" in request_lower:
            image = "debian"
        
        # Storage
        storage_gb = 10
        if "storage" in request_lower:
            storage_gb = self._extract_number(request_lower, ["gb", "gigabyte"])
        
        return {
            "web_servers": max(1, web_servers),
            "database_servers": max(0, database_servers),
            "network": network,
            "image": image,
            "storage_gb": max(10, storage_gb),
            "raw_request": user_request
        }
    
    def _extract_number(self, text: str, keywords: list) -> int:
        """Extract number from text based on keywords."""
        for keyword in keywords:
            if keyword in text:
                # Look for number before keyword
                words = text.split()
                for i, word in enumerate(words):
                    if keyword in word and i > 0:
                        try:
                            return int(words[i-1])
                        except ValueError:
                            pass
        return 0