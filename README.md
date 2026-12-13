# Credit Scoring MLOps System

Промышленное развертывание кредитной скоринговой системы с полным MLOps-циклом.

## Архитектура

```mermaid
flowchart TB
    subgraph Data["Data Layer"]
        S3[(Object Storage)]
        DVC[DVC]
    end
    subgraph ML["ML Pipeline"]
        Train[PyTorch Training]
        ONNX[ONNX Conversion]
        Val[Validation]
        Airflow[Airflow DAG]
    end
    subgraph K8s["Yandex Managed K8s"]
        FE[FastAPI Frontend]
        BE[FastAPI Backend ONNX]
        HPA[HPA]
    end
    subgraph Monitoring["Observability"]
        Prom[Prometheus]
        Graf[Grafana]
        VM[VictoriaMetrics]
        Evid[Evidently Drift]
        Alert[Alertmanager]
    end
    subgraph CI["CI/CD"]
        GHA[GitHub Actions]
        Docker[Docker Build]
    end
    S3 --> Train
    DVC --> Train
    Train --> ONNX --> Val
    Val -->|better| Deploy[Deploy to K8s]
    Val -->|worse| Rollback[Rollback]
    Airflow --> Train
    Evid -->|drift| Airflow
    Deploy --> BE
    HPA --> BE
    FE --> BE
    BE --> Prom
    K8s --> Prom
    Prom --> VM
    Prom --> Graf
    VM --> Graf
    Prom --> Alert
    GHA --> Docker --> K8s
```

## Модель

**Продакшен-модель — PyTorch-NN на данных UCI Credit Card** (по ТЗ Э1: «создать NN, конвертировать в ONNX»).

| Параметр | Значение |
|---|---|
| Архитектура | `CreditScoringNN`: Linear(36→64)+ReLU+Dropout(0.3) → Linear(64→32)+ReLU+Dropout(0.2) → Linear(32→1) |
| Данные | UCI Credit Card (30 000 заявок, 23 сырых признака) — база из 3 сем (`pd-pipeline`) |
| Feature engineering | 23 сырых → 16 engineered + one-hot (SEX/EDUCATION/MARRIAGE/age_group) + StandardScaler = **36 признаков** |
| Метрики (NN) | ROC-AUC **0.7420**, P 0.6448, R 0.3775, F1 0.4762 |
| **Baseline (GB)** | `gb_grid` (3 сем): ROC-AUC **0.7758**, cv 0.7826 — задокументирован как baseline |
| ONNX | `torch.onnx.export` (opset 18), validation max_diff 1.19e-07, benchmark **4–33x** vs PyTorch |
| INT8 | `quantize_dynamic`, 51% меньше, 100% prediction match (медленнее — задокументировано) |

Скрипты: `scripts/model_training/` (`train.py` — NN, `train_baseline.py` — GB, `onnx_conversion.py`, `quantize.py`).

## Накопительность (продолжение прошлых работ)

Проект — **продолжение** курса «Автоматизация» (Трек 2). Предыдущие работы (2/3 семестр) дали базу, текущий проект добавляет DevOps-слой:

| Из прошлых работ (2/3 сем) | Что переиспользовано |
|---|---|
| `pd-pipeline` (3 сем) | Данные UCI Credit Card, feature engineering (16 engineered), GB-модель `gb_grid` (baseline) |
| A/B-тестирование (2 сем) | `docs/ab-testing.md`, Istio-манифесты, z-test критерии |
| DVC / CI / drift (3 сем) | DVC-версионирование, CI/CD-шаги, Evidently drift-паттерн |
| Docker / K8s (2 сем) | Multi-stage Dockerfile, K8s-манифесты, HPA |

**Новое в текущем проекте (по ТЗ Трек 2 «доставка»):** PyTorch-NN (Э1), ONNX-конвертация NN, Terraform (Yandex Cloud), полный MLOps-цикл (7 этапов), мониторинг (Prometheus+Grafana+VictoriaMetrics), Airflow-переобучение.

## Структура проекта

```
├── terraform/          # IaC: VPC, K8s, Storage (2 workdir: network + k8s)
├── docker/
│   ├── backend/        # FastAPI + ONNX inference (multi-stage)
│   └── frontend/       # FastAPI frontend
├── k8s/
│   ├── backend/        # Deployment, Service, ConfigMap, Secret
│   ├── frontend/       # Deployment, Service
│   ├── monitoring/     # Prometheus, Grafana, Alertmanager, VictoriaMetrics
│   ├── drift/          # Evidently CronJob
│   ├── hpa/            # HorizontalPodAutoscaler
│   └── istio/          # A/B testing (DestinationRule, VirtualService)
├── .github/workflows/  # CI/CD pipeline
├── drift_monitor/      # Evidently drift detection
├── airflow/dags/       # Retraining pipeline
├── scripts/
│   └── model_training/ # Training, ONNX conversion, quantization, benchmark
├── docs/
│   ├── architecture.md
│   ├── load_test_report.md
│   └── runbooks/       # Alert runbooks
└── tests/
    ├── unit/           # pytest (API)
    └── load/           # Locust
```

