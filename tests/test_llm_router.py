"""Tests for LLM router and fallback mechanism."""

import pytest
from unittest.mock import patch, MagicMock

from app.llm.router import LLMRouter, get_llm_router


class TestLLMRouter:
    """Test cases for the multi-LLM router."""
    
    def test_router_initialization_with_single_provider(self):
        """Test router initializes with one available provider."""
        with patch('app.llm.router.settings') as mock_settings:
            mock_settings.default_llm_provider = "anthropic"
            mock_settings.get_enabled_llm_providers.return_value = ["anthropic"]
            mock_settings.anthropic_api_key = "test-key"
            mock_settings.openai_api_key = None
            mock_settings.google_api_key = None
            
            # Mock the ChatAnthropic class
            with patch('app.llm.router.ChatAnthropic') as mock_model:
                mock_model.return_value = MagicMock()
                
                router = LLMRouter()
                assert "anthropic" in router._models
                assert router.default_provider == "anthropic"
    
    def test_fallback_order_default_first(self):
        """Test that fallback order starts with default provider."""
        with patch('app.llm.router.settings') as mock_settings:
            mock_settings.default_llm_provider = "openai"
            mock_settings.get_enabled_llm_providers.return_value = ["anthropic", "openai"]
            mock_settings.anthropic_api_key = "test-key"
            mock_settings.openai_api_key = "test-key"
            mock_settings.google_api_key = None
            
            with patch('app.llm.router.ChatAnthropic'), \
                 patch('app.llm.router.ChatOpenAI'):
                
                router = LLMRouter()
                fallback_order = router._get_fallback_order()
                
                # Default provider should be first
                assert fallback_order[0] == "openai"
    
    @pytest.mark.asyncio
    async def test_invoke_success_on_first_try(self):
        """Test successful invocation on first provider."""
        with patch('app.llm.router.settings') as mock_settings:
            mock_settings.default_llm_provider = "anthropic"
            mock_settings.get_enabled_llm_providers.return_value = ["anthropic"]
            mock_settings.anthropic_api_key = "test-key"
            
            mock_response = MagicMock()
            mock_response.content = "Review response"
            
            with patch('app.llm.router.ChatAnthropic') as mock_model_class:
                mock_instance = MagicMock()
                mock_instance.ainvoke = pytest.mark.asyncio(lambda x: mock_response)
                mock_model_class.return_value = mock_instance
                
                router = LLMRouter()
                result = await router.invoke("Test prompt")
                
                assert result == "Review response"
                assert router.current_provider == "anthropic"
    
    @pytest.mark.asyncio
    async def test_invoke_fallback_on_failure(self):
        """Test fallback to secondary provider on failure."""
        with patch('app.llm.router.settings') as mock_settings:
            mock_settings.default_llm_provider = "anthropic"
            mock_settings.get_enabled_llm_providers.return_value = ["anthropic", "openai"]
            mock_settings.anthropic_api_key = "test-key"
            mock_settings.openai_api_key = "test-key"
            
            mock_response = MagicMock()
            mock_response.content = "Fallback response"
            
            with patch('app.llm.router.ChatAnthropic') as mock_anthropic, \
                 patch('app.llm.router.ChatOpenAI') as mock_openai:
                
                # First provider fails
                mock_anthropic.return_value.ainvoke.side_effect = Exception("API Error")
                
                # Second provider succeeds
                mock_openai.return_value.ainvoke = pytest.mark.asyncio(lambda x: mock_response)
                
                router = LLMRouter()
                result = await router.invoke("Test prompt")
                
                assert result == "Fallback response"
                assert router.current_provider == "openai"
