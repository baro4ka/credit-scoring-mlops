# Архитектура системы

## Обзор
Кредитная скоринговая система с полным MLOps-циклом: от обучения модели до промышленного развёртывания, мониторинга и автоматического переобучения.

```mermaid
flowchart TB
    subgraph Data["Data Layer"]
        S3[(Object Storage<br/>training / production data)]
        DVC[DVC<br/>version control]
    end
    subgraph ML["ML Pipeline"]
        Train[PyTorch Training]
        ONNX[ONNX Conversion<br/>+ INT8 quantization]
        Val[Validation]
        Airflow[Airflow DAG<br/>retraining]
    end
    subgraph K8s["Yandex Managed K8s"]
        FE[FastAPI Frontend]
        BE[FastAPI Backend<br/>ONNX Inference]
        HPA[HPA]
    end
    subgraph Monitoring["Observability"]
        Prom[Prometheus]
        Graf[Grafana]
        VM[VictoriaMetrics]
        Evid[Evidently<br/>Drift Monitor]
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
    Evid -->|drift detected| Airflow
    Evid --> S3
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

## Компоненты

### Data Layer
- **Object Storage** (Yandex Cloud S3): обучающие данные, production-данные, модельные артефакты
- **DVC**: версионирование данных и моделей

### ML Pipeline
- **PyTorch Training**: обучение NN-модели (`CreditScoringNN`) на данных UCI Credit Card (23 сырых признака → 36 scaled). ROC-AUC 0.7420. Baseline — GB `gb_grid` (3 сем, ROC-AUC 0.7758)
- **ONNX Conversion**: `torch.onnx.export` (opset 18) + INT8 quantization для быстрого инференса (4–33x vs PyTorch)
- **Validation**: сравнение метрик candidate vs production
- **Airflow DAG**: оркестрация переобучения (еженедельно + по дрифту)

### K8s (Yandex Managed Kubernetes)
- **FastAPI Frontend**: веб-интерфейс
- **FastAPI Backend**: ONNX-инференс, `/predict`, `/health`, `/metrics`
- **HPA**: горизонтальное масштабирование (CPU 70%, Memory 80%)
- **Ingress**: маршрутизация трафика

### Observability
- **Prometheus**: сбор метрик (приложение + инфраструктура), remote_write в VictoriaMetrics
- **Grafana**: дашборд «Credit Scoring MLOps» (10 панелей: RPS, latency p50/p95/p99, error rate, model inference p99, prediction distribution, pod CPU/memory, active alerts, VictoriaMetrics)
- **VictoriaMetrics**: long-term storage для метрик (retention 12y)
- **Alertmanager**: 5 алертов (HighErrorRate, HighLatencyP99, PodRestarting, HighModelInferenceLatency, PodOOMKilled) → runbooks
- **Grafana drift-панели**: Drift Detected, Share of Drifted Columns, Model F1 (baseline vs current), Target PSI
- **Evidently AI**: мониторинг дрифта (CronJob, daily 03:00)

## Дрифт и переобучение (Э6 + Э7)

**Дрифт-монитор** (`drift_monitor/`, CronJob `evidently-drift-check`, daily 03:00):
- **Data drift**: Evidently `DatasetDriftMetric` + `ColumnDriftMetric` по 20 числовым UCI-признакам (fallback — PSI по признаку, порог 0.2)
- **Performance decay**: F1/accuracy baseline (reference) vs current, порог падения F1 = 0.05
- **Concept drift**: PSI целевой переменной (порог 0.2) + деградация качества
- Выход: `drift_metrics.json`, `drift_flag.json`, `drift_metrics.prom` (Prometheus textfile), HTML-отчёт Evidently
- `drift_detected = data_drift OR performance_decay OR concept_drift`

**Триггер переобучения** (`drift_monitor/trigger_retraining.py`):
- Читает `drift_flag.json`; при дрифте — POST в Airflow REST API `/api/v1/dags/credit_model_retrain/dagRuns`

**Airflow DAG** (`airflow/dags/retrain_credit_model.py`, 7 задач):
`check_new_data` → `download_data` → `retrain_model` (GPU) → `convert_onnx` → `validate_metrics` → `run_model_tests` → `deploy_model`
- Data trigger: если новых данных нет — `AirflowSkipException` (DAG не запускается впустую)
- Авто-тесты перед деплоем (unit + ONNX validation)
- Триггер по дрифту через `params` (от `trigger_retraining.py`)

**Верификация** (`test_drift.py`, реальные UCI-данные, 2 сценария):
- Без дрифта → `drift_detected=False` ✅
- С дрифтом → `drift_detected=True` (data + decay + concept) ✅
- Evidently работает на `pandas<3.0` (0.6.7 несовместим с pandas 3.x: удалён `infer_dtype_from_object`); локально — PSI-fallback

### CI/CD
- **GitHub Actions**: build → test → security scan → deploy → load test
- **Docker**: многостадийные сборки (build → runtime)
- **Стратегии**: rolling update, canary (Istio, опционально)

## Data Flow
```
Данные → DVC → Training → ONNX → Validation → Deploy → K8s
                                                    ↓
Production data → Evidently (drift) → Airflow → Retraining
                                                    ↓
K8s → Prometheus → Grafana / Alertmanager
K8s → VictoriaMetrics → Grafana
```

## Безопасность
- Security groups (Yandex VPC): master — 443 только из whitelist, worker — 80/443 извне + 8000 из внутренней сети, internal — 443/10250/ICMP между узлами K8s
- Secrets: S3-ключи в K8s Secrets
- Security scanning: Trivy (vulnerabilities + config) в CI/CD
- Network policies: не реализованы (задел — security groups на уровне VPC)
