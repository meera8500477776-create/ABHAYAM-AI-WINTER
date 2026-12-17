# POC-03: Amazon Polly TTS (English)

A consent-gated proof of concept for synthesizing English speech. No network calls in validation or unit tests. **Amazon Polly does not currently offer a Telugu (`te-IN`) voice** according to its supported-languages documentation. Do not pretend to synthesize Telugu by sending Telugu text through English voices; integrate a separately selected Telugu TTS provider in a future POC.

Supported choices in this proof of concept: `en-IN` → `Aditi` (standard engine), `en-US` → `Joanna` (standard engine). Verify regional voice availability before production use.

## Offline checks

From repository root:

```bash
python -m pip install -r pocs/poc01_aws_foundation/requirements.txt
python -m pytest -q pocs/poc03_polly/tests
python -m pocs.poc03_polly.polly validate --text "Welcome to Abhayam AI" --language en-IN
```

## Optional live synthesis — may incur AWS charges

Requires configured AWS credentials with the minimum permitted Polly synthesis access in a region supporting the chosen voice. Audio files are written locally; no S3 upload occurs.

```bash
python -m pocs.poc03_polly.polly synthesize --text "Welcome to Abhayam AI" --language en-IN --output greeting.mp3 --allow-live
```

`--allow-live` is mandatory; an existing output file will not be overwritten. Text must be nonempty and at most 2,500 characters. MP3 output is capped at 5 MB. Do not send private or personal text to cloud TTS without authorization. MP3 headers and content type are checked, but the POC does **not** measure audio intelligibility or speech quality.

References:
- https://docs.aws.amazon.com/polly/latest/dg/supported-languages.html
- https://docs.aws.amazon.com/polly/latest/dg/available-voices.html
- https://docs.aws.amazon.com/boto3/latest/reference/services/polly/client/synthesize_speech.html
