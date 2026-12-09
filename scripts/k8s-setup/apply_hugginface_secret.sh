if [ -z "${HF_READ_ACCESS_TOKEN}" ]; then
  # Keep going: the secret must exist because pipelines reference it, but transforms that
  # download gated HuggingFace models will fail until a real token is provided.
  echo "WARNING: HF_READ_ACCESS_TOKEN is not set, creating hf-secret with an empty token." >&2
  echo "         To set it: export HF_READ_ACCESS_TOKEN=<HuggingFace token> and re-run this script." >&2
fi

cat << EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: hf-secret
  namespace: kubeflow
type: Opaque
stringData:
      hf-token: "${HF_READ_ACCESS_TOKEN}"
EOF
