# GPU Memory Exhaustion Runbook

> Для GPU-развёртывания (node group `gpu-nodes`, GPU L4). Текущий backend работает на CPU (ONNX Runtime CPUExecutionProvider); runbook актуален при переносе инференса на GPU.

## Symptom
GPU memory usage > 90% (метрика `gpu_memory_usage_bytes`, алерт планируется).

## Diagnosis
1. Проверить использование GPU: `kubectl top pods -n default -l app=credit-backend` (CPU/RAM) + DCGM-метрики в Grafana (при развёрнутом DCGM exporter)
2. Проверить, не загружено ли несколько экземпляров модели в одном pod
3. Проверить batch size в inference-запросах
4. Проверить утечки памяти в ONNX-сессии

## Mitigation
- Уменьшить batch size для inference-запросов
- Масштабирование GPU node group: `kubectl scale deployment/credit-backend --replicas=N`
- Применить квантизацию (INT8) — уменьшает память модели (в проекте: 65.7% меньше)
- Перезапустить pod: `kubectl delete pod -n default -l app=credit-backend`

## Escalation
Если GPU memory стабильно > 90% при нормальной нагрузке:
- Более маленькая модель (pruning)
- Больше GPU-нод
- Другой тип GPU (больше VRAM)
