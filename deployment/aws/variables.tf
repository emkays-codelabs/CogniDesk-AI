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

variable "llm_provider" {
  type    = string
  default = "euron"
}

variable "llm_base_url" {
  type    = string
  default = "https://api.euron.one/api/v1/euri"
}

# Secrets arrive only through TF_VAR_llm_api_key, TF_VAR_jwt_secret and TF_VAR_database_url. They are
# ephemeral: Terraform uses them while it runs and never writes them to the state or to a saved plan.
variable "llm_api_key" {
  type      = string
  sensitive = true
  ephemeral = true
  default   = ""
  validation {
    condition     = var.llm_provider == "fake" || length(var.llm_api_key) > 0
    error_message = "Set TF_VAR_llm_api_key: the model provider needs a key."
  }
}

variable "jwt_secret" {
  type      = string
  sensitive = true
  ephemeral = true
  default   = ""
  validation {
    condition     = length(var.jwt_secret) >= 32
    error_message = "Set TF_VAR_jwt_secret to at least 32 characters."
  }
}

variable "database_url" {
  type      = string
  sensitive = true
  ephemeral = true
  default   = ""
  validation {
    condition     = startswith(var.database_url, "postgresql+asyncpg://") && strcontains(var.database_url, "sslmode=require") && !strcontains(var.database_url, ":6543")
    error_message = "Set TF_VAR_database_url to the Supabase session pooler string (it works over IPv4): postgresql+asyncpg://postgres.<project>:<password>@<pooler-host>:5432/postgres?sslmode=require. Not the transaction pooler (port 6543)."
  }
}

variable "secrets_version" {
  type        = number
  default     = 1
  description = "Raise this to write new values of the three secrets above to Secrets Manager; a write-only secret is only sent when this changes."
}

variable "permissions_boundary_arn" {
  type        = string
  default     = ""
  description = "ARN of the cognidesk-task-boundary policy (deployment/iam/task-permissions-boundary.json). The pipeline role may only create roles that carry it, so set it whenever the pipeline deploys."
}

variable "alarm_email" {
  type        = string
  default     = ""
  description = "Where alarm notifications go. Empty creates the topic without a subscriber. Confirm the subscription email AWS sends."
}
