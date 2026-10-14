variable "aws_region" {
  type    = string
  default = "us-west-2"
}

variable "environment" {
  type    = string
  default = "production"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,20}$", var.environment))
    error_message = "Use a lowercase environment name of up to 21 characters."
  }
}

variable "dashboard_origin" {
  type        = string
  description = "Exact HTTPS origin without trailing slash; http://localhost:5173 is allowed for development."
  validation {
    condition     = can(regex("^https://[a-zA-Z0-9.-]+(:[0-9]+)?$", var.dashboard_origin)) || var.dashboard_origin == "http://localhost:5173"
    error_message = "Supply an HTTPS origin without a path or trailing slash, or http://localhost:5173."
  }
}

variable "cognito_domain_prefix" {
  type        = string
  default     = null
  nullable    = true
  description = "Optional globally unique Cognito hosted-login prefix; defaults to project, environment and account."
}
