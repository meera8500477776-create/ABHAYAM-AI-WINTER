# POC-01 Test Report

Date: 2026-12-17

## Local automated tests

Command: `python -m pytest -q pocs/poc01_aws_foundation/tests`

Result: **16 passed** on Python 3.13.5 and pytest 9.0.2.

Tests cover default region, regional precedence, malformed input, safe status output, AWS profile validation, successful mocked STS calls, profile forwarding, failure-message sanitization, incomplete STS payloads and CLI error handling.

## Verification limits

- **Live AWS identity:** Not executed successfully; no AWS credentials are available in the coding environment. A live check must run using a configured identity.
- **CI:** Defined in `.github/workflows/poc01-ci.yml`; its actual GitHub Actions result must be checked separately after pushing.
- **Future POCs:** Not yet implemented.

## Reproduction

```bash
python -m pip install -r pocs/poc01_aws_foundation/requirements.txt
python -m pytest -q pocs/poc01_aws_foundation/tests
python -m pocs.poc01_aws_foundation.check_aws --json
```
