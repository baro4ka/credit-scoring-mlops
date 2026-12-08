# Pod OOMKilled

## Alert
- **Name**: PodOOMKilled
- **Severity**: critical
- **Condition**: `kube_pod_container_status_last_terminated_reason{reason="OOMKilled"} == 1` for 1m

## Symptom
Container was killed by the kernel due to exceeding memory limit.

## Diagnostics

```bash
# 1. Check which pod was OOMKilled
kubectl -n default get pods -l app=credit-backend -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.containerStatuses[*].lastState.terminated.reason}{"\n"}{end}'

# 2. Check memory usage
kubectl -n default top pods -l app=credit-backend

# 3. Check memory limit
kubectl -n default get deployment credit-backend -o jsonpath='{.spec.template.spec.containers[0].resources}'

# 4. Check if it's a one-time spike or recurring
kubectl -n default get events --sort-by=.lastTimestamp | grep -i "OOM"
```

## Common Causes

| Cause | Fix |
|---|---|
| Memory limit too low | Increase to 1Gi |
| Memory leak in Python | Check for unclosed sessions, large arrays |
| ONNX model loaded multiple times | Verify single InferenceSession |
| Large batch size in request | Limit input size in API |

## Resolution

1. **Immediate**: `kubectl -n default set resources deployment/credit-backend -c backend --limits=memory=1Gi`
2. **If recurring**: Profile memory usage, check for leaks
3. **If model-related**: Verify ONNX session is created once at startup (not per-request)

## Prevention
- Memory limit: 512Mi (normal) / 1Gi (burst)
- ONNX session created once at module level (not per-request)
- Input validation: limit array sizes in Pydantic model
