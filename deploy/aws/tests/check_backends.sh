#!/usr/bin/env bash
# Initializes every Terraform root with its committed backend.hcl.example, placeholders filled, against a local S3 emulator
# (0.99.28, Codex review R-40). `terraform init -backend=false` never parses the backend settings, so this is what proves that the
# Terraform version in use accepts them (use_lockfile needs 1.10 or later). Needs terraform and a running S3 emulator on
# 127.0.0.1:5000 (CI starts moto_server); nothing reaches AWS.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
aws_dir=$(dirname "$here")
python3 - <<'PY'
import urllib.request
urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:5000/ffs-ci-state', method='PUT'), timeout=10)
PY
for d in shared stages/alpha stages/beta stages/gamma stages/prod cutover; do
  echo "::group::backend init: $d"
  work=$(mktemp -d)
  had_lock=$([ -e "$aws_dir/$d/.terraform.lock.hcl" ] && echo yes || echo no)
  sed -e 's/<state-bucket>/ffs-ci-state/' -e 's/<region>/us-east-2/' "$aws_dir/$d/backend.hcl.example" > "$work/backend.hcl"
  grep -q 'use_lockfile *= *true' "$work/backend.hcl" || { echo "::error::$d: state locking must stay enabled"; exit 1; }
  # TF_DATA_DIR keeps the initialized backend and providers out of the source tree.
  TF_DATA_DIR="$work/data" terraform -chdir="$aws_dir/$d" init -input=false -no-color \
    -backend-config="$work/backend.hcl" -backend-config="$here/local-s3.hcl"
  [ "$had_lock" = yes ] || rm -f "$aws_dir/$d/.terraform.lock.hcl"
  rm -rf "$work"
  echo "::endgroup::"
done
echo "Every backend configuration initializes."
