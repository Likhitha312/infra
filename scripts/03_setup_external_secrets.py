import subprocess
import tempfile


def run(cmd: list[str], capture: bool = False) -> str:
    res = subprocess.run(cmd, check=True, text=True, capture_output=capture)
    return res.stdout.strip() if capture else ""


def main() -> None:
    region = input("AWS region [ap-southeast-2]: ").strip() or "ap-southeast-2"
    default_role = run(
        [
            "aws", "iam", "list-roles",
            "--query", "Roles[?contains(RoleName, 'eso-role')].Arn | [0]",
            "--output", "text",
        ],
        capture=True,
    )
    eso_role_arn = input(f"ESO IAM role ARN [{default_role}]: ").strip() or default_role

    run(["kubectl", "create", "namespace", "dev", "--dry-run=client", "-o", "yaml"])
    ns_yaml = run(["kubectl", "create", "namespace", "dev", "--dry-run=client", "-o", "yaml"], capture=True)
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=True) as tmp:
        tmp.write(ns_yaml)
        tmp.flush()
        run(["kubectl", "apply", "-f", tmp.name])

    run([
        "kubectl", "annotate", "serviceaccount", "external-secrets",
        "--namespace", "external-secrets",
        f"eks.amazonaws.com/role-arn={eso_role_arn}",
        "--overwrite",
    ])
    run(["kubectl", "rollout", "restart", "deployment/external-secrets", "-n", "external-secrets"])
    run(["kubectl", "rollout", "status", "deployment/external-secrets", "-n", "external-secrets", "--timeout=120s"])

    manifests = f"""apiVersion: external-secrets.io/v1
kind: ClusterSecretStore
metadata:
  name: aws-secrets-manager
spec:
  provider:
    aws:
      service: SecretsManager
      region: {region}
      auth:
        jwt:
          serviceAccountRef:
            name: external-secrets
            namespace: external-secrets
---
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: db-credentials
  namespace: dev
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: ClusterSecretStore
  target:
    name: db-credentials
    creationPolicy: Owner
  data:
    - secretKey: DB_USERNAME
      remoteRef:
        key: /pharma/dev/db-credentials
        property: username
    - secretKey: DB_PASSWORD
      remoteRef:
        key: /pharma/dev/db-credentials
        property: password
    - secretKey: SPRING_DATASOURCE_USERNAME
      remoteRef:
        key: /pharma/dev/db-credentials
        property: username
    - secretKey: SPRING_DATASOURCE_PASSWORD
      remoteRef:
        key: /pharma/dev/db-credentials
        property: password
    - secretKey: DB_HOST
      remoteRef:
        key: /pharma/dev/db-credentials
        property: host
---
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: jwt-secret
  namespace: dev
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: ClusterSecretStore
  target:
    name: jwt-secret
    creationPolicy: Owner
  data:
    - secretKey: JWT_SECRET
      remoteRef:
        key: /pharma/dev/jwt-secret
        property: secret
"""

    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=True) as tmp:
        tmp.write(manifests)
        tmp.flush()
        run(["kubectl", "apply", "-f", tmp.name])

    run(["kubectl", "get", "clustersecretstore"])
    run(["kubectl", "get", "externalsecret", "-n", "dev"])


if __name__ == "__main__":
    main()
