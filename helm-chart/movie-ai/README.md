# Movie AI Helm Chart

A Helm chart for deploying the Movie AI API application with Redis, OpenSearch, and Fluent Bit on Kubernetes.

## Components

- **Movie AI API**: FastAPI application with LangGraph for intelligent movie queries
- **Redis Stack**: Semantic caching with RediSearch
- **OpenSearch**: Log storage and search
- **OpenSearch Dashboards**: Log visualization
- **Fluent Bit**: Log aggregation and forwarding

## Prerequisites

- Kubernetes 1.19+
- Helm 3.0+
- PersistentVolume provisioner support in the underlying infrastructure
- OpenAI API key (for LLM functionality)

## Installation

### 1. Build the Docker Image

First, build your Movie AI API Docker image:

```bash
cd /path/to/movie_ai_api
docker build -t movie-ai-api:1.0.0 .
```

If using a remote registry, tag and push:

```bash
docker tag movie-ai-api:1.0.0 your-registry/movie-ai-api:1.0.0
docker push your-registry/movie-ai-api:1.0.0
```

### 2. Create a values file with your configuration

```bash
cat > my-values.yaml <<EOF
movieApi:
  image:
    repository: movie-ai-api  # or your-registry/movie-ai-api
    tag: "1.0.0"

  secrets:
    openaiApiKey: "sk-your-openai-api-key-here"

  ingress:
    enabled: true
    className: nginx
    hosts:
      - host: movie-ai.example.com
        paths:
          - path: /
            pathType: Prefix
EOF
```

### 3. Install the chart

```bash
# Add namespace (optional)
kubectl create namespace movie-ai

# Install the chart
helm install movie-ai ./helm-chart/movie-ai \
  --namespace movie-ai \
  --values my-values.yaml
```

### 4. Verify the installation

```bash
# Check pods
kubectl get pods -n movie-ai

# Check services
kubectl get svc -n movie-ai

# Check ingress (if enabled)
kubectl get ingress -n movie-ai
```

## Configuration

### Key Configuration Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `movieApi.replicaCount` | Number of API replicas | `1` |
| `movieApi.image.repository` | API image repository | `movie-ai-api` |
| `movieApi.image.tag` | API image tag | `latest` |
| `movieApi.secrets.openaiApiKey` | OpenAI API key | `""` |
| `movieApi.env.LLM_PROVIDER` | LLM provider (openai/ollama) | `openai` |
| `movieApi.env.ENABLE_SEMANTIC_CACHE` | Enable semantic caching | `true` |
| `movieApi.persistence.enabled` | Enable data persistence | `true` |
| `movieApi.persistence.size` | PVC size | `1Gi` |
| `redis.enabled` | Enable Redis | `true` |
| `redis.persistence.size` | Redis PVC size | `5Gi` |
| `opensearch.enabled` | Enable OpenSearch | `true` |
| `opensearch.persistence.size` | OpenSearch PVC size | `10Gi` |
| `fluentBit.enabled` | Enable Fluent Bit | `true` |

### Complete values.yaml

See `values.yaml` for all available configuration options.

## Accessing the Application

### Port Forwarding (Development)

```bash
# Access Movie AI API
kubectl port-forward -n movie-ai svc/movie-ai-api 8000:8000

# Access OpenSearch Dashboards
kubectl port-forward -n movie-ai svc/movie-ai-dashboards 5601:5601

# Access OpenSearch directly
kubectl port-forward -n movie-ai svc/movie-ai-opensearch 9200:9200
```

Then open:
- API: http://localhost:8000/docs
- Dashboards: http://localhost:5601

### Using Ingress (Production)

If ingress is enabled, access via your configured hostname:
- API: https://movie-ai.example.com/docs
- Dashboards: Configure separate ingress for dashboards if needed

## Viewing Logs in OpenSearch

1. Port-forward to OpenSearch Dashboards:
   ```bash
   kubectl port-forward -n movie-ai svc/movie-ai-dashboards 5601:5601
   ```

2. Open http://localhost:5601

3. Create index pattern: `movie-ai-*`

4. View logs in Discover section

## Upgrading

```bash
helm upgrade movie-ai ./helm-chart/movie-ai \
  --namespace movie-ai \
  --values my-values.yaml
```

## Uninstalling

```bash
# Uninstall the release
helm uninstall movie-ai --namespace movie-ai

# Delete PVCs (if you want to remove data)
kubectl delete pvc -n movie-ai --all
```

## Persistence

The chart creates PersistentVolumeClaims for:
- Movie AI API data (`/app/data`) - SQLite database
- Redis data
- OpenSearch data

To use a specific StorageClass:

```yaml
movieApi:
  persistence:
    storageClass: "fast-ssd"

redis:
  persistence:
    storageClass: "fast-ssd"

opensearch:
  persistence:
    storageClass: "standard"
```

## Security Notes

**Important**: This chart has security features disabled by default for development:
- OpenSearch security plugin is disabled
- Secrets are stored in plain Kubernetes secrets

For production:

1. Enable OpenSearch security:
   ```yaml
   opensearch:
     env:
       disableSecurity: "false"
   ```

2. Use external secrets management:
   - [External Secrets Operator](https://external-secrets.io/)
   - [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets)
   - Cloud provider secret managers (AWS Secrets Manager, GCP Secret Manager, etc.)

3. Configure TLS/SSL for ingress

4. Enable network policies

## Troubleshooting

### Pods not starting

Check pod status and logs:
```bash
kubectl get pods -n movie-ai
kubectl describe pod <pod-name> -n movie-ai
kubectl logs <pod-name> -n movie-ai
```

### No logs in OpenSearch

1. Check Fluent Bit is running:
   ```bash
   kubectl logs -n movie-ai -l app.kubernetes.io/component=fluent-bit
   ```

2. Verify OpenSearch is healthy:
   ```bash
   kubectl exec -n movie-ai <opensearch-pod> -- curl localhost:9200/_cluster/health
   ```

### Database not persisting

Verify PVC is bound:
```bash
kubectl get pvc -n movie-ai
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/yourusername/movie-ai-api/issues
- Documentation: https://github.com/yourusername/movie-ai-api

## License

[Your License Here]
