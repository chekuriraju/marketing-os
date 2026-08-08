#!/usr/bin/env bash
# Simple helper to run startup validation locally.
# Usage: ./scripts/run_local.sh

# If you don't have a real SendGrid key for local testing, a dummy value will be used.
export SENDGRID_API_KEY=${SENDGRID_API_KEY:-"dummy_sendgrid_key_for_local_testing"}

python -c "from marketing_os.cli import main; main()"
