from typing import Union
from app.core.config import settings
from integrations.detectifai.client import RealDetectifAIClient
from integrations.detectifai.mock import MockDetectifAIClient

# Singleton mock instance for in-memory session persistence during testing
_mock_instance = MockDetectifAIClient()

def get_detectifai_client() -> Union[RealDetectifAIClient, MockDetectifAIClient]:
    """
    Factory function providing either the Real DetectifAI Client or the Mock Client
    based on configuration.
    """
    if settings.MOCK_DETECTIFAI or not settings.DETECTIF_API_KEY or settings.DETECTIF_API_KEY == "test_detectif_api_key":
        return _mock_instance
    return RealDetectifAIClient()
