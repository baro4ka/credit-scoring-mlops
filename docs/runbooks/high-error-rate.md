# High Error Rate

## Alert
- **Name**: HighErrorRate
- **Severity**: critical
- **Condition**: `rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05` for 5m

## Symptom
>5% of requests return 5xx errors for more than 5 minutes.

## Diagnostics

```bash
# 1. Check pod status
kubectl -n default get pods -l app=credit-backend -o wide

# 2. Check recent logs
kubectl -n default logs deployment/credit-backend --tail=100

# 3. Check for OOMKilled
kubectl -n default get pods -l app=credit-backend -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.containerStatuses[*].lastState.terminated.reason}{"\n"}{end}'

# 4. Check resource usage
kubectl -n default top pods -l app=credit-backend

# 5. Check readiness/liveness probes
kubectl -n default describe pod -l app=credit-backend | grep -A5 "Readiness\|Liveness"
```

## Common Causes

| Cause | Fix |
|---|---|
| OOMKilled (memory limit too low) | Increase memory limit in Deployment |
| ONNX model file missing/corrupted | Check volume mount, redeploy |
| Upstream dependency failure | Check ingress, network policies |
| Bad deployment (broken image) | Rollback: `kubectl rollout undo deployment/credit-backend` |
| CPU throttling | Increase CPU limit |

## Resolution

1. **If OOMKilled**: `kubectl -n default set resources deployment/credit-backend -c backend --limits=memory=1Gi`
2. **If bad image**: `kubectl -n default rollout undo deployment/credit-backend`
3. **If resource starvation**: Scale up: `kubectl -n default scale deployment/credit-backend --replicas=3`
4. **If persistent**: Check Grafana dashboard for correlation with deployment events

## Prevention
- HPA configured (2-10 pods, CPU 70%)
- Resource requests/limits set
- Rolling update strategy (maxSurge=1, maxUnavailable=0)
