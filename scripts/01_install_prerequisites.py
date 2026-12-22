import base64, subprocess

def run(cmd, cap=False):
    r = subprocess.run(cmd, check=True, text=True, capture_output=cap)
    return r.stdout.strip() if cap else ""

def main():
    cluster = input("EKS cluster [pharma-dev-cluster]: ").strip() or "pharma-dev-cluster"
    region = input("Region [ap-southeast-2]: ").strip() or "ap-southeast-2"
    vpc = run(["aws","eks","describe-cluster","--name",cluster,"--region",region,"--query","cluster.resourcesVpcConfig.vpcId","--output","text"], True)
    role = run(["aws","iam","list-roles","--query","Roles[?contains(RoleName,'alb-controller')].Arn | [0]","--output","text"], True)
    for n, u in [("eks","https://aws.github.io/eks-charts"),("external-secrets","https://charts.external-secrets.io"),("argo","https://argoproj.github.io/argo-helm")]:
        run(["helm","repo","add",n,u])
    run(["helm","repo","update"])
    run(["helm","upgrade","--install","aws-load-balancer-controller","eks/aws-load-balancer-controller","-n","kube-system","--set",f"clusterName={cluster}","--set",f"region={region}","--set",f"vpcId={vpc}","--set","serviceAccount.create=true","--set","serviceAccount.name=aws-load-balancer-controller","--set",f"serviceAccount.annotations.eks\\.amazonaws\\.com/role-arn={role}","--wait","--timeout","5m"])
    run(["helm","upgrade","--install","argocd","argo/argo-cd","-n","argocd","--create-namespace","--wait","--timeout","10m"])
    run(["helm","upgrade","--install","external-secrets","external-secrets/external-secrets","-n","external-secrets","--create-namespace","--set","installCRDs=true","--wait","--timeout","5m"])
    pw = base64.b64decode(run(["kubectl","-n","argocd","get","secret","argocd-initial-admin-secret","-o","jsonpath={.data.password}"], True)).decode()
    print(f"\nArgoCD admin / {pw}\n")
    for args in [["get","pods","-n","kube-system","-l","app.kubernetes.io/name=aws-load-balancer-controller"],["get","pods","-n","argocd"],["get","pods","-n","external-secrets"]]:
        run(["kubectl"]+args)

if __name__ == "__main__":
    main()
