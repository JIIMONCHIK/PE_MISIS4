from abc import ABC, abstractmethod
from typing import Optional, Dict
import json
from app.models import HttpRequest, HttpResponse


class RequestHandler(ABC):
    """
    Абстрактный класс обработчика в цепи обязанностей.
    Каждый обработчик может передать запрос следующему в цепи.
    """
    
    def __init__(self):
        self._next_handler: Optional['RequestHandler'] = None
    
    def set_next(self, handler: 'RequestHandler') -> 'RequestHandler':
        """
        Установить следующий обработчик в цепи.
        
        Args:
            handler: Следующий обработчик
            
        Returns:
            Обработчик (для fluent interface)
        """
        self._next_handler = handler
        return handler
    
    @abstractmethod
    def handle(self, request: HttpRequest) -> HttpResponse:
        """
        Обработать запрос.
        
        Args:
            request: HTTP запрос
            
        Returns:
            HTTP ответ
        """
        pass
    
    def _handle_next(self, request: HttpRequest) -> HttpResponse:
        """
        Передать запрос следующему обработчику в цепи.
        Если следующего обработчика нет, вернуть успешный ответ.
        
        Args:
            request: HTTP запрос
            
        Returns:
            HTTP ответ
        """
        if self._next_handler:
            return self._next_handler.handle(request)
        # Если нет следующего обработчика, вернуть успешный ответ
        user = request.user_id or "anonymous"
        return HttpResponse.success(f"Request processed successfully for user: {user}")


class LoggingHandler(RequestHandler):
    """
    Обработчик логирования.
    Всегда передает запрос дальше по цепи.
    """
    
    def handle(self, request: HttpRequest) -> HttpResponse:
        """Записать факт поступления запроса в лог"""
        print(f"[LOG] Request from IP: {request.ip_address}")
        return self._handle_next(request)


class AuthenticationHandler(RequestHandler):
    """
    Обработчик аутентификации.
    Проверяет наличие и валидность токена.
    """
    
    VALID_TOKEN = "valid_token123"
    
    def handle(self, request: HttpRequest) -> HttpResponse:
        """
        Проверить аутентификацию по токену.
        
        Требует заголовок: Authorization: Bearer valid_token123
        """
        auth_header = request.headers.get("Authorization", "")
        
        if not auth_header.startswith("Bearer "):
            print(f"[AUTH] No Bearer token for IP: {request.ip_address}")
            return HttpResponse.unauthorized("Missing or invalid Authorization header")
        
        token = auth_header[7:]  # Убираем "Bearer "
        
        if token != self.VALID_TOKEN:
            print(f"[AUTH] Invalid token for IP: {request.ip_address}")
            return HttpResponse.unauthorized("Invalid token")
        
        # Устанавливаем user_id для запроса
        request.set_user_id("user_42")
        print(f"[AUTH] User authenticated: user_42 from IP: {request.ip_address}")
        
        return self._handle_next(request)


class ValidationHandler(RequestHandler):
    """
    Обработчик валидации.
    Проверяет корректность JSON-тела запроса.
    """
    
    def handle(self, request: HttpRequest) -> HttpResponse:
        """Проверить, что тело запроса является валидным JSON"""
        body = request.body.strip()
        
        # Простая проверка на JSON
        if not (body.startswith("{") and body.endswith("}")):
            print(f"[VALIDATION] Invalid JSON format from IP: {request.ip_address}")
            return HttpResponse.bad_request("Invalid JSON format")
        
        try:
            # Пробуем распарсить JSON
            json.loads(body)
            print(f"[VALIDATION] JSON validated for IP: {request.ip_address}")
            return self._handle_next(request)
        except json.JSONDecodeError as e:
            print(f"[VALIDATION] JSON parsing error from IP: {request.ip_address}: {e}")
            return HttpResponse.bad_request(f"Invalid JSON: {str(e)}")


class RateLimitingHandler(RequestHandler):
    """
    Обработчик рейт-лимитинга.
    Ограничивает количество запросов с одного IP.
    """
    
    def __init__(self, limit: int = 5):
        """
        Args:
            limit: Максимальное количество запросов с одного IP
        """
        super().__init__()
        self.limit = limit
        self.request_counts: Dict[str, int] = {}
    
    def handle(self, request: HttpRequest) -> HttpResponse:
        """Проверить, не превышен ли лимит запросов для IP"""
        ip = request.ip_address
        current_count = self.request_counts.get(ip, 0)
        
        if current_count >= self.limit:
            print(f"[RATE LIMIT] Limit exceeded for IP: {ip}, count: {current_count}")
            return HttpResponse.too_many_requests(
                f"Rate limit exceeded. Maximum {self.limit} requests per IP."
            )
        
        # Увеличиваем счетчик
        self.request_counts[ip] = current_count + 1
        print(f"[RATE LIMIT] Request #{current_count + 1} from IP: {ip}")
        
        return self._handle_next(request)
    
    def reset_counter(self, ip: str = None) -> None:
        """
        Сбросить счетчик запросов.
        
        Args:
            ip: Конкретный IP для сброса. Если None - сбросить все счетчики.
        """
        if ip:
            if ip in self.request_counts:
                del self.request_counts[ip]
                print(f"[RATE LIMIT] Counter reset for IP: {ip}")
        else:
            self.request_counts.clear()
            print("[RATE LIMIT] All counters reset")


class BusinessLogicHandler(RequestHandler):
    """
    Обработчик бизнес-логики.
    Имитирует основную обработку запроса после всех проверок.
    """
    
    def handle(self, request: HttpRequest) -> HttpResponse:
        """Выполнить бизнес-логику обработки запроса"""
        user = request.user_id or "anonymous"
        print(f"[BUSINESS LOGIC] Processing request for user: {user}")
        
        # Имитация обработки бизнес-логики
        return HttpResponse.success(f"Request processed successfully for user: {user}")