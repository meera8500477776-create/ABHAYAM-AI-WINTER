# POC-03 Test Report

Date: 2026-12-17

## Local results
- `python -m pytest -q pocs/poc03_polly/tests`: **27 passed**.
- `python -m compileall -q pocs/poc03_polly`: **passed**.
- Offline English CLI `validate`: **passed** (en-IN/Aditi).
- Offline Telugu CLI `validate`: **expected rejection** (exit 2).

## Verification limits
- Live AWS Polly: **not run**; credentials unavailable, no billed API calls.
- Telugu `te-IN`: **unsupported by Amazon Polly**; requires another provider.
- MP3 stream signature and MIME validated; human speech quality not measured.
- GitHub Actions status should be checked separately after the branch is pushed.

Tests use injected mock clients for voice selection, exact SDK parameters, MP3 byte validation, bounded stream/close, redacted exceptions, CLI authorization, and safe file creation.
