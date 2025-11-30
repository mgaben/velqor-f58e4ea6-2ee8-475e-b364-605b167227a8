#!/bin/bash
# Quick installation script for Movie AI Helm Chart

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🎬 Movie AI Helm Chart Installer${NC}\n"

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v kubectl &> /dev/null; then
    echo -e "${RED}❌ kubectl not found. Please install kubectl first.${NC}"
    exit 1
fi

if ! command -v helm &> /dev/null; then
    echo -e "${RED}❌ helm not found. Please install Helm 3 first.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ kubectl found${NC}"
echo -e "${GREEN}✓ helm found${NC}\n"

# Get user input
read -p "Enter release name [movie-ai]: " RELEASE_NAME
RELEASE_NAME=${RELEASE_NAME:-movie-ai}

read -p "Enter namespace [movie-ai]: " NAMESPACE
NAMESPACE=${NAMESPACE:-movie-ai}

read -p "Enter environment (dev/production) [dev]: " ENVIRONMENT
ENVIRONMENT=${ENVIRONMENT:-dev}

read -sp "Enter OpenAI API key (optional): " OPENAI_KEY
echo

# Create namespace if it doesn't exist
if ! kubectl get namespace "$NAMESPACE" &> /dev/null; then
    echo -e "\n${YELLOW}Creating namespace: $NAMESPACE${NC}"
    kubectl create namespace "$NAMESPACE"
fi

# Prepare values file
VALUES_FILE="movie-ai/values-${ENVIRONMENT}.yaml"

if [ ! -f "$VALUES_FILE" ]; then
    echo -e "${RED}❌ Values file not found: $VALUES_FILE${NC}"
    echo "Available values files:"
    ls movie-ai/values*.yaml 2>/dev/null || echo "No values files found"
    exit 1
fi

# Create temporary values file with API key if provided
if [ -n "$OPENAI_KEY" ]; then
    TEMP_VALUES=$(mktemp)
    cat "$VALUES_FILE" > "$TEMP_VALUES"
    cat >> "$TEMP_VALUES" <<EOF

movieApi:
  secrets:
    openaiApiKey: "$OPENAI_KEY"
EOF
    VALUES_FILE="$TEMP_VALUES"
fi

# Install/Upgrade the chart
echo -e "\n${YELLOW}Installing Movie AI...${NC}"
echo "Release: $RELEASE_NAME"
echo "Namespace: $NAMESPACE"
echo "Environment: $ENVIRONMENT"
echo

helm upgrade --install "$RELEASE_NAME" ./movie-ai \
    --namespace "$NAMESPACE" \
    --values "$VALUES_FILE" \
    --wait \
    --timeout 10m

# Clean up temp file
if [ -n "$TEMP_VALUES" ]; then
    rm -f "$TEMP_VALUES"
fi

echo -e "\n${GREEN}✅ Installation complete!${NC}\n"

# Show status
echo -e "${YELLOW}Checking pod status...${NC}"
kubectl get pods -n "$NAMESPACE"

echo -e "\n${GREEN}📝 Next steps:${NC}"
echo ""
echo "1. Check pod status:"
echo "   kubectl get pods -n $NAMESPACE"
echo ""
echo "2. Access the API:"
echo "   kubectl port-forward -n $NAMESPACE svc/${RELEASE_NAME}-api 8000:8000"
echo "   Then open: http://localhost:8000/docs"
echo ""
echo "3. Access OpenSearch Dashboards:"
echo "   kubectl port-forward -n $NAMESPACE svc/${RELEASE_NAME}-dashboards 5601:5601"
echo "   Then open: http://localhost:5601"
echo ""
echo "4. View logs:"
echo "   kubectl logs -n $NAMESPACE -l app.kubernetes.io/component=api -f"
echo ""
echo -e "${GREEN}Happy movie searching! 🍿${NC}"
