# A/B-тестирование моделей (Istio)

A/B-тестирование позволяет сравнивать production-модель (v1) и candidate-модель (v2) на реальном трафике перед полным переключением.

## Архитектура

```
Ingress
  └── VirtualService (credit-backend)
        ├── subset v1 (production)  ← 90% трафика
        └── subset v2 (candidate)   ← 10% трафика
```

- **DestinationRule** `k8s/istio/ab-testing.yaml` — определяет subsets `v1`/`v2` по label `version`.
- **VirtualService** — распределяет трафик 90/10.

## Развёртывание

1. Istio-меш должен быть установлен в кластере (istioctl init).
2. У обоих Deployment'ов (v1 и v2) должен быть label `version: v1` / `version: v2`.
3. `kubectl apply -f k8s/istio/ab-testing.yaml`.

## Метрики сравнения

Сравниваем v1 и v2 по бизнес-метрикам и качеству:

| Метрика | PromQL |
|---|---|
| Запросы по версии | `sum by (destination_version) (rate(istio_requests_total{destination_workload="credit-backend"}[5m]))` |
| Latency p95 по версии | `histogram_quantile(0.95, sum by (le, destination_version) (rate(istio_request_duration_milliseconds_bucket{destination_workload="credit-backend"}[5m])))` |
| Error rate по версии | `sum by (destination_version) (rate(istio_requests_total{destination_workload="credit-backend", response_code=~"5.."}[5m]))` |
| Распределение предсказаний | `sum by (predicted_class, version) (rate(model_predictions_total[5m]))` |

## Критерии переключения v2 → v1

Переключаем 100% трафика на v2, если за период A/B (≥ 24ч):
- Error rate v2 ≤ error rate v1
- Latency p95 v2 ≤ latency p95 v1 × 1.1
- Бизнес-метрика (одобрение/доход) v2 не хуже v1
- Дрифт v2 не выше дрифта v1

## Переключение

```bash
# 100% на v2
kubectl apply -f - <<'EOF'
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: credit-backend
  namespace: default
spec:
  hosts: [credit-backend]
  http:
    - route:
        - destination:
            host: credit-backend
            subset: v2
          weight: 100
EOF
```

## Shadow deployment (опционально)

Для shadow-режима v2 получает 100% трафика, но ответы не возвращаются клиенту:

```yaml
http:
  - route:
      - destination:
          host: credit-backend
          subset: v1
  - mirror:
      host: credit-backend
      subset: v2
    mirrorPercentage:
      value: 100
```

Сравниваем предсказания v1 и v2 (disagreement rate) без риска для клиентов.
