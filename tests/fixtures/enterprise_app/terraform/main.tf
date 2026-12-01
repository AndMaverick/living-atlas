provider "aws" {
  region = "eu-west-1"
}

provider "aws" {
  alias  = "dr"
  region = "us-east-1"
}

resource "aws_db_instance" "orders" {
  identifier = "orders"
  engine     = "postgres"
}

# Cross region read replica for disaster recovery
resource "aws_db_instance" "orders_replica" {
  provider            = aws.dr
  identifier          = "orders-replica"
  replicate_source_db = aws_db_instance.orders.arn
}
