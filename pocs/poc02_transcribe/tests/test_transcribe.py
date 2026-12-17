import json
import pytest

from pocs.poc02_transcribe.transcribe import (
    JobStatus, TranscriptionRequest, ValidationError, get_status, main,
    start_job, validate_s3_uri,
)


@pytest.mark.parametrize("uri", [
    "s3://safe-bucket/audio.wav", "s3://safe-bucket/path/file.mp3",
])
def test_valid_media_uris(uri):
    assert validate_s3_uri(uri) == uri


@pytest.mark.parametrize("uri", [
    "https://example.com/audio", "s3://x/a", "s3://bucket", "s3://bucket/",
    "s3://bucket/../secrets", "s3://bucket/a/./b", "s3://bucket/a?token=secret",
    "s3://bucket/a#frag", "s3://user:secret@bucket/key", "s3://bucket/a\nsecret",
])
def test_reject_invalid_media_uris(uri):
    with pytest.raises(ValidationError):
        validate_s3_uri(uri)


@pytest.mark.parametrize("language", ["en-IN", "en-US", "te-IN"])
def test_supported_languages(language):
    assert TranscriptionRequest("demo_01", "s3://my-bucket/test.wav", language).validated().language == language


def test_reject_unsupported_language():
    with pytest.raises(ValidationError):
        TranscriptionRequest("demo", "s3://my-bucket/a", "fr-FR").validated()


def test_reject_invalid_job_name():
    with pytest.raises(ValidationError):
        TranscriptionRequest("../bad", "s3://my-bucket/a").validated()


def test_reject_unsupported_format():
    with pytest.raises(ValidationError):
        TranscriptionRequest("demo", "s3://my-bucket/a", media_format="exe").validated()


class FakeClient:
    def __init__(self, state="COMPLETED"):
        self.state = state
        self.started = None
        self.looked_up = None

    def start_transcription_job(self, **kwargs):
        self.started = kwargs
        return {"TranscriptionJob": {"TranscriptionJobStatus": "IN_PROGRESS", "LanguageCode": kwargs["LanguageCode"]}}

    def get_transcription_job(self, **kwargs):
        self.looked_up = kwargs
        return {"TranscriptionJob": {
            "TranscriptionJobStatus": self.state,
            "LanguageCode": "te-IN",
            "FailureReason": "s3://private-bucket/secret.wav",
            "Transcript": {"TranscriptFileUri": "https://private.example?token=secret"},
        }}


def test_start_calls_sdk_with_exact_parameters():
    fake = FakeClient()
    result = start_job(TranscriptionRequest("demo", "s3://my-bucket/a.wav", "te-IN"), lambda: fake)
    assert result.status == "IN_PROGRESS"
    assert fake.started == {
        "TranscriptionJobName": "demo", "LanguageCode": "te-IN", "MediaFormat": "wav",
        "Media": {"MediaFileUri": "s3://my-bucket/a.wav"},
    }


def test_get_status_does_not_leak_transcript_url():
    fake = FakeClient()
    result = get_status("demo", lambda: fake)
    assert result.transcript_available is True
    assert "secret" not in str(result)
    assert fake.looked_up == {"TranscriptionJobName": "demo"}


def test_failure_reason_is_redacted():
    result = get_status("demo", lambda: FakeClient("FAILED"))
    assert result.status == "FAILED"
    assert "private" not in str(result)


def test_cli_validate_is_offline(monkeypatch, capsys):
    monkeypatch.setattr("pocs.poc02_transcribe.transcribe._client", lambda *args: (_ for _ in ()).throw(AssertionError("AWS called")))
    assert main(["validate", "--name", "demo", "--s3-uri", "s3://my-bucket/a.wav"]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True


def test_cli_does_not_start_without_explicit_consent(monkeypatch, capsys):
    monkeypatch.setattr("pocs.poc02_transcribe.transcribe._client", lambda *args: (_ for _ in ()).throw(AssertionError("AWS called")))
    assert main(["start", "--name", "demo", "--s3-uri", "s3://my-bucket/a.wav"]) == 2
    assert "disabled" in capsys.readouterr().out


def test_cli_redacts_sdk_errors(monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise RuntimeError("sensitive-token")
    monkeypatch.setattr("pocs.poc02_transcribe.transcribe._client", fail)
    assert main(["status", "--name", "demo"]) == 1
    assert "sensitive-token" not in capsys.readouterr().out
