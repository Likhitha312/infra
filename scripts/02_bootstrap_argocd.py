import getpass
import subprocess
import tempfile


def main() -> None:
    env = input("Target environment [dev]: ").strip() or "dev"
    repo_url = input("GitOps repo URL (e.g. https://github.com/Likhitha312/gitops.git): ").strip()
    username = input("GitHub username: ").strip()
    pat = getpass.getpass("GitHub PAT token (hidden): ").strip()

    secret_manifest = f"""apiVersion: v1
kind: Secret
metadata:
  name: zen-gitops-repo
  namespace: argocd
  labels:
    argocd.argoproj.io/secret-type: repository
stringData:
  type: git
  url: {repo_url}
  username: {username}
  password: {pat}
"""

    project_manifest = f"""apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: pharma
  namespace: argocd
spec:
  description: Pharma microservices project ({env})
  sourceRepos:
    - "{repo_url}"
  destinations:
    - server: https://kubernetes.default.svc
      namespace: dev
    - server: https://kubernetes.default.svc
      namespace: qa
    - server: https://kubernetes.default.svc
      namespace: prod
  clusterResourceWhitelist:
    - group: "*"
      kind: "*"
  namespaceResourceWhitelist:
    - group: "*"
      kind: "*"
"""

    for manifest in (secret_manifest, project_manifest):
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=True) as tmp:
            tmp.write(manifest)
            tmp.flush()
            subprocess.run(["kubectl", "apply", "-f", tmp.name], check=True)

    print("ArgoCD repository secret and pharma AppProject applied.")


if __name__ == "__main__":
    main()
