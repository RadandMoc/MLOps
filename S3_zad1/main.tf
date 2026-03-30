# main.tf

resource "aws_ecr_repository" "example_repo" {
  name                 = "lab10-test-repo"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = false
  }
}
