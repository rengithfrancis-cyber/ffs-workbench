# Test-only additions to a backend.hcl.example (deploy/aws/tests/check_backends.sh): point the S3 backend at a local S3 emulator
# with dummy credentials. Never use these settings against AWS.
endpoints                   = { s3 = "http://127.0.0.1:5000" }
use_path_style              = true
access_key                  = "test"
secret_key                  = "test"
skip_credentials_validation = true
skip_requesting_account_id  = true
skip_metadata_api_check     = true
skip_region_validation      = true
