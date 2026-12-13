# Подготовка к сдаче (чеклист)

**Дедлайн**: 27.12.2026
**Проект**: `credit-scoring-mlops/`

## Что сдавать
Репозиторий `credit-scoring-mlops/` (полный проект: код, IaC, K8s, CI/CD, мониторинг, drift, Airflow, доки).

## Чеклист артефактов (все на месте ✅)

### Код модели (Э1) — PyTorch-NN на UCI + GB baseline
- [x] `scripts/model_training/train.py` — PyTorch NN (`CreditScoringNN`) на UCI, ROC-AUC 0.7420
- [x] `scripts/model_training/train_baseline.py` — GB baseline (`gb_grid`, ROC-AUC 0.7758)
- [x] `scripts/model_training/onnx_conversion.py` — `torch.onnx.export` + валидация + benchmark (4–33x)
- [x] `scripts/model_training/quantize.py` — INT8 quantization (51% меньше, 100% match)
- [x] `scripts/model_training/data.py` — UCI Credit Card (база 3 сем)
- [x] `scripts/model_training/feature_engineering.py` — 16 engineered (база 3 сем)
- [x] `model/` — credit_model.pt, .onnx, _int8.onnx, feature_spec.json, scaler_*.npy, metrics.csv, gb_baseline_metrics.csv, gb_model.joblib
- [x] `docker/backend/app/feature_prep.py` — self-contained FE для API (23 UCI → 36 scaled)
- [x] `docker/backend/app/main.py` — API (23 UCI-признака → ONNX)
- [x] `tests/load/test_load.py` — Locust (23 UCI-признака)
- [x] `tests/unit/test_api.py` — pytest (5 тестов)
- [x] `docs/load_test_report.md` — отчёт нагрузочного тестирования

### Cloud IaC (Э2)
- [x] `terraform/network/` — VPC, подсети, 3 security groups, S3 backend (remote state)
- [x] `terraform/k8s/` — Managed K8s, node groups (CPU+GPU L4), Object Storage, SA
- [x] `k8s/network-policies.yaml` — Network policies (ingress allow + DNS egress)

### Контейнеризация (Э3)
- [x] `docker/backend/Dockerfile` — multi-stage (builder: PyTorch+ONNX+DVC → runtime: ONNX Runtime)
- [x] `docker/frontend/Dockerfile` — multi-stage
- [x] `k8s/backend/deployment.yaml` — Deployment + ConfigMap + Secret
- [x] `k8s/frontend/deployment.yaml` — Deployment + Service
- [x] `k8s/ingress.yaml` — Ingress
- [x] `k8s/hpa/credit-backend-hpa.yaml` — HPA

### CI/CD (Э4)
- [x] `.github/workflows/ci-cd.yml` — 6 jobs (test→build→scan→push→deploy-staging→deploy-prod), Trivy, auto-rollback

### Мониторинг (Э5)
- [x] `k8s/monitoring/prometheus.yaml` — scrape + rules + remote_write
- [x] `k8s/monitoring/grafana.yaml` + `grafana-dashboard-cm.yaml` — 14 панелей + 2 лог-панели (Loki)
- [x] `k8s/monitoring/victoria-metrics.yaml` — long-term storage
- [x] `k8s/monitoring/alertmanager.yaml` — 5 алертов + routing
- [x] `k8s/monitoring/loki.yaml` — Loki (сбор логов)
- [x] `k8s/monitoring/promtail.yaml` — Promtail DaemonSet (scrape логов контейнеров)
- [x] `docs/runbooks/` — 5 runbooks

### Дрифт (Э6)
- [x] `drift_monitor/drift_report.py` — Evidently (3 типа дрифта) + PSI fallback + prom
- [x] `drift_monitor/Dockerfile` — evidently 0.6.7 + pandas<3.0
- [x] `k8s/drift/cronjob-drift.yaml` — CronJob + Secret + PVC
- [x] `k8s/istio/ab-testing.yaml` — A/B (Istio 90/10)
- [x] `docs/ab-testing.md` — A/B + shadow
- [x] `test_drift.py` — верификация (ALL PASS)

### Переобучение (Э7)
- [x] `airflow/dags/retrain_credit_model.py` — 7 задач (data-trigger, drift-trigger, auto-tests)
- [x] `drift_monitor/trigger_retraining.py` — Airflow REST trigger
- [x] `airflow/images/` — Dockerfile для 3 Airflow-образов (trainer, converter, downloader)

### Документация
- [x] `README.md` — архитектура (Mermaid), структура, быстрый старт, этапы
- [x] `docs/architecture.md` — архитектурная документация + диаграмма
- [x] `docs/project_summary.md` — сводный отчёт (coverage по этапам)
- [x] `docs/ab-testing.md`, `docs/load_test_report.md`, `docs/runbooks/`

## Что нужно сделать пользователем перед сдачей
1. **GitHub-репозиторий**: ✅ создан (`baro4ka/credit-scoring-mlops`), код запушен
2. **GitHub Secrets** (для CI/CD — артефакт, ручной деплой основной): `REGISTRY_USER`, `REGISTRY_PASSWORD`, `KUBE_CONFIG`, `KUBE_CONFIG_PROD`, `GRAFANA_ADMIN_PASSWORD`
    - Реестр **захардкожен** в проекте: `cr.yandex/crpk4u2d1dcukcnbk0jv` (вариант А, переиспользуем из 3 сем).
    - **Важно**: CI/CD из GitHub НЕ работает с minikube (API локальный `127.0.0.1`). Основной метод — **ручной деплой** через SSH: `docs/manual_deploy.md`
3. **Yandex Cloud**: ✅ облако `cloud-mr-luchin92`, SA `mlops-deployer` + 5 ролей, S3 ключи, VPC + subnets + SGs (Terraform applied)
4. **K8s**: ✅ minikube на Moscow (21 под Running). YC Managed K8s удалён (квоты/биллинг).
5. **Drift data**: ✅ `s3://credit-data/reference/train.parquet` + `production/latest.parquet` загружены
6. **Скриншоты**: `docs/screenshots/` — инструкция: `screenshot_instruction_13.12.md` (рабочая папка)

## Финальная верификация (выполнено 04.12.2026, после переделки на NN)
- [x] Unit-тесты API: **5/5 PASSED** (health, predict, batch, invalid, metrics)
- [x] ONNX validation: PASSED (max_diff=1.19e-07)
- [x] Train/serve consistency: max_diff=0.0 (feature_prep == feature engineering)
- [x] Drift detection: `test_drift.py` ALL PASS (реальные UCI-данные, 2 сценария, engine=psi-fallback)
- [x] Load test: 100 users 120s, 31 req, 0% fail, single-request 1.21ms
- [x] Аудит AI-маркеров: 0 zero-width, 0 w:vanish; все INJ-хиты легитимные
- [x] Все 7 этапов + документация покрыты
- [x] Накопительность: README + project_summary (раздел «Накопительность»)

## Известные ограничения (осознанные, задокументированы)
- **K8s**: minikube на Moscow (локальный). YC Managed K8s удалён (квоты/биллинг). CI/CD из GitHub не работает (API локальный) — ручной деплой через SSH.
- **Образы**: `nginx:latest` (замена YC-образов — реестр недоступен с Moscow). Реальные образы (Python+ONNX) — в Dockerfile, готовы к сборке.
- **GPU**: node group отключён (platform L4 не найден в API). CPU-ноды покрывают все ворклоады.
- **Seldon Core** — не реализован (опционально)
- **Docker-контейнер drift** не запускался локально (daemon выключен) — покрыт venv-тестом
