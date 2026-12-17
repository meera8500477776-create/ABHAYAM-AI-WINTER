# POC-02: Amazon Transcribe — consent-controlled batch speech-to-text

## Scope

A **speech-to-text** proof of concept for Indian English (`en-IN`), US English (`en-US`) and Telugu (`te-IN`). AWS documentation lists these as supported for batch transcription. **This is not an environmental-sound alarm detector, and it does not enable a microphone.** Environmental hazard detection belongs in a separate, local-first POC.

This adapter expects **already-consented** audio in an S3 bucket. It never uploads audio, starts listening, sends alerts, or fetches transcript contents. It uses Transcribe's read-only job-status API and billable `StartTranscriptionJob` only when the caller explicitly requests it.

## Run offline tests

From repository root:

```bash
python -m pip install -r pocs/poc01_aws_foundation/requirements.txt
python -m pytest -q pocs/poc02_transcribe/tests
python -m pocs.poc02_transcribe.transcribe validate --name abhayam-demo --s3-uri s3://my-consented-bucket/demo.wav --language te-IN --format wav
```

The S3 URI above is an example; it does not have to exist for `validate`.

## Optional live test (may incur AWS charges)

Prerequisites: authorized AWS credentials, service enabled in chosen AWS region, private bucket with explicit permission for Transcribe, an actual audio object uploaded with participants' permission and a retention/deletion plan.

```bash
python -m pocs.poc02_transcribe.transcribe start --name abhayam-demo-001 --s3-uri s3://YOUR_PRIVATE_BUCKET/consented.wav --language en-IN --format wav --allow-live
python -m pocs.poc02_transcribe.transcribe status --name abhayam-demo-001
```

`--allow-live` is required for `start`. Do not upload private audio to public storage. An existing job name must be replaced before resubmitting. Actual text extraction and deletion workflow are deferred to a subsequent integration milestone. Never use audio/transcription results to automatically trigger emergency services.

## AWS references

- https://docs.aws.amazon.com/boto3/latest/reference/services/transcribe/client/start_transcription_job.html
- https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html
