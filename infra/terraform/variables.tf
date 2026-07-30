variable "aws_region" {
  type    = string
  default = "eu-west-2"
}

variable "environment" {
  type    = string
  default = "production"
}

variable "api_image" {
  type    = string
  default = ""
}

variable "api_desired_count" {
  type    = number
  default = 2
}

variable "database_url_secret_arn" {
  type      = string
  sensitive = true
}

variable "odoo_api_key_secret_arn" {
  type      = string
  sensitive = true
}

variable "frontend_origin" {
  type = string
}

variable "github_repository" {
  description = "GitHub repository in owner/name form allowed to deploy."
  type        = string
}