## Быстрый старт

```bash
# 1. Инфраструктура (Terraform, 2 workdir)
cd terraform/network && terraform init && terraform apply
cd ../k8s && terraform init && terraform apply

# 2. Сборка и push образов (build context = корень репозитория)
# Реестр: существующий cr.yandex/crpk4u2d1dcukcnbk0jv (вариант А). Сначала: docker login cr.yandex
docker build -f docker/backend/Dockerfile -t cr.yandex/crpk4u2d1dcukcnbk0jv/credit-backend:latest .
docker push cr.yandex/crpk4u2d1dcukcnbk0jv/credit-backend:latest
docker build -t cr.yandex/crpk4u2d1dcukcnbk0jv/credit-frontend:latest docker/frontend/
docker push cr.yandex/crpk4u2d1dcukcnbk0jv/credit-frontend:latest

# 3. Деплой в K8s
kubectl apply -f k8s/

# 4. Доступ
kubectl get ingress
```

## Мониторинг

| Инструмент | Доступ |
|---|---|
| Grafana | `kubectl port-forward -n monitoring svc/grafana 3000:3000` |
| Prometheus | `kubectl port-forward -n monitoring svc/prometheus 9090:9090` |
| VictoriaMetrics | через datasource в Grafana |
| Alertmanager | `kubectl port-forward -n monitoring svc/alertmanager 9093:9093` |

## Переобучение

```bash
# Ручной триггер
airflow dags trigger credit_model_retrain

# Дрифт-чек (ручной)
kubectl create job --from=cronjob/evidently-drift-check drift-manual-$(date +%s) -n monitoring
```

## Откат

```bash
kubectl rollout undo deployment/credit-backend
```

## Этапы проекта

| Этап | Статус | Файлы |
|---|---|---|
| 1. Подготовка модели (ONNX, quantization, load testing) | ✅ | `scripts/model_training/`, `tests/load/`, `docs/load_test_report.md` |
| 2. Cloud IaC (Terraform, K8s) | ✅ | `terraform/` |
| 3. Контейнеризация (Docker, K8s) | ✅ | `docker/`, `k8s/` |
| 4. CI/CD (GitHub Actions) | ✅ | `.github/workflows/ci-cd.yml` |
| 5. Мониторинг (Prometheus, Grafana, VictoriaMetrics, Alertmanager) | ✅ | `k8s/monitoring/` |
| 6. Дрифт (Evidently) | ✅ | `drift_monitor/`, `k8s/drift/`, `test_drift.py` |
| 7. Переобучение (Airflow) | ✅ | `airflow/dags/`, `drift_monitor/trigger_retraining.py` |
| Документация | ✅ | `README.md`, `docs/` (вкл. `ab-testing.md`, runbooks) |

## Отклонения от структуры ТЗ (осознанные)

| # | Пункт ТЗ | Реализация | Обоснование |
|---|---|---|---|
| 1 | Отдельный Terraform-модуль **monitoring** | Мониторинг развёртывается K8s-манифестами (`k8s/monitoring/`), не Terraform-модулем | Terraform создаёт инфраструктуру (VPC, K8s, Storage); мониторинг — workload в кластере, управляется K8s-манифестами (как в курсе 23.11/25.11) |
| 2 | Нагрузочное тестирование **GPU** | Только CPU (локально, 1 worker) | Модель малая (36→64→32→2, ~12 KB ONNX) — CPU оптимален; GPU node group (L4) есть в IaC для переобучения. Задокументировано в `docs/load_test_report.md` |
| 3 | **Seldon Core** | Не реализован; A/B-тестирование через Istio (`k8s/istio/ab-testing.yaml`) | Seldon Core — опционально в ТЗ; Istio DestinationRule + VirtualService (90/10) покрывает use-case A/B без дополнительного managed-сервиса |
| 4 | **Ingress-контроллер / внешний URL** | Ingress-манифест есть (`k8s/ingress.yaml`), но ingress-nginx в кластере не развёрнут; внешний доступ — через `kubectl port-forward` | Манифест Ingress закрывает требование ТЗ «Service + Ingress»; для демо-доступа достаточно port-forward (Grafana: `kubectl -n monitoring port-forward svc/grafana 3000:3000`) |
| 5 | **Staging/Production** | Один K8s-кластер, 2 namespace: `staging` + `production` (CI деплоит в оба) | Требование ТЗ «auto-deploy staging/production» закрыто namespace-разделением; мониторинг общий (namespace `monitoring`) |
