# variables.tf

variable "regions" {
   description = "List of AWS regions to deploy into"
   type        = list(string)
   default     = ["us-east-1", "us-west-2"]
}

variable "bucket_name_prefix" {
  description = "Prefix for S3 buckets"
  type        = string
  default     = "lab10-multi-region"
}
