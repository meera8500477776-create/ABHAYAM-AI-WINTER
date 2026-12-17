# POC-02 Amazon Transcribe — test report

Date: 2026-12-17

## Local verification

- `PYTHONPATH=. python -m pytest -q pocs/poc02_transcribe/tests`: **24 passed** (Python 3.13.5, pytest 9.0.2).
- `python -m compileall -q pocs`: **passed**.
- Offline CLI validation with a sample S3 URI and `te-IN`: **passed**.
- Initial execution: 22 passed, 2 failed (newline S3 URI parsing and sanitized failure message test); both issues corrected and full suite rerun successfully.

## Coverage

S3 URI constraints, language choices, media formats, job naming, exact `StartTranscriptionJob` client parameters, job status redaction, explicit authorization for live job submission, offline CLI behavior, and SDK exception sanitization.

## Not verified

- Live AWS access/Transcribe permissions, actual audio transcription accuracy, service charges, real S3 media access, production audio retention and deletion.
- Environmental sound classification and real-time accessibility alerts are outside this POC.

GitHub Actions CI status is recorded separately after pushing this branch.
