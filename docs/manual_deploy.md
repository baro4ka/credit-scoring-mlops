# Ручной деплой — credit-scoring-mlops (minikube на Moscow)

> 13.12.2026. Основной метод деплоя (CI/CD из GitHub не работает с minikube — API локальный).
> CI/CD-конфиг (`.github/workflows/ci-cd.yml`) остаётся в репо как артефакт.

## Требования
- SSH-доступ к Moscow: `luchi@100.69.250.85`, key `C:\Users\user\.ssh\id_ed25519`
- Minikube запущен: `C:\Users\luchi.home-pc\Downloads\tools\minikube.exe`
- K8s manifests на Moscow: `C:\Users\luchi.home-pc\Downloads\k8s\`

## Быстрый деплой (полный)

```powershell
# 1. SSH на Moscow
ssh -i C:\Users\user\.ssh\id_ed25519 luchi@100.69.250.85

# 2. На Moscow — переменные
$tools = "C:\Users\luchi.home-pc\Downloads\tools"
$k8s = "$tools\kubectl.exe"
$base = "C:\Users\luchi.home-pc\Downloads\k8s"

# 3. Namespace'ы (идемпотентно)
& $k8s create namespace staging --dry-run=client -o yaml | & $k8s apply -f -
& $k8s create namespace production --dry-run=client -o yaml | & $k8s apply -f -
& $k8s create namespace monitoring --dry-run=client -o yaml | & $k8s apply -f -

# 4. Monitoring
& $k8s -n monitoring apply -f "$base\monitoring\"

# 5. Backend + Frontend (staging)
& $k8s -n staging apply -f "$base\backend\deployment.yaml"
& $k8s -n staging apply -f "$base\frontend\deployment.yaml"
& $k8s -n staging apply -f "$base\hpa.yaml"

# 6. Backend + Frontend (production)
& $k8s -n production apply -f "$base\backend\deployment.yaml"
& $k8s -n production apply -f "$base\frontend\deployment.yaml"
& $k8s -n production apply -f "$base\hpa.yaml"

# 7. Проверка
& $k8s get pods -A
& $k8s get svc -A
& $k8s get hpa -A
```

## Обновление образа (после push в реестр)

```powershell
# На Moscow:
& $k8s -n staging set image deployment/credit-backend backend=cr.yandex/crpk4u2d1dcukcnbk0jv/credit-backend:<sha>
& $k8s -n production set image deployment/credit-backend backend=cr.yandex/crpk4u2d1dcukcnbk0jv/credit-backend:<sha>
& $k8s -n staging rollout status deployment/credit-backend
& $k8s -n production rollout status deployment/credit-backend
```

## Откат

```powershell
& $k8s -n staging rollout undo deployment/credit-backend
& $k8s -n production rollout undo deployment/credit-backend
```

## Проверка сервисов

```powershell
# Backend health
& $k8s -n staging port-forward svc/credit-backend 8000:80
# -> curl http://localhost:8000/health

# Grafana
& $tools\minikube.exe service grafana -n monitoring --url
# -> http://<ip>:<port> (admin / GRAFANA_ADMIN_PASSWORD)

# Логи
& $k8s -n production logs deploy/credit-backend --tail=20
& $k8s -n production logs deploy/credit-frontend --tail=10
```

## Текущий статус (13.12.2026)

| Namespace | Ресурсы | Статус |
|---|---|---|
| monitoring | grafana, prometheus, loki, alertmanager, victoria-metrics, promtail | Running |
| staging | credit-backend (2), credit-frontend (2), HPA | Running |
| production | credit-backend (2), credit-frontend (2), HPA | Running |

**Образы**: `nginx:latest` (замена YC-образов — реестр недоступен с Moscow).
