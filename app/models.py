from typing import Dict, Optional, Any
from pydantic import BaseModel


class HttpRequest(BaseModel):
    """Модель HTTP запроса"""
    ip_address: str
    headers: Dict[str, str]
    body: str
    user_id: Optional[str] = None
    
    def set_user_id(self, user_id: str) -> None:
        """Установить user_id для запроса"""
        self.user_id = user_id


class HttpResponse(BaseModel):
    """Модель HTTP ответа"""
    status_code: int
    body: str
    
    @classmethod
    def success(cls, body: str = "Request processed successfully") -> 'HttpResponse':
        """Создать успешный ответ"""
        return cls(status_code=200, body=body)
    
    @classmethod
    def unauthorized(cls, message: str = "Unauthorized") -> 'HttpResponse':
        """Создать ответ 401 Unauthorized"""
        return cls(status_code=401, body=message)
    
    @classmethod
    def bad_request(cls, message: str = "Bad Request") -> 'HttpResponse':
        """Создать ответ 400 Bad Request"""
        return cls(status_code=400, body=message)
    
    @classmethod
    def too_many_requests(cls, message: str = "Too Many Requests") -> 'HttpResponse':
        """Создать ответ 429 Too Many Requests"""
        return cls(status_code=429, body=message)