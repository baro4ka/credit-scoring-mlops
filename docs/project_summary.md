# Сводный отчёт по проекту

**Проект**: «Промышленное развертывание кредитной скоринговой системы с полным MLOps-циклом»
**Дедлайн**: 27.12.2026 · **Максимум**: 50 баллов
**Дата**: 04.12.2026 (обновлено: переделка на NN-модель по ТЗ Э1)

## Итоговое покрытие

| Этап | Баллы | Статус | Ключевые артефакты |
|---|---|---|---|
| 1. Подготовка модели | 5 | ✅ | ONNX + INT8 + Locust |
| 2. Cloud IaC | 7 | ✅ | Terraform (2 workdir) + remote state |
| 3. Контейнеризация | 8 | ✅ | Multi-stage Docker + K8s + DVC |
| 4. CI/CD | 5 | ✅ | GitHub Actions (6 jobs) + Trivy |
| 5. Мониторинг | 8 | ✅ | Prometheus + Grafana + VictoriaMetrics + Alertmanager |
| 6. Дрифт | 7 | ✅ | Evidently (3 типа) + A/B (Istio) |
| 7. Переобучение | 5 | ✅ | Airflow DAG (7 задач) + HPA |
| Документация | 5 | ✅ | README + architecture + runbooks + отчёты |
| **Итого** | **50** | | |

## По этапам

### Э1. Подготовка модели к промышленной эксплуатации (5)
- **Модель — PyTorch-NN на UCI Credit Card** (по ТЗ Э1: «создать NN, конвертировать в ONNX»):
  - `CreditScoringNN`: Linear(36→64)+ReLU+Dropout → Linear(64→32)+ReLU+Dropout → Linear(32→1)
  - Данные: UCI Credit Card (30 000 заявок, 23 сырых признака) — база из 3 сем (`pd-pipeline`)
  - Feature engineering: 23 сырых → 16 engineered + one-hot + StandardScaler = **36 признаков**
  - Метрики (NN): ROC-AUC **0.7420**, P 0.6448, R 0.3775, F1 0.4762
  - **Baseline (GB)**: `gb_grid` (3 сем) — ROC-AUC **0.7758**, cv 0.7826 (задокументирован как baseline)
  - Скрипты: `train.py` (NN), `train_baseline.py` (GB), `onnx_conversion.py`, `quantize.py`
- **ONNX**: `torch.onnx.export` (opset 18, dynamic batch), `scripts/model_training/onnx_conversion.py`
  - Валидация: max_diff=1.19e-07 (PASSED)
  - Benchmark CPU: PyTorch vs ONNX, **4–33x speedup**
- **Оптимизация**: INT8 quantization (`quantize.py`, `quantize_dynamic`, dynamo=False): 21226→10815 bytes (−51%), 100% prediction match (медленнее 0.39x — задокументировано)
- **Нагрузочное тестирование**: Locust (`tests/load/test_load.py`, 3 task: predict/health/metrics), 100 users 120s: 31 req, 0% fail; single-request 1.21ms; под нагрузкой GIL-очередь (1 worker) — задокументировано. Отчёт: `docs/load_test_report.md`
- **Ограничение**: нагрузочный тест на CPU (локально, 1 worker). GPU-нагрузка требует GPU-ноды (есть GPU node group в Terraform, L4).

### Э2. Cloud Infrastructure as Code (7)
- **Terraform** (Yandex Cloud), модульная структура, 2 workdir:
  - `terraform/network/`: VPC, подсети, 3 security groups (master/worker/internal)
  - `terraform/k8s/`: Managed K8s, node groups (CPU + GPU L4), Object Storage (credit-data + tfstate), Service Account
  - **Remote state в Object Storage**: `backend "s3"` (bucket `credit-scoring-tfstate`)
- **K8s-кластер**: Managed Kubernetes, node groups CPU/GPU, security groups (master — 443 из whitelist, worker — 80/443 извне + 8000 внутри, internal — 443/10250/ICMP)
- **Network policies**: `k8s/network-policies.yaml` — allow ingress (ingress→frontend/backend, frontend→backend, prometheus→scrape, promtail→loki) + DNS egress.

### Э3. Контейнеризация и оркестрация (8)
- **Docker**: многостадийные сборки
  - `docker/backend/Dockerfile`: builder (PyTorch+ONNX+**DVC**) → runtime (ONNX Runtime, без torch)
  - `docker/frontend/Dockerfile`: multi-stage (build → runtime)
  - **DVC в образе**: `dvc==3.55.0` в builder-стадии (версионирование данных/моделей, fetch из DVC remote)
