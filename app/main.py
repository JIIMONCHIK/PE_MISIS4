from fastapi import FastAPI, HTTPException
from app.processor import RequestProcessor
from app.models import HttpRequest, HttpResponse
from app.schemas import (
    HttpRequestSchema, 
    HttpResponseSchema, 
    ChainInfoResponse,
    TestScenario
)
from app.handlers import *

app = FastAPI(
    title="Request Handler Service with Chain of Responsibility",
    description="Сервис обработки HTTP-запросов с использованием паттерна 'Цепочка обязанностей'",
    version="1.0.0"
)

# Инициализация процессора запросов
processor = RequestProcessor()


@app.get("/")
async def root():
    return {
        "service": "Request Handler Service",
        "version": "1.0.0",
        "pattern": "Chain of Responsibility",
        "endpoints": {
            "process": "/process (POST)",
            "chain_info": "/chain/info (GET)",
            "test_scenarios": "/test (GET)",
            "reset_rate_limit": "/rate-limit/reset (POST)",
            "health": "/health (GET)"
        }
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/process", response_model=HttpResponseSchema)
async def process_request(request_data: HttpRequestSchema):
    """
    Обработать HTTP запрос через цепь обязанностей
    
    Пример запроса:
    {
      "ip_address": "192.168.1.1",
      "headers": {"Authorization": "Bearer valid_token123"},
      "body": "{\"key\": \"value\"}"
    }
    """
    try:
        # Преобразуем схему в модель
        request = HttpRequest(
            ip_address=request_data.ip_address,
            headers=request_data.headers,
            body=request_data.body
        )
        
        # Обрабатываем через цепь
        response = processor.process_request(request)
        
        # Формируем информацию об обработке
        processing_info = f"Request from {request.ip_address} processed with status {response.status_code}"
        
        return HttpResponseSchema(
            status_code=response.status_code,
            body=response.body,
            processing_info=processing_info
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка обработки запроса: {str(e)}")


@app.get("/chain/info", response_model=ChainInfoResponse)
async def get_chain_info():
    """Получить информацию о текущей цепи обработчиков"""
    handlers = processor.get_handler_info()
    
    return ChainInfoResponse(
        handlers=handlers,
        total_handlers=len(handlers),
        chain_order=" -> ".join(handlers)
    )


@app.post("/rate-limit/reset")
async def reset_rate_limit(ip: str = None):
    """
    Сбросить счетчик рейт-лимита
    
    Параметры запроса:
    - ip: Конкретный IP для сброса (опционально)
    """
    try:
        # Находим RateLimitingHandler в цепи
        for handler in processor.handlers:
            if handler.__class__.__name__ == "RateLimitingHandler":
                handler.reset_counter(ip)
                message = f"Rate limit counter reset for {ip}" if ip else "All rate limit counters reset"
                return {"status": "success", "message": message}
        
        return {"status": "error", "message": "RateLimitingHandler not found in chain"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сброса счетчика: {str(e)}")


@app.get("/test")
async def run_test_scenarios():
    """Запустить тестовые сценарии из задания"""
    test_scenarios = [
        {
            "name": "Успешный запрос с валидным токеном и JSON",
            "request": HttpRequestSchema(
                ip_address="192.168.1.1",
                headers={"Authorization": "Bearer valid_token123"},
                body='{"key": "value"}'
            ),
            "expected_status": 200,
            "description": "Все проверки пройдены, возвращается успешный ответ"
        },
        {
            "name": "Запрос без токена",
            "request": HttpRequestSchema(
                ip_address="192.168.1.2",
                headers={},
                body='{"key": "value"}'
            ),
            "expected_status": 401,
            "description": "Аутентификация не пройдена, возвращается 401"
        },
        {
            "name": "Запрос с невалидным JSON",
            "request": HttpRequestSchema(
                ip_address="192.168.1.3",
                headers={"Authorization": "Bearer valid_token123"},
                body='invalid json'
            ),
            "expected_status": 400,
            "description": "Валидация не пройдена, возвращается 400"
        },
        {
            "name": "Превышение лимита запросов",
            "request": HttpRequestSchema(
                ip_address="192.168.1.4",
                headers={"Authorization": "Bearer valid_token123"},
                body='{"key": "value"}'
            ),
            "expected_status": 429,
            "description": "Рейт-лимит превышен, возвращается 429"
        }
    ]
    
    results = []
    
    # Сбрасываем рейт-лимит перед тестами
    await reset_rate_limit()
    
    print("\n" + "="*60)
    print("ТЕСТОВЫЕ СЦЕНАРИИ ИЗ ЗАДАНИЯ")
    print("="*60)
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\nСценарий {i}: {scenario['name']}")
        print(f"Описание: {scenario['description']}")
        
        # Особый случай для теста рейт-лимита
        if scenario["expected_status"] == 429:
            print("  Отправляем 6 запросов для превышения лимита (лимит = 5):")
            actual_status = 200
            for j in range(6):
                request = HttpRequest(
                    ip_address=scenario["request"].ip_address,
                    headers=scenario["request"].headers,
                    body=scenario["request"].body
                )
                response = processor.process_request(request)
                if j == 5:  # 6-й запрос должен получить 429
                    actual_status = response.status_code
                    print(f"    Запрос {j+1}: статус {response.status_code} - {response.body}")
                else:
                    print(f"    Запрос {j+1}: статус {response.status_code}")
        else:
            request = HttpRequest(
                ip_address=scenario["request"].ip_address,
                headers=scenario["request"].headers,
                body=scenario["request"].body
            )
            response = processor.process_request(request)
            actual_status = response.status_code
            print(f"  Статус: {response.status_code} - {response.body}")
        
        passed = actual_status == scenario["expected_status"]
        results.append({
            "scenario": scenario["name"],
            "expected_status": scenario["expected_status"],
            "actual_status": actual_status,
            "passed": passed
        })
        
        if passed:
            print("  ✓ ТЕСТ ПРОЙДЕН")
        else:
            print("  ✗ ТЕСТ НЕ ПРОЙДЕН")
    
    # Сводка
    print("\n" + "="*60)
    print("РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    print("="*60)
    
    passed_count = sum(1 for r in results if r["passed"])
    total_count = len(results)
    
    for result in results:
        status = "✓" if result["passed"] else "✗"
        print(f"{status} {result['scenario']}: ожидалось {result['expected_status']}, получено {result['actual_status']}")
    
    print(f"\nИтого: {passed_count}/{total_count} тестов пройдено")
    
    return {
        "results": results,
        "summary": {
            "total_scenarios": total_count,
            "passed": passed_count,
            "failed": total_count - passed_count,
            "success_rate": f"{(passed_count / total_count) * 100:.1f}%"
        }
    }


@app.get("/demo/flexibility")
async def demonstrate_chain_flexibility():
    """Демонстрация гибкости цепи: добавление, удаление, перестановка обработчиков"""
    demo_results = []
    
    print("\n" + "="*60)
    print("ДЕМОНСТРАЦИЯ ГИБКОСТИ ЦЕПИ ОБРАБОТЧИКОВ")
    print("="*60)
    
    # 1. Исходная цепь
    print("\n1. Исходная цепь обработчиков:")
    original_chain = processor.get_handler_info()
    print(f"   {' -> '.join(original_chain)}")
    demo_results.append({"step": "Исходная цепь", "chain": original_chain.copy()})
    
    # 2. Добавление нового обработчика
    print("\n2. Добавляем новый обработчик 'DebugHandler' в начало цепи:")
    from app.handlers import RequestHandler
    
    class DebugHandler(RequestHandler):
        """Пример дополнительного обработчика для демонстрации"""
        def handle(self, request: HttpRequest) -> HttpResponse:
            print(f"[DEBUG] Request received: IP={request.ip_address}, Headers={len(request.headers)}")
            return self._handle_next(request)
    
    debug_handler = DebugHandler()
    processor.add_handler(debug_handler, position=0)
    demo_results.append({"step": "Добавлен DebugHandler", "chain": processor.get_handler_info().copy()})
    print(f"   Новая цепь: {' -> '.join(processor.get_handler_info())}")
    
    # 3. Удаление обработчика
    print("\n3. Удаляем обработчик 'ValidationHandler':")
    processor.remove_handler(type(debug_handler))  # Удаляем DebugHandler чтобы не мешал тестам
    processor.remove_handler(ValidationHandler)
    demo_results.append({"step": "Удален ValidationHandler", "chain": processor.get_handler_info().copy()})
    print(f"   Новая цепь: {' -> '.join(processor.get_handler_info())}")
    
    # 4. Тестирование запроса с новой цепью
    print("\n4. Тестируем запрос без валидации JSON (ValidationHandler удален):")
    request = HttpRequest(
        ip_address="192.168.1.100",
        headers={"Authorization": "Bearer valid_token123"},
        body="invalid json but validation is removed"
    )
    response = processor.process_request(request)
    demo_results.append({
        "step": "Тест без валидации", 
        "status": response.status_code,
        "message": response.body
    })
    print(f"   Результат: статус {response.status_code}, сообщение: '{response.body}'")
    
    # 5. Восстанавливаем исходную цепь
    print("\n5. Восстанавливаем исходную цепь:")
    processor.remove_handler(DebugHandler)  # Если еще остался
    # Пересоздаем процессор для простоты
    global processor
    processor = RequestProcessor()
    demo_results.append({"step": "Цепь восстановлена", "chain": processor.get_handler_info().copy()})
    print(f"   Восстановленная цепь: {' -> '.join(processor.get_handler_info())}")
    
    return {
        "demo_steps": demo_results,
        "message": "Гибкость цепи продемонстрирована: можно добавлять, удалять и переставлять обработчики"
    }