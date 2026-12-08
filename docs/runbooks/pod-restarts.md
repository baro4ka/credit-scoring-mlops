# Pod Restarts

## Alert
- **Name**: PodRestarting
- **Severity**: warning
- **Condition**: `rate(kube_pod_container_status_restarts_total[15m]) > 0` for 5m

## Symptom
One or more credit-backend pods are restarting repeatedly.

## Diagnostics

```bash
# 1. Check pod status and restart count
kubectl -n default get pods -l app=credit-backend -o wide

# 2. Check last termination reason
kubectl -n default describe pod <pod-name> | grep -A10 "Last State"

# 3. Check events
kubectl -n default get events --sort-by=.lastTimestamp | grep -i "credit-backend\|OOM\|Kill"

# 4. Check logs from previous container
kubectl -n default logs <pod-name> --previous --tail=50

# 5. Check resource usage
kubectl -n default top pods -l app=credit-backend
```

## Common Causes

| Cause | Last State | Fix |
|---|---|---|
| OOMKilled | OOMKilled | Increase memory limit |
| Liveness probe failure | Error / Exit 1 | Fix health endpoint, increase timeout |
| Crash on startup | Error / Exit 1 | Check logs, fix config/model |
| Node pressure | Evicted | Check node resources, add nodes |
| Image pull failure | ImagePullBackOff | Check registry credentials, image tag |

## Resolution

1. **OOMKilled**: `kubectl -n default set resources deployment/credit-backend -c backend --limits=memory=1Gi`
2. **Liveness probe**: Check `/health` endpoint, increase `initialDelaySeconds`
3. **Crash on startup**: Check logs, verify model file exists, check ConfigMap/Secret
4. **ImagePullBackOff**: `kubectl -n default describe pod <pod> | grep -A5 "Image"`
5. **Evicted**: Check node: `kubectl describe node <node> | grep -A5 "Conditions"`

## Prevention
- Memory limit: 512Mi (ONNX model ~2.5MB, Python ~100MB)
- Liveness probe: `/health`, initialDelay=15s, period=10s
- Readiness probe: `/health`, initialDelay=5s, period=5s