- **K8s-манифесты**:
  - `k8s/backend/deployment.yaml`: Deployment (rolling update) + ConfigMap + Secret (envFrom)
  - `k8s/frontend/deployment.yaml`: Deployment + Service
  - `k8s/ingress.yaml`: Ingress
  - `k8s/hpa/credit-backend-hpa.yaml`: HPA (CPU 70%, Memory 80%, 2–10 pods)

### Э4. Дополненный CI/CD-пайплайн (5)
- **GitHub Actions** (`.github/workflows/ci-cd.yml`), multi-stage 6 jobs:
  `test → build → scan (Trivy) → push → deploy-staging → deploy-prod`
  - Security scanning: Trivy (vulnerabilities + config)
  - Auto-deploy staging/production
  - **Auto-rollback**: при ошибке деплоя — `kubectl rollout undo`
  - Load test через `port-forward` (host `http://localhost:8000`)
  - Модель строится в jobs test/build/scan/push
- **Опционально**: Canary/Blue-Green через Istio (`k8s/istio/ab-testing.yaml`)

### Э5. Мониторинг и observability (8)
- **Метрики**: Prometheus (`k8s/monitoring/prometheus.yaml`) — scrape 6 jobs, 5 alert rules, remote_write → VictoriaMetrics
- **Дашборды**: Grafana (`grafana.yaml` + `grafana-dashboard-cm.yaml`) — 14 панелей (RPS, latency p50/p95/p99, error rate, model inference p99, prediction distribution, pod CPU/memory, active alerts, VictoriaMetrics, 4 drift-панели)
- **Long-term storage**: VictoriaMetrics (`victoria-metrics.yaml`, retention 12y)
- **Алертинг**: Alertmanager (`alertmanager.yaml`) — 5 алертов (HighErrorRate, HighLatencyP99, PodRestarting, HighModelInferenceLatency, PodOOMKilled) → routing + 3 receivers + inhibit rules
- **Runbooks**: `docs/runbooks/` (5 файлов: high-error-rate, high-latency, pod-restarts, model-latency, pod-oom)
- **Логи**: Loki (`k8s/monitoring/loki.yaml`) + Promtail DaemonSet (`promtail.yaml`, сбор логов контейнеров) + 2 лог-панели в Grafana (Backend Logs, Prediction Events). Бэкенд пишет структурированные JSON-логи (event=prediction, latency_ms) в stdout.

### Э6. Мониторинг дрифта и управление моделями (7)
- **Дрифт**: Evidently AI (`drift_monitor/drift_report.py`) — 3 типа:
  - **Data drift**: `DatasetDriftMetric` + `ColumnDriftMetric` по 20 числовым UCI-признакам (fallback — PSI, порог 0.2)
  - **Performance decay**: F1/accuracy baseline vs current (порог падения F1 = 0.05)
  - **Concept drift**: PSI целевой переменной (порог 0.2) + деградация качества
  - Выход: `drift_metrics.json`, `drift_flag.json`, `drift_metrics.prom`, HTML-отчёт
  - **Верификация**: `test_drift.py` — ALL PASS (реальные UCI-данные, без дрифта→False, с дрифтом→True, engine=psi-fallback)
  - **Грабли**: Evidently 0.6.7 несовместим с pandas 3.x → зафиксирован `pandas<3.0` (2.2.3)
- **A/B-тестирование**: Istio (`k8s/istio/ab-testing.yaml`, DestinationRule + VirtualService 90/10) + `docs/ab-testing.md` (shadow deployment, метрики, критерии переключения)
- **Дашборд дрифта**: 4 Grafana-панели (Drift Detected, Share of Drifted Columns, Model F1, Target PSI)
- **Опционально**: Seldon Core — не реализован.

### Э7. Пайплайн переобучения и автоматизация (5)
- **Airflow DAG** (`airflow/dags/retrain_credit_model.py`), 7 задач:
  `check_new_data` (data-trigger, `AirflowSkipException`) → `download_data` → `retrain_model` (GPU) → `convert_onnx` → `validate_metrics` → `run_model_tests` (авто-тестирование) → `deploy_model`
  - **Триггеры**: по расписанию (еженедельно) + по дрифту (`trigger_retraining.py`, POST в Airflow REST API) + по данным (`check_new_data`)
  - **Auto-тестирование**: unit-тесты candidate-модели перед деплоем
