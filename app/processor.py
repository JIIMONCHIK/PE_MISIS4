from typing import List
from app.handlers import (
    RequestHandler, 
    LoggingHandler, 
    AuthenticationHandler, 
    ValidationHandler, 
    RateLimitingHandler,
    BusinessLogicHandler
)
from app.models import HttpRequest, HttpResponse


class RequestProcessor:
    """
    Процессор запросов, который строит и управляет цепью обязанностей.
    """
    
    def __init__(self):
        self.handlers: List[RequestHandler] = []
        self._build_chain()
    
    def _build_chain(self) -> None:
        """Построить цепь обработчиков в нужном порядке"""
        # Создаем обработчики
        logging_handler = LoggingHandler()
        auth_handler = AuthenticationHandler()
        validation_handler = ValidationHandler()
        rate_limit_handler = RateLimitingHandler(limit=5)
        business_logic_handler = BusinessLogicHandler()
        
        # Строим цепь: Logging -> Authentication -> Validation -> RateLimiting -> BusinessLogic
        logging_handler.set_next(auth_handler) \
                      .set_next(validation_handler) \
                      .set_next(rate_limit_handler) \
                      .set_next(business_logic_handler)
        
        self.handlers = [
            logging_handler,
            auth_handler,
            validation_handler,
            rate_limit_handler,
            business_logic_handler
        ]
        
        print("[PROCESSOR] Chain built: Logging -> Authentication -> Validation -> RateLimiting -> BusinessLogic")
    
    def process_request(self, request: HttpRequest) -> HttpResponse:
        """
        Обработать запрос через цепь обязанностей.
        
        Args:
            request: HTTP запрос
            
        Returns:
            HTTP ответ
        """
        print(f"\n{'='*60}")
        print(f"PROCESSING REQUEST from IP: {request.ip_address}")
        print(f"{'='*60}")
        
        # Начинаем обработку с первого обработчика в цепи
        if self.handlers:
            return self.handlers[0].handle(request)
        else:
            return HttpResponse.bad_request("No handlers configured")
    
    def add_handler(self, handler: RequestHandler, position: int = -1) -> None:
        """
        Добавить обработчик в цепь.
        
        Args:
            handler: Обработчик для добавления
            position: Позиция в цепи (-1 для конца)
        """
        if position < 0 or position >= len(self.handlers):
            self.handlers.append(handler)
        else:
            self.handlers.insert(position, handler)
        
        # Перестраиваем цепь
        self._rechain_handlers()
        print(f"[PROCESSOR] Handler added at position {position}")
    
    def remove_handler(self, handler_type: type) -> None:
        """
        Удалить обработчик из цепи по типу.
        
        Args:
            handler_type: Тип обработчика для удаления
        """
        self.handlers = [h for h in self.handlers if not isinstance(h, handler_type)]
        self._rechain_handlers()
        print(f"[PROCESSOR] Handler {handler_type.__name__} removed")
    
    def _rechain_handlers(self) -> None:
        """Перестроить цепочку связей между обработчиками"""
        for i in range(len(self.handlers) - 1):
            self.handlers[i].set_next(self.handlers[i + 1])
        
        # Последний обработчик не имеет следующего
        if self.handlers:
            last_handler = self.handlers[-1]
            last_handler._next_handler = None
    
    def get_handler_info(self) -> List[str]:
        """
        Получить информацию о текущей цепи обработчиков.
        
        Returns:
            Список имен обработчиков в порядке цепи
        """
        return [handler.__class__.__name__ for handler in self.handlers]