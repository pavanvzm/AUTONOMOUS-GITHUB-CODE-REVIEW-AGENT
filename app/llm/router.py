"""Multi-LLM router with automatic fallback mechanism."""

import logging
from typing import Any, Optional

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.language_models.chat_models import BaseChatModel
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)


class LLMRouter:
    """
    Routes LLM requests with automatic fallback between providers.
    
    Priority order: default_provider -> alternative providers based on availability.
    """
    
    def __init__(self):
        self.default_provider = settings.default_llm_provider
        self.enabled_providers = settings.get_enabled_llm_providers()
        self.current_provider: Optional[str] = None
        self._models: dict[str, BaseChatModel] = {}
        
        self._initialize_models()
    
    def _initialize_models(self) -> None:
        """Initialize LLM models for all enabled providers."""
        
        if "anthropic" in self.enabled_providers and settings.anthropic_api_key:
            try:
                self._models["anthropic"] = ChatAnthropic(
                    model="claude-3-5-sonnet-20241022",
                    temperature=0.1,
                    max_tokens=4096,
                    api_key=settings.anthropic_api_key
                )
                logger.info("Initialized Anthropic Claude model")
            except Exception as e:
                logger.warning(f"Failed to initialize Anthropic: {e}")
        
        if "openai" in self.enabled_providers and settings.openai_api_key:
            try:
                self._models["openai"] = ChatOpenAI(
                    model="gpt-4o",
                    temperature=0.1,
                    max_tokens=4096,
                    api_key=settings.openai_api_key
                )
                logger.info("Initialized OpenAI GPT-4o model")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI: {e}")
        
        if "google" in self.enabled_providers and settings.google_api_key:
            try:
                self._models["google"] = ChatGoogleGenerativeAI(
                    model="gemini-1.5-pro",
                    temperature=0.1,
                    max_output_tokens=4096,
                    api_key=settings.google_api_key
                )
                logger.info("Initialized Google Gemini model")
            except Exception as e:
                logger.warning(f"Failed to initialize Google: {e}")
        
        if not self._models:
            raise ValueError("No LLM models could be initialized. Check API keys.")
    
    def _get_fallback_order(self) -> list[str]:
        """Get the ordered list of providers to try."""
        order = []
        
        # Start with default if available
        if self.default_provider in self._models:
            order.append(self.default_provider)
        
        # Add remaining providers
        for provider in ["anthropic", "openai", "google"]:
            if provider in self._models and provider not in order:
                order.append(provider)
        
        return order
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        reraise=True
    )
    async def invoke(self, prompt: str) -> str:
        """
        Invoke an LLM with automatic fallback.
        
        Args:
            prompt: The input prompt string.
            
        Returns:
            The LLM response content string.
            
        Raises:
            Exception: If all providers fail.
        """
        fallback_order = self._get_fallback_order()
        last_error = None
        
        for provider in fallback_order:
            try:
                logger.info(f"Attempting to use {provider}...")
                model = self._models[provider]
                
                response = await model.ainvoke(prompt)
                
                self.current_provider = provider
                logger.info(f"Successfully used {provider}")
                
                return response.content
                
            except Exception as e:
                logger.warning(f"{provider} failed: {e}")
                last_error = e
                continue
        
        logger.error("All LLM providers failed")
        raise last_error or Exception("All LLM providers failed")


# Global router instance
_router: Optional[LLMRouter] = None


def get_llm_router() -> LLMRouter:
    """Get or create the global LLM router instance."""
    global _router
    if _router is None:
        _router = LLMRouter()
    return _router
