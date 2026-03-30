terraform {
  required_providers {
    github = {
      source  = "integrations/github"
      version = "~> 5.0"
    }
  }
}

provider "github" {
  token = var.github_token
}

locals {
  visibility = var.publicly_visible ? "public" : "private"
}

resource "github_repository" "example" {
  name        = var.repository_name
  description = "Repository managed by Terraform"
  visibility  = local.visibility
  auto_init   = true
}
