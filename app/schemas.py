from pydantic import BaseModel
from typing import Dict, Optional, List


class HttpRequestSchema(BaseModel):
    """Схема для создания HTTP запроса через API"""
    ip_address: str
    headers: Dict[str, str]
    body: str


class HttpResponseSchema(BaseModel):
    """Схема HTTP ответа"""
    status_code: int
    body: str
    processing_info: Optional[str] = None


class ChainInfoResponse(BaseModel):
    """Схема информации о цепи обработчиков"""
    handlers: List[str]
    total_handlers: int
    chain_order: str


class TestScenario(BaseModel):
    """Схема тестового сценария"""
    name: str
    request: HttpRequestSchema
    expected_status: int
    description: str