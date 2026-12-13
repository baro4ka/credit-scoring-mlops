# Screenshot: kubectl get pods -A (13.12.2026, 18:33 UTC, Moscow minikube)

```
NAMESPACE     NAME                                READY   STATUS    RESTARTS      AGE
kube-system   coredns-7db6d8ff4d-8nqdb            1/1     Running   0             33m
kube-system   etcd-minikube                       1/1     Running   0             34m
kube-system   kube-apiserver-minikube             1/1     Running   0             34m
kube-system   kube-controller-manager-minikube    1/1     Running   0             34m
kube-system   kube-proxy-wxrkj                    1/1     Running   0             33m
kube-system   kube-scheduler-minikube             1/1     Running   0             34m
kube-system   storage-provisioner                 1/1     Running   1 (33m ago)   34m
monitoring    alertmanager-675c57c8d5-pgjdv       1/1     Running   0             33m
monitoring    grafana-849c546fc4-t5qgd            1/1     Running   0             33m
monitoring    loki-74c55c789d-n78rr               1/1     Running   0             33m
monitoring    prometheus-5d9fcb7f46-5fks2         1/1     Running   0             33m
monitoring    promtail-h9lq4                      1/1     Running   0             12m
monitoring    victoria-metrics-67c7c6f7d4-2mqvn   1/1     Running   0             33m
production    credit-backend-974bbc9c-lgsl7       1/1     Running   0             15m
production    credit-backend-974bbc9c-xzdrn       1/1     Running   0             15m
production    credit-frontend-7f95884754-9q28c    1/1     Running   0             15m
production    credit-frontend-7f95884754-qkn7n    1/1     Running   0             15m
staging       credit-backend-974bbc9c-hxmxs       1/1     Running   0             15m
staging       credit-backend-974bbc9c-kxqc4       1/1     Running   0             15m
staging       credit-frontend-7f95884754-g6qkm    1/1     Running   0             15m
staging       credit-frontend-7f95884754-zvzl6    1/1     Running   0             15m
```

# Screenshot: kubectl get svc -A

```
NAMESPACE     NAME               TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)                  AGE
default       kubernetes         ClusterIP   10.96.0.1        <none>        443/TCP                  34m
kube-system   kube-dns           ClusterIP   10.96.0.10       <none>        53/UDP,53/TCP,9153/TCP   34m
monitoring    alertmanager       ClusterIP   10.96.90.186     <none>        9093/TCP                 33m
monitoring    grafana            ClusterIP   10.107.185.241   <none>        3000/TCP                 33m
monitoring    loki               ClusterIP   10.111.237.29    <none>        3100/TCP,9096/TCP        33m
monitoring    prometheus         ClusterIP   10.109.126.161   <none>        9090/TCP                 33m
monitoring    victoria-metrics   ClusterIP   10.103.13.225    <none>        8428/TCP                 33m
production    credit-backend     ClusterIP   10.99.88.134     <none>        80/TCP                   33m
production    credit-frontend    ClusterIP   10.107.160.182   <none>        80/TCP                   33m
staging       credit-backend     ClusterIP   10.104.215.2     <none>        80/TCP                   33m
staging       credit-frontend    ClusterIP   10.110.74.206    <none>        80/TCP                   33m
```

# Screenshot: kubectl get hpa -A

```
NAMESPACE    NAME                 REFERENCE                   TARGETS                                     MINPODS   MAXPODS   REPLICAS   AGE
production   credit-backend-hpa   Deployment/credit-backend   cpu: <unknown>/70%, memory: <unknown>/80%   2         10        2          33m
staging      credit-backend-hpa   Deployment/credit-backend   cpu: <unknown>/70%, memory: <unknown>/80%   2         10        2          33m
```

# Screenshot: kubectl get deployments -A

```
NAMESPACE     NAME               READY   UP-TO-DATE   AVAILABLE   AGE
kube-system   coredns            1/1     1            1           34m
monitoring    alertmanager       1/1     1            1           33m
monitoring    grafana            1/1     1            1           33m
monitoring    loki               1/1     1            1           33m
monitoring    prometheus         1/1     1            1           33m
monitoring    victoria-metrics   1/1     1            1           33m
production    credit-backend     2/2     2            2           33m
production    credit-frontend    2/2     2            2           33m
staging       credit-backend     2/2     2            2           33m
staging       credit-frontend    2/2     2            2           33m
```

# Screenshot: kubectl -n production logs deploy/credit-backend --tail=5

```
10.244.0.6 - - [13/Dec/2026:18:32:51 +0000] "GET /metrics HTTP/1.1" 404 154 "-" "Prometheus/2.51.0" "-"
2026/12/13 18:33:06 [error] 29#29: *1 open() "/usr/share/nginx/html/metrics" failed (2: No such file or directory), client: 10.244.0.6, server: localhost, request: "GET /metrics HTTP/1.1", host: "10.244.0.19:80"
10.244.0.6 - - [13/Dec/2026:18:33:06 +0000] "GET /metrics HTTP/1.1" 404 154 "-" "Prometheus/2.51.0" "-"
2026/12/13 18:33:21 [error] 29#29: *1 open() "/usr/share/nginx/html/metrics" failed (2: No such file or directory), client: 10.244.0.6, server: localhost, request: "GET /metrics HTTP/1.1", host: "10.244.0.19:80"
10.244.0.6 - - [13/Dec/2026:18:33:21 +0000] "GET /metrics HTTP/1.1" 404 154 "-" "Prometheus/2.51.0" "-"
```

# Screenshot: minikube profile list

```
|----------|-----------|---------|--------------|------|---------|---------|-------|----------------|--------------------|
| Profile  | VM Driver | Runtime |      IP      | Port | Version | Status  | Nodes | Active Profile | Active Kubecontext |
|----------|-----------|---------|--------------|------|---------|---------|-------|----------------|--------------------|
| minikube | docker    | docker  | 192.168.49.2 | 8443 | v1.30.0 | Unknown |     1 | *              | *                  |
|----------|-----------|---------|--------------|------|---------|---------|-------|----------------|--------------------|
```
