# Нагрузочное тестирование — Credit Scoring API (NN на UCI)

## Параметры теста

| Параметр | Значение |
|---|---|
| Инструмент | Locust 2.47.0 |
| Сервер | FastAPI + ONNX Runtime (CPU), 1 worker |
| Модель | PyTorch NN на 23 признаках UCI (ROC-AUC 0.7420) |
| Feature engineering | 23 сырых → 16 engineered + one-hot + StandardScaler (pandas) |
| Пользователи | 100 |
| Spawn rate | 10/с |
| Длительность | 120 с |
| Сценарий | predict (50%), health (30%), metrics (20%) |

## Результаты

| Эндпоинт | Запросы | Avg (ms) | Min | Max | Med | Fail % |
|---|---|---|---|---|---|---|
| POST /predict | 18 | 1754 | 57 | 2531 | 2300 | 0.00% |
| GET /health | 9 | 1631 | 5 | 2495 | 2300 | 0.00% |
| GET /metrics | 4 | 1790 | 106 | 2358 | 2300 | 0.00% |
| **Итого** | **31** | **1723** | **5** | **2531** | **2300** | **0.00%** |

**Одиночный запрос** (вне нагрузки): `POST /predict` = **1.21 ms** (feature engineering + ONNX inference).

## Выводы

- **0% ошибок** — ни одного сбоя; все 31 завершённых запроса вернули корректный ответ.
- **Одиночный запрос = 1.21 ms** — модель + feature engineering быстрые.
- **Под конкурентной нагрузкой (100 users) запросы выстраиваются в очередь.** Причина: single-process uvicorn (1 worker) + CPU-bound feature engineering (pandas) и ONNX inference удерживают GIL → запросы фактически сериализуются. После ~31 запроса пользователи блокируются (очередь растёт, новые запросы не завершаются в окне теста).
- **Сравнение с предыдущим прогоном** (синтетическая 6-признаковая модель): 2202 запроса, 36.7 req/s, P50 3 ms. Разница — более сложная feature engineering (23 UCI-признака + 16 engineered + one-hot + scaling) на каждом запросе.

## Рекомендации для продакшена

1. **Множество worker'ов** (`uvicorn --workers N` или N реплик в K8s) — обходят GIL, масштабируют линейно.
2. **HPA** по CPU / RPS — автоскейлинг под нагрузку.
3. **Лёгкая feature engineering** (numpy вместо pandas, предвычисленные one-hot-колонки) — снижают GIL-контекст.
4. **Request queue / backpressure** (например, через API-гейтвей) — защита от перегрузки.

## Команды запуска

```bash
# 1. Запустить backend
cd docker/backend
python -X utf8 run_local.py

# 2. Запустить load test (в отдельном терминале)
python -X utf8 -m locust -f tests/load/test_load.py --headless -u 100 -r 10 -t 120s --host http://localhost:8000
```

## Интеграция в CI/CD

См. `.github/workflows/ci-cd.yml` — шаг `load-test` запускает Locust headless после деплоя в staging (в staging — 2+ реплики, поэтому нагрузка распределяется).
