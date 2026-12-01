provider "aws" {
  region = "me-central-1"
}

resource "aws_s3_bucket" "docs" {
  bucket = "gulf-bank-docs"
}
