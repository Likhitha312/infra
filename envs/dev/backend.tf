terraform {
  backend "s3" {
    bucket       = "zen-pharma-terraform-state-likhitha312"
    key          = "envs/dev/terraform.tfstate"
    region       = "ap-southeast-2"
    encrypt      = true
    use_lockfile = true
  }
}
