output "ecr_repository_url" {
  description = "Pass to every stage as ecr_repository_url."
  value       = aws_ecr_repository.app.repository_url
}

output "github_repository_variables" {
  description = "Set these as GitHub repository variables (Settings → Secrets and variables → Actions → Variables)."
  value = {
    AWS_REGION            = var.region
    AWS_BUILD_ROLE_ARN    = aws_iam_role.github_build.arn
    AWS_ECR_REPOSITORY    = aws_ecr_repository.app.name
    IMAGE_RETENTION_COUNT = tostring(var.image_retention_count)
  }
}
