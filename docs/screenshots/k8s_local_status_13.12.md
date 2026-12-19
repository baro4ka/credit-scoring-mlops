# K8s Status (19.12.2026, 20:45 UTC, Moscow minikube — real images)

## kubectl get pods -A

```
NAMESPACE     NAME                                READY   STATUS    RESTARTS       AGE
kube-system   coredns-7db6d8ff4d-8nqdb            1/1     Running   2              5d23h
kube-system   etcd-minikube                       1/1     Running   2              5d23h
kube-system   kube-apiserver-minikube             1/1     Running   2              5d23h
kube-system   kube-controller-manager-minikube    1/1     Running   2              5d23h
kube-system   kube-proxy-wxrkj                    1/1     Running   2              5d23h
kube-system   kube-scheduler-minikube             1/1     Running   2              5d23h
kube-system   storage-provisioner                 1/1     Running   5              5d23h
monitoring    alertmanager-675c57c8d5-pgjdv       1/1     Running   2              5d23h
monitoring    grafana-668ddbbcf4-fv5xv            1/1     Running   2              5d22h
monitoring    loki-74c55c789d-n78rr               1/1     Running   2              5d23h
monitoring    prometheus-5d9fcb7f46-5fks2         1/1     Running   2              5d23h
monitoring    promtail-h9lq4                      1/1     Running   2              5d23h
monitoring    victoria-metrics-67c7c6f7d4-2mqvn   1/1     Running   2              5d23h
production    credit-backend-5bb799fc8c-fqsg7     1/1     Running   0              72s
production    credit-backend-5bb799fc8c-j9fsj     1/1     Running   0              16m
production    credit-frontend-6c4b7c6b67-9254b    1/1     Running   0              16m
production    credit-frontend-6c4b7c6b67-f4qlv    1/1     Running   0              104s
staging       credit-backend-5bb799fc8c-88fmk     1/1     Running   0              16m
staging       credit-backend-5bb799fc8c-ssvnp     1/1     Running   0              65s
staging       credit-frontend-6c4b7c6b67-pwgpm    1/1     Running   0              68s
staging       credit-frontend-6c4b7c6b67-sj5rk    1/1     Running   0              16m
```

## kubectl get services -A

```
NAMESPACE     NAME               TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)                  AGE
default       kubernetes         ClusterIP   10.96.0.1        <none>        443/TCP                  5d23h
kube-system   kube-dns           ClusterIP   10.96.0.10       <none>        53/UDP,53/TCP,9153/TCP   5d23h
monitoring    alertmanager       ClusterIP   10.96.90.186     <none>        9093/TCP                 5d23h
monitoring    grafana            ClusterIP   10.107.185.241   <none>        3000/TCP                 5d23h
monitoring    loki               ClusterIP   10.111.237.29    <none>        3100/TCP,9096/TCP        5d23h
monitoring    prometheus         ClusterIP   10.109.126.161   <none>        9090/TCP                 5d23h
monitoring    victoria-metrics   ClusterIP   10.103.13.225    <none>        8428/TCP                 5d23h
production    credit-backend     ClusterIP   10.99.88.134     <none>        80/TCP -> 8000           5d23h
production    credit-frontend    ClusterIP   10.107.160.182   <none>        80/TCP -> 8000           5d23h
staging       credit-backend     ClusterIP   10.104.215.2     <none>        80/TCP -> 8000           5d23h
staging       credit-frontend    ClusterIP   10.110.74.206    <none>        80/TCP -> 8000           5d23h
```

## kubectl get hpa -A

```
NAMESPACE    NAME                 REFERENCE                   TARGETS                                     MINPODS   MAXPODS   REPLICAS   AGE
production   credit-backend-hpa   Deployment/credit-backend   cpu: <unknown>/70%, memory: <unknown>/80%   2         10        2          5d23h
staging      credit-backend-hpa   Deployment/credit-backend   cpu: <unknown>/70%, memory: <unknown>/80%   2         10        2          5d23h
```

## kubectl get deployments -A

```
NAMESPACE     NAME               READY   UP-TO-DATE   AVAILABLE   AGE
kube-system   coredns            1/1     1            1           5d23h
monitoring    alertmanager       1/1     1            1           5d23h
monitoring    grafana            1/1     1            1           5d23h
monitoring    loki               1/1     1            1           5d23h
monitoring    prometheus         1/1     1            1           5d23h
monitoring    victoria-metrics   1/1     1            1           5d23h
production    credit-backend     2/2     2            2           5d23h
production    credit-frontend    2/2     2            2           5d23h
staging       credit-backend     2/2     2            2           5d23h
staging       credit-frontend    2/2     2            2           5d23h
```

## Backend logs (staging) — Uvicorn/FastAPI + ONNX

```
INFO:     Started server process [1]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     10.244.0.1:56984 - "GET /health HTTP/1.1" 200 OK
INFO:     10.244.0.1:55480 - "GET /health HTTP/1.1" 200 OK
INFO:     10.244.0.1:55482 - "GET /health HTTP/1.1" 200 OK
INFO:     10.244.0.1:35620 - "GET /health HTTP/1.1" 200 OK
INFO:     10.244.0.1:36254 - "GET /health HTTP/1.1" 200 OK
```

## Frontend logs (staging)

```
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     10.244.0.1:46130 - "GET /health HTTP/1.1" 200 OK
INFO:     10.244.0.1:60190 - "GET /health HTTP/1.1" 200 OK
```

## Images

- Backend: `cr.yandex/crpk4u2d1dcukcnbk0jv/credit-backend:latest` (Uvicorn:8000, ONNX model)
- Frontend: `cr.yandex/crpk4u2d1dcukcnbk0jv/credit-frontend:latest` (Uvicorn:8000)
- imagePullSecrets: `yc-registry` (SA key auth)

## YC K8s Cluster (Terraform)

- Cluster: `credit-scoring-k8s` (catd42ls201afhtogjsr), v1.34, ru-central1-d
- Node: 2 vCPU / 4 GB RAM / 30 GB network-ssd (standard-v3, non-preemptible)
- Status: Running (node provisioning limited by YC zone capacity)
