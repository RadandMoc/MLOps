# s3.tf

# Generujemy losowe końcówki nazw, żeby buckety były unikalne
resource "random_id" "bucket_suffix" {
  count       = length(var.regions)
  byte_length = 4
}

# --- BUCKET 1 (us-east-1) ---
resource "aws_s3_bucket" "s3_us_east_1" {
  # Nazwa: prefix + region + losowy hex
  bucket = "${var.bucket_name_prefix}-${var.regions[0]}-${random_id.bucket_suffix[0].hex}"
}

resource "aws_s3_bucket_versioning" "s3_us_east_1" {
  bucket = aws_s3_bucket.s3_us_east_1.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "s3_us_east_1" {
  bucket = aws_s3_bucket.s3_us_east_1.id
  rule {
    id     = "transition-to-glacier"
    status = "Enabled"
    transition {
      days          = 90
      storage_class = "GLACIER_IR" # Instant Retrieval
    }
  }
}

# --- BUCKET 2 (us-west-2) ---
resource "aws_s3_bucket" "s3_us_west_2" {
  # Ważne: wskazujemy, że ten zasób ma użyć providera z aliasem!
  provider = aws.us_west_2 
  
  bucket = "${var.bucket_name_prefix}-${var.regions[1]}-${random_id.bucket_suffix[1].hex}"
}

resource "aws_s3_bucket_versioning" "s3_us_west_2" {
  provider = aws.us_west_2 # Wersjonowanie też musi wiedzieć, w którym regionie szukać bucketu
  bucket   = aws_s3_bucket.s3_us_west_2.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "s3_us_west_2" {
  provider = aws.us_west_2
  bucket   = aws_s3_bucket.s3_us_west_2.id
  rule {
    id     = "transition-to-glacier"
    status = "Enabled"
    transition {
      days          = 90
      storage_class = "GLACIER_IR"
    }
  }
}
