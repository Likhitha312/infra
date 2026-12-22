import base64
import subprocess


def run(cmd: list[str], capture: bool = False) -> str:
    res = subprocess.run(cmd, check=True, text=True, capture_output=capture)
    return res.stdout.strip() if capture else ""


def main() -> None:
    cluster_name = input("EKS cluster name [pharma-dev-cluster]: ").strip() or "pharma-dev-cluster"
    region = input("AWS region [ap-southeast-2]: ").strip() or "ap-southeast-2"

    default_vpc = run(
        [
            "aws", "eks", "describe-cluster",
            "--name", cluster_name,
            "--region", region,
            "--query", "cluster.resourcesVpcConfig.vpcId",
            "--output", "text",
        ],
        capture=True,
    )
    vpc_id = input(f"VPC ID [{default_vpc}]: ").strip() or default_vpc

    default_role = run(
        [
            "aws", "iam", "list-roles",
            "--query", "Roles[?contains(RoleName, 'alb-controller')].Arn | [0]",
            "--output", "text",
        ],
        capture=True,
    )
    alb_role_arn = input(f"ALB controller role ARN [{default_role}]: ").strip() or default_role

    for name, url in [
        ("eks", "https://aws.github.io/eks-charts"),
        ("external-secrets", "https://charts.external-secrets.io"),
        ("argo", "https://argoproj.github.io/argo-helm"),
    ]:
        run(["helm", "repo", "add", name, url])
    run(["helm", "repo", "update"])

    run([
        "helm", "upgrade", "--install", "aws-load-balancer-controller",
        "eks/aws-load-balancer-controller",
        "--namespace", "kube-system",
        "--set", f"clusterName={cluster_name}",
        "--set", f"region={region}",
        "--set", f"vpcId={vpc_id}",
        "--set", "serviceAccount.create=true",
        "--set", "serviceAccount.name=aws-load-balancer-controller",
        "--set", f"serviceAccount.annotations.eks\\.amazonaws\\.com/role-arn={alb_role_arn}",
        "--wait", "--timeout", "5m",
    ])

    run([
        "helm", "upgrade", "--install", "argocd", "argo/argo-cd",
        "--namespace", "argocd",
        "--create-namespace",
        "--wait", "--timeout", "10m",
    ])

    run([
        "helm", "upgrade", "--install", "external-secrets",
        "external-secrets/external-secrets",
        "--namespace", "external-secrets",
        "--create-namespace",
        "--set", "installCRDs=true",
        "--wait", "--timeout", "5m",
    ])

    pw_b64 = run(
        [
            "kubectl", "-n", "argocd", "get", "secret",
            "argocd-initial-admin-secret",
            "-o", "jsonpath={.data.password}",
        ],
        capture=True,
    )
    password = base64.b64decode(pw_b64).decode() if pw_b64 else "<unavailable>"

    print("\nArgoCD admin username: admin")
    print(f"ArgoCD initial admin password: {password}\n")

    run(["kubectl", "get", "pods", "-n", "kube-system", "-l", "app.kubernetes.io/name=aws-load-balancer-controller"])
    run(["kubectl", "get", "pods", "-n", "argocd"])
    run(["kubectl", "get", "pods", "-n", "external-secrets"])


if __name__ == "__main__":
    main()