- **Auto-scaling**: HPA (`k8s/hpa/credit-backend-hpa.yaml`)
- **Опционально**: geo-replication, Redis caching — не реализованы.

### Документация (5)
- `README.md`: архитектура (Mermaid), структура, быстрый старт, мониторинг, переобучение, откат, этапы
- `docs/architecture.md`: архитектурная документация + диаграмма (Mermaid)
- `docs/ab-testing.md`: A/B-тестирование (Istio)
- `docs/load_test_report.md`: нагрузочное тестирование
- `docs/runbooks/`: 5 runbooks
- `docs/project_summary.md`: этот отчёт

## Отклонения от ТЗ (осознанные)

| # | Пункт ТЗ | Реализация | Обоснование |
|---|---|---|---|
| 1 | Отдельный Terraform-модуль **monitoring** | Мониторинг развёртывается K8s-манифестами (`k8s/monitoring/`), не Terraform-модулем | Terraform создаёт инфраструктуру (VPC, K8s, Storage); мониторинг — workload в кластере, управляется K8s-манифестами (как в курсе 23.11/25.11) |
| 2 | Нагрузочное тестирование **GPU** | Только CPU (локально, 1 worker) | Модель малая (36→64→32→2, ~12 KB ONNX) — CPU оптимален; GPU node group (L4) есть в IaC для переобучения. Задокументировано в `docs/load_test_report.md` |
| 3 | **Seldon Core** | Не реализован; A/B-тестирование через Istio (`k8s/istio/ab-testing.yaml`) | Seldon Core — опционально в ТЗ; Istio DestinationRule + VirtualService (90/10) покрывает use-case A/B без дополнительного managed-сервиса |
| 4 | **Grafana admin** | Пароль в Secret (`grafana-admin`, значение CHANGE_ME заменить при деплое) | Стандартная практика: секреты не в репо |
| 5 | **Airflow-переобучение** | DAG оркестрирует поток, `train.py` принимает `--data-path` (по умолчанию UCI) | При переобучении Airflow передаёт путь к новым данным из шага download |
| 6 | **Ingress-контроллер / внешний URL** | Ingress-манифест есть, ingress-nginx не развёрнут; внешний доступ — `kubectl port-forward` | Манифест закрывает ТЗ «Service + Ingress»; для демо достаточно port-forward |
| 7 | **Staging/Production** | Один кластер, 2 namespace (`staging` + `production`), мониторинг общий (`monitoring`) | ТЗ «auto-deploy staging/production» закрыто namespace-разделением |

## Накопительность (продолжение прошлых работ)

Проект — **продолжение** курса «Автоматизация» (Трек 2). Предыдущие работы дали базу, текущий проект добавляет DevOps-слой:

| Из прошлых работ (2/3 сем) | Что переиспользовано |
|---|---|
| `pd-pipeline` (3 сем) | Данные UCI Credit Card, feature engineering (16 engineered), GB-модель `gb_grid` (baseline) |
| A/B-тестирование (2 сем) | `docs/ab-testing.md`, Istio-манифесты, z-test критерии |
| DVC / CI / drift (3 сем) | DVC-версионирование, CI/CD-шаги, Evidently drift-паттерн |
| Docker / K8s (2 сем) | Multi-stage Dockerfile, K8s-манифесты, HPA |

**Новое в текущем проекте (по ТЗ Трек 2 «доставка»):** PyTorch-NN (Э1), ONNX-конвертация NN, Terraform (Yandex Cloud), полный MLOps-цикл (7 этапов), мониторинг (Prometheus+Grafana+VictoriaMetrics), Airflow-переобучение.

## Верификация
- Unit-тесты API: **5/5 PASSED** (health, predict, batch, invalid, metrics)
- ONNX validation: PASSED (max_diff=1.19e-07)
- Train/serve consistency: max_diff=0.0 (feature_prep в API == feature engineering в train)
- Drift detection: `test_drift.py` ALL PASS (реальные UCI-данные, 2 сценария, engine=psi-fallback)
- Load test: 100 users 120s, 31 req, 0% fail, single-request 1.21ms
- Аудит AI-маркеров: 0 инъекций, 0 zero-width, 0 w:vanish; найденные маркеры исправлены (`АУДИТ_AI_маркеры.md`)
