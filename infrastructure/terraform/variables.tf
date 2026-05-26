variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment name"
  type        = string
  default     = "staging"
}

variable "app_name" {
  description = "Application name prefix"
  type        = string
  default     = "marine-monitoring"
}

variable "db_username" {
  description = "Master username for RDS database"
  type        = string
  default     = "postgres"
}

variable "db_password" {
  description = "Master password for RDS database"
  type        = string
  sensitive   = true
  default     = "ChangeMeInProd123!"
}

variable "db_multi_az" {
  description = "Enable Multi-AZ deployment for high-availability RDS"
  type        = bool
  default     = false # Configured to false (Single-AZ) to minimize initial staging costs
}
