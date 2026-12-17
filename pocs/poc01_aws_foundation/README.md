# POC-01 — AWS Foundation

## Goal

Validate environment configuration and perform **read-only** `sts:GetCallerIdentity` to confirm that the configured AWS identity can be used by later POCs. Default AWS region: `ap-south-1` (Mumbai).

## Quick start

From repository root:

```bash
python -m pip install -r pocs/poc01_aws_foundation/requirements.txt
python -m pytest -q pocs/poc01_aws_foundation/tests
python -m pocs.poc01_aws_foundation.check_aws --json
```

The last command attempts a **live AWS check**. It returns exit code 0 only if credentials, AWS STS and connectivity work; a failed live check does not mean mock-based unit tests failed.

## Configuration

- `ABHAYAM_AWS_REGION`: preferred region, defaults to `ap-south-1`.
- `AWS_DEFAULT_REGION`: fallback region.
- `AWS_PROFILE`: optional named profile.
- Credentials: use the standard AWS credential provider chain (AWS SSO, configured profile, environment, or IAM role). Do not commit credentials, `.env` or local `.aws` files.

For local development, configure an AWS profile through `aws configure sso` or `aws configure` outside this repository. Prefer temporary credentials and least privilege; `sts:GetCallerIdentity` does not require adding a broad service policy.

## Safe behavior

- Does not create paid resources.
- Does not store or log access keys.
- Prints only status, selected region, and AWS identity on success. Treat AWS account IDs and ARNs as internal identifiers when sharing output.
- Sanitizes SDK errors so accidental secret strings in exception messages are not printed.
- Unit tests inject fake sessions; CI cannot confirm real AWS credentials unless explicitly configured.
