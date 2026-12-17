"""Consent-gated, bounded Amazon Polly English TTS proof of concept.

Telugu is explicitly unsupported by Polly; no unapproved provider fallback.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

VOICES = {"en-IN": "Aditi", "en-US": "Joanna"}
MAX_TEXT_CHARS = 2500
MAX_AUDIO_BYTES = 5_000_000


class ValidationError(ValueError):
    """Invalid or unsupported synthesis request."""


@dataclass(frozen=True)
class SpeechRequest:
    text: str
    language: str = "en-IN"
    voice_id: str | None = None

    def validated(self) -> "SpeechRequest":
        if self.language not in VOICES:
            raise ValidationError("Unsupported Polly language; Telugu TTS requires another provider")
        if not isinstance(self.text, str) or not self.text.strip() or len(self.text) > MAX_TEXT_CHARS:
            raise ValidationError("Text must contain 1 to 2500 characters")
        if any(ord(c) < 32 and c not in "\n\r\t" for c in self.text):
            raise ValidationError("Text contains control characters")
        if self.voice_id is not None and self.voice_id != VOICES[self.language]:
            raise ValidationError("Voice is not approved for the selected language")
        return self

    @property
    def voice(self) -> str:
        return self.voice_id or VOICES[self.language]


def synthesize(request: SpeechRequest, client_factory: Callable[[], Any] | None = None) -> bytes:
    """Return bounded MP3 bytes. Calling this makes a potentially billable request."""
    req = request.validated()
    if client_factory is None:
        import boto3
        client_factory = lambda: boto3.client("polly")
    response = client_factory().synthesize_speech(
        Text=req.text,
        TextType="text",
        VoiceId=req.voice,
        LanguageCode=req.language,
        Engine="standard",
        OutputFormat="mp3",
    )
    stream = response.get("AudioStream")
    if stream is None:
        raise ValidationError("Polly returned no audio stream")
    try:
        payload = stream.read(MAX_AUDIO_BYTES + 1)
    finally:
        stream.close()
    if not isinstance(payload, bytes) or not payload:
        raise ValidationError("Polly returned empty or invalid audio")
    if len(payload) > MAX_AUDIO_BYTES:
        raise ValidationError("Polly audio exceeded the maximum permitted size")
    content_type = response.get("ContentType")
    if content_type != "audio/mpeg":
        raise ValidationError("Polly returned an unexpected audio content type")
    if not (payload.startswith(b"ID3") or (len(payload) >= 2 and payload[0] == 0xFF and (payload[1] & 0xE0) == 0xE0)):
        raise ValidationError("Polly response does not have an MP3 signature")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ABHAYAM Amazon Polly English TTS POC")
    parser.add_argument("command", choices=["validate", "synthesize"])
    parser.add_argument("--text", required=True)
    parser.add_argument("--language", default="en-IN")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--allow-live", action="store_true", help="Authorize a potentially billable Polly call")
    args = parser.parse_args(argv)
    try:
        req = SpeechRequest(args.text, args.language).validated()
        if args.command == "validate":
            print(json.dumps({"valid": True, "language": req.language, "voice": req.voice}))
            return 0
        if not args.allow_live:
            raise ValidationError("Live synthesis disabled; specify --allow-live")
        if args.output is None or args.output.suffix.lower() != ".mp3":
            raise ValidationError("--output must specify an .mp3 file")
        if args.output.exists() or args.output.is_symlink():
            raise ValidationError("Output file already exists")
        audio = synthesize(req)
        try:
            with args.output.open("xb") as f:
                f.write(audio)
        except FileExistsError as exc:
            raise ValidationError("Output file already exists") from exc
        print(json.dumps({"status": "ok", "language": req.language, "voice": req.voice, "bytes": len(audio), "path": str(args.output)}))
        return 0
    except ValidationError as exc:
        print(json.dumps({"status": "validation_error", "message": str(exc)}))
        return 2
    except Exception as exc:
        print(json.dumps({"status": "aws_error", "message": f"Polly request failed ({type(exc).__name__})"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
