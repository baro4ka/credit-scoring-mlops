# High Latency (p99)

## Alert
- **Name**: HighLatencyP99
- **Severity**: warning
- **Condition**: `histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m])) > 0.5` for 5m

## Symptom
p99 request latency exceeds 500ms for more than 5 minutes.

## Diagnostics

```bash
# 1. Check pod CPU usage
kubectl -n default top pods -l app=credit-backend

# 2. Check if pods are CPU-throttled
kubectl -n default get pods -l app=credit-backend -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.containerStatuses[*].cpu}{"\n"}{end}'

# 3. Check HPA status
kubectl -n default get hpa credit-backend-hpa

# 4. Check model inference latency in Grafana
#    Panel: "Model Inference p99"

# 5. Check for GC pauses (Python)
kubectl -n default logs deployment/credit-backend --tail=50 | grep -i "gc\|memory\|slow"
```

## Common Causes

| Cause | Fix |
|---|---|
| CPU throttling (limit too low) | Increase CPU limit or scale out |
| Too many pods (contention) | Check HPA, reduce replicas |
| ONNX model not quantized | Use INT8 model (1.34x faster) |
| Network latency (ingress) | Check ingress controller, network policies |
| Memory pressure (GC) | Increase memory limit |

## Resolution

1. **If CPU-throttled**: `kubectl -n default set resources deployment/credit-backend -c backend --limits=cpu=2`
2. **If under-provisioned**: `kubectl -n default scale deployment/credit-backend --replicas=5`
3. **If HPA not working**: Check HPA metrics: `kubectl -n default describe hpa credit-backend-hpa`
4. **If model is slow**: Verify INT8 model is deployed (check image tag)

## Prevention
- HPA: 2-10 pods, CPU target 70%
- CPU limit: 1 core per pod (not throttled)
- INT8 quantized model (1.34x faster than FP32)
