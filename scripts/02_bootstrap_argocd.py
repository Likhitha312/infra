import getpass, subprocess, tempfile

def apply_yaml(text):
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=True) as f:
        f.write(text); f.flush()
        subprocess.run(["kubectl","apply","-f",f.name], check=True)

def main():
    env = input("Env [dev]: ").strip() or "dev"
    url = input("GitOps repo URL: ").strip()
    user = input("GitHub username: ").strip()
    pat = getpass.getpass("GitHub PAT: ").strip()
    apply_yaml(f"apiVersion: v1\nkind: Secret\nmetadata:\n  name: zen-gitops-repo\n  namespace: argocd\n  labels:\n    argocd.argoproj.io/secret-type: repository\nstringData:\n  type: git\n  url: {url}\n  username: {user}\n  password: {pat}\n")
    apply_yaml(f"apiVersion: argoproj.io/v1alpha1\nkind: AppProject\nmetadata:\n  name: pharma\n  namespace: argocd\nspec:\n  description: Pharma ({env})\n  sourceRepos:\n    - \"{url}\"\n  destinations:\n    - server: https://kubernetes.default.svc\n      namespace: dev\n    - server: https://kubernetes.default.svc\n      namespace: qa\n    - server: https://kubernetes.default.svc\n      namespace: prod\n  clusterResourceWhitelist:\n    - group: \"*\"\n      kind: \"*\"\n  namespaceResourceWhitelist:\n    - group: \"*\"\n      kind: \"*\"\n")
    print("Applied ArgoCD repo secret and pharma AppProject.")

if __name__ == "__main__":
    main()
