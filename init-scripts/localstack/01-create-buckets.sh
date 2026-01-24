#!/bin/sh
set -e

awslocal s3 mb s3://mlops-data

awslocal s3 mb s3://mlops-models