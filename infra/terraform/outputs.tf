output "api_url" {
  value = "http://${aws_lb.api.dns_name}"
}

output "invoice_bucket" {
  value = aws_s3_bucket.invoices.id
}

output "ecr_repository_url" {
  value = aws_ecr_repository.api.repository_url
}

output "github_deploy_role_arn" {
  value = aws_iam_role.github_deploy.arn
}
