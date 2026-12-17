"""Amazon Transcribe batch job adapter.

Audio must already have been uploaded with consent to a trusted S3 bucket.
This adapter never uploads audio or retrieves externally hosted transcript URLs.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from typing import Any, Callable
from urllib.parse import urlsplit

LANGUAGES = frozenset({"en-IN", "en-US", "te-IN"})
FORMATS = frozenset({"wav", "mp3", "mp4", "flac"})
JOB_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
BUCKET_RE = re.compile(r"^(?!\d+\.\d+\.\d+\.\d+$)(?!.*\.\.)(?!.*\.-)(?!.*-\.)(?!-)[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")


class ValidationError(ValueError):
    """Input would be unsafe or cannot be submitted."""


def validate_s3_uri(uri: str) -> str:
    """Allow only bucket/key URIs, without credentials, query strings or traversal."""
    if not isinstance(uri, str) or len(uri) > 2048:
        raise ValidationError("Invalid S3 URI")
    if any(ord(char) < 32 or ord(char) == 127 for char in uri):
        raise ValidationError("Invalid S3 URI")
    parts = urlsplit(uri)
    if parts.scheme != "s3" or parts.username or parts.password or parts.port or parts.query or parts.fragment:
        raise ValidationError("Media must use an s3://bucket/key URI")
    if not BUCKET_RE.fullmatch(parts.netloc) or not parts.path.startswith("/"):
        raise ValidationError("Invalid S3 bucket or key")
    key = parts.path[1:]
    if not key or any(segment in {".", ".."} for segment in key.split("/")):
        raise ValidationError("Invalid S3 object key")
    if any(ord(char) < 32 or ord(char) == 127 for char in key):
        raise ValidationError("Invalid S3 object key")
    return uri


@dataclass(frozen=True)
class TranscriptionRequest:
    name: str
    media_uri: str
    language: str = "en-IN"
    media_format: str = "wav"

    def validated(self) -> "TranscriptionRequest":
        if not JOB_NAME_RE.fullmatch(self.name):
            raise ValidationError("Invalid transcription job name")
        validate_s3_uri(self.media_uri)
        if self.language not in LANGUAGES:
            raise ValidationError("Unsupported POC language")
        if self.media_format not in FORMATS:
            raise ValidationError("Unsupported POC media format")
        return self


@dataclass(frozen=True)
class JobStatus:
    name: str
    status: str
    language: str | None
    transcript_available: bool = False
    failure_reason: str | None = None


def _client(factory: Callable[[], Any] | None = None) -> Any:
    if factory is not None:
        return factory()
    import boto3
    return boto3.client("transcribe")


def start_job(request: TranscriptionRequest, client_factory: Callable[[], Any] | None = None) -> JobStatus:
    """Start one billable AWS batch job after explicit caller authorization."""
    req = request.validated()
    client = _client(client_factory)
    data = client.start_transcription_job(
        TranscriptionJobName=req.name,
        LanguageCode=req.language,
        MediaFormat=req.media_format,
        Media={"MediaFileUri": req.media_uri},
    )
    job = data.get("TranscriptionJob", {})
    return JobStatus(
        name=req.name,
        status=job.get("TranscriptionJobStatus", "QUEUED"),
        language=job.get("LanguageCode", req.language),
    )


def get_status(name: str, client_factory: Callable[[], Any] | None = None) -> JobStatus:
    """Fetch job metadata without downloading media or transcripts."""
    if not JOB_NAME_RE.fullmatch(name):
        raise ValidationError("Invalid transcription job name")
    job = _client(client_factory).get_transcription_job(TranscriptionJobName=name)["TranscriptionJob"]
    status = job.get("TranscriptionJobStatus", "UNKNOWN")
    return JobStatus(
        name=name,
        status=status,
        language=job.get("LanguageCode"),
        transcript_available=status == "COMPLETED" and bool(job.get("Transcript", {}).get("TranscriptFileUri")),
        failure_reason="Transcription job failed; check AWS logs." if status == "FAILED" else None,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Consent-based Amazon Transcribe batch POC")
    parser.add_argument("command", choices=("validate", "start", "status"))
    parser.add_argument("--name", required=True)
    parser.add_argument("--s3-uri")
    parser.add_argument("--language", default="en-IN", choices=sorted(LANGUAGES))
    parser.add_argument("--format", default="wav", choices=sorted(FORMATS))
    parser.add_argument("--allow-live", action="store_true", help="Explicitly permit AWS job submission")
    args = parser.parse_args(argv)
    try:
        if args.command in {"start", "validate"}:
            if not args.s3_uri:
                raise ValidationError("--s3-uri is required")
            req = TranscriptionRequest(args.name, args.s3_uri, args.language, args.format).validated()
            if args.command == "validate":
                print(json.dumps({"valid": True, "name": req.name, "language": req.language, "format": req.media_format}))
                return 0
            if not args.allow_live:
                raise ValidationError("Live AWS calls are disabled. Use --allow-live to explicitly submit a billable job")
            result = start_job(req)
        else:
            result = get_status(args.name)
        print(json.dumps(asdict(result)))
        return 0
    except ValidationError as exc:
        print(json.dumps({"status": "validation_error", "message": str(exc)}))
        return 2
    except Exception as exc:
        print(json.dumps({"status": "aws_error", "message": f"AWS request failed ({type(exc).__name__})"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
