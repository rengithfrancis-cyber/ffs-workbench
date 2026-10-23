# Every stage runs the same immutable image: the pipeline builds it once per commit (tag sha-<12 hex>) and promotes it.
resource "aws_ecr_repository" "app" {
  name                 = "ffs-workbench"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  encryption_configuration {
    encryption_type = "AES256"
  }
}

# Cleanup must never remove an image a stage runs or may roll back to (Codex review R-42). An ECR lifecycle rule can only expire
# images, so a rule that "keeps" protected images still expires them past its count (0.99.28's rule 1, 10,000). The repository
# therefore has no lifecycle policy (0.99.30): the Deploy workflow deletes old images itself (scripts/ecr_cleanup.py), only images
# tagged sha-* and never keep-*, keeping the newest IMAGE_RETENTION_COUNT. Every image a stage can start carries keep-<12 hex>
# (the pipeline adds it before a stage job runs, and the stage module accepts no other image_tag), and keep-* images are removed
# only by hand.

# Stages in other accounts may pull (never push).
resource "aws_ecr_repository_policy" "stage_pull" {
  count      = length(var.stage_account_ids) > 0 ? 1 : 0
  repository = aws_ecr_repository.app.name
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Sid       = "StagePull", Effect = "Allow",
    Principal = { AWS = [for id in var.stage_account_ids : "arn:aws:iam::${id}:root"] },
    Action    = ["ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"]
  }] })
}

resource "aws_iam_openid_connect_provider" "github" {
  count           = var.create_github_oidc_provider ? 1 : 0
  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = ["6938fd4d98bab03faadb97b34396831e3780aea1"]
}

locals {
  github_oidc_arn = var.create_github_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : "arn:aws:iam::${data.aws_caller_identity.current.account_id}:oidc-provider/token.actions.githubusercontent.com"
}

# Only pipeline runs on the main branch (no environment) may build and push; stage roles cannot push.
data "aws_iam_policy_document" "build_assume" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [local.github_oidc_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_repository}:ref:refs/heads/main"]
    }
  }
}

resource "aws_iam_role" "github_build" {
  name               = "ffs-github-build"
  assume_role_policy = data.aws_iam_policy_document.build_assume.json
}

resource "aws_iam_role_policy" "github_build" {
  name = "push-image"
  role = aws_iam_role.github_build.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["ecr:GetAuthorizationToken"], Resource = "*" },
    { Effect = "Allow", Resource = aws_ecr_repository.app.arn, Action = [
      "ecr:BatchCheckLayerAvailability", "ecr:BatchDeleteImage", "ecr:BatchGetImage", "ecr:CompleteLayerUpload", "ecr:DescribeImages",
    "ecr:GetDownloadUrlForLayer", "ecr:InitiateLayerUpload", "ecr:PutImage", "ecr:UploadLayerPart"] },
  ] })
}
