# Placeholder for future infrastructure-as-code deployment.
#
# Not wired up to any real cloud account or CI step yet - this documents the
# intended shape (API + worker + beat containers, managed Postgres, managed
# Redis) so a real deployment can be filled in without inventing the layout
# from scratch. The current CI pipeline (.github/workflows/ci.yml) instead
# publishes a `:dev` Docker image to GHCR; a real environment would apply
# this Terraform (or an equivalent Helm chart) to pull and run that image.

terraform {
  required_version = ">= 1.5"

  required_providers {
    # Swap for the target cloud (aws, google, azurerm, ...) once a provider
    # is chosen.
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

variable "image_tag" {
  description = "AvitoPhones API image tag to deploy, e.g. ghcr.io/<repo>:dev"
  type        = string
}

variable "database_url" {
  description = "PostgreSQL connection string"
  type        = string
  sensitive   = true
}

variable "redis_url" {
  description = "Redis connection string (Celery broker/result backend and search cache)"
  type        = string
  sensitive   = true
}

# TODO: api / worker / beat service resources (ECS task, Cloud Run service,
# k8s Deployment, ...) once a target platform is chosen, each pointing at
# var.image_tag and the shared database_url/redis_url.
