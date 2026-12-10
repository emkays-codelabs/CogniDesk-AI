variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "desired_count" { type = number }
variable "cpu" { type = number }
variable "memory" { type = number }
variable "image_tag" { type = string }

# Set these with TF_VAR_certificate_arn and TF_VAR_public_url before the first apply.
variable "certificate_arn" {
  type        = string
  default     = ""
  description = "ACM certificate for the HTTPS listener."
}

variable "public_url" {
  type        = string
  default     = ""
  description = "Address users open, for example https://desk.example.com. Point its DNS at the load balancer."
}

variable "allowed_cidrs" {
  type        = list(string)
  default     = ["0.0.0.0/0"]
  description = "Who may reach the load balancer."
}

# Demo login is the only sign-in built today, and it lets anyone who reaches the page become admin.
variable "demo_mode" {
  type    = bool
  default = false
}

variable "llm_provider" {
  type    = string
  default = "euron"
}

variable "llm_base_url" {
  type    = string
  default = "https://api.euron.one/api/v1/euri"
}

# Secrets arrive only through TF_VAR_llm_api_key, TF_VAR_jwt_secret and TF_VAR_db_password.
variable "llm_api_key" {
  type      = string
  sensitive = true
  default   = ""
}

variable "jwt_secret" {
  type      = string
  sensitive = true
  default   = ""
}

variable "db_password" {
  type      = string
  sensitive = true
  default   = ""
}
