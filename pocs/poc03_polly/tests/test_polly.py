import io
import json

import pytest

from pocs.poc03_polly.polly import (
    SpeechRequest, ValidationError, main, synthesize, MAX_AUDIO_BYTES,
)


@pytest.mark.parametrize("language,voice", [("en-IN", "Aditi"), ("en-US", "Joanna")])
def test_supported_english_languages(language, voice):
    assert SpeechRequest("Hello", language).validated().voice == voice


@pytest.mark.parametrize("language", ["te-IN", "hi-IN", "en-GB", "garbage"])
def test_other_languages_rejected(language):
    with pytest.raises(ValidationError):
        SpeechRequest("Hello", language).validated()


@pytest.mark.parametrize("text", ["", "  ", "x" * 2501, "hello\x00world"])
def test_bad_text_rejected(text):
    with pytest.raises(ValidationError):
        SpeechRequest(text).validated()


def test_non_ascii_text_is_allowed_for_english():
    assert SpeechRequest("Hello, café!").validated().voice == "Aditi"


def test_newlines_allowed():
    SpeechRequest("Hello\nworld").validated()


def test_wrong_voice_rejected():
    with pytest.raises(ValidationError):
        SpeechRequest("hello", "en-IN", "Joanna").validated()


class TrackStream(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.was_closed = False

    def close(self):
        self.was_closed = True
        super().close()


class Client:
    def __init__(self, body=b"ID3" + b"\x00" * 10, content_type="audio/mpeg"):
        self.stream = TrackStream(body)
        self.content_type = content_type
        self.call = None

    def synthesize_speech(self, **kwargs):
        self.call = kwargs
        return {"AudioStream": self.stream, "ContentType": self.content_type}


def test_synthesis_exact_sdk_parameters_and_stream_close():
    fake = Client()
    assert synthesize(SpeechRequest("hello"), lambda: fake) == b"ID3" + b"\x00" * 10
    assert fake.stream.was_closed
    assert fake.call == dict(Text="hello", TextType="text", VoiceId="Aditi", LanguageCode="en-IN", Engine="standard", OutputFormat="mp3")


def test_us_voice_parameters():
    fake = Client()
    synthesize(SpeechRequest("hello", "en-US"), lambda: fake)
    assert fake.call["VoiceId"] == "Joanna"


def test_mp3_frame_signature_accepted():
    assert synthesize(SpeechRequest("hello"), lambda: Client(b"\xff\xfb\x01\x00")) == b"\xff\xfb\x01\x00"


@pytest.mark.parametrize("audio", [b"", b"NOT MP3", b"ID3" + b"X" * MAX_AUDIO_BYTES])
def test_invalid_or_oversized_audio_rejected_and_closed(audio):
    fake = Client(audio)
    with pytest.raises(ValidationError):
        synthesize(SpeechRequest("hello"), lambda: fake)
    assert fake.stream.was_closed


def test_mime_mismatch_rejected():
    with pytest.raises(ValidationError):
        synthesize(SpeechRequest("hello"), lambda: Client(content_type="text/plain"))


def test_missing_stream_rejected():
    class Missing:
        def synthesize_speech(self, **kwargs):
            return {}
    with pytest.raises(ValidationError):
        synthesize(SpeechRequest("hello"), lambda: Missing())


def test_validation_cli_does_not_call_cloud(monkeypatch, capsys):
    monkeypatch.setattr("pocs.poc03_polly.polly.synthesize", lambda *a: (_ for _ in ()).throw(AssertionError("Cloud called")))
    assert main(["validate", "--text", "hello"]) == 0
    assert json.loads(capsys.readouterr().out)["voice"] == "Aditi"


def test_live_requires_flag(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("pocs.poc03_polly.polly.synthesize", lambda *a: (_ for _ in ()).throw(AssertionError("Cloud called")))
    assert main(["synthesize", "--text", "hi", "--output", str(tmp_path / "hello.mp3")]) == 2
    assert "disabled" in capsys.readouterr().out


def test_live_requires_mp3_output(monkeypatch, capsys):
    monkeypatch.setattr("pocs.poc03_polly.polly.synthesize", lambda *a: (_ for _ in ()).throw(AssertionError("Cloud called")))
    assert main(["synthesize", "--text", "hi", "--allow-live"]) == 2
    assert "output" in capsys.readouterr().out


def test_existing_output_prevents_cloud_call(monkeypatch, tmp_path, capsys):
    p = tmp_path / "existing.mp3"
    p.write_bytes(b"do not touch")
    monkeypatch.setattr("pocs.poc03_polly.polly.synthesize", lambda *a: (_ for _ in ()).throw(AssertionError("Cloud called")))
    assert main(["synthesize", "--text", "hi", "--output", str(p), "--allow-live"]) == 2
    assert p.read_bytes() == b"do not touch"
    capsys.readouterr()


def test_cli_live_mock_writes_mp3(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("pocs.poc03_polly.polly.synthesize", lambda *a: b"ID3demo")
    p = tmp_path / "result.mp3"
    assert main(["synthesize", "--text", "hello", "--output", str(p), "--allow-live"]) == 0
    assert p.read_bytes() == b"ID3demo"
    assert json.loads(capsys.readouterr().out)["bytes"] == 7


def test_aws_exception_sanitized(monkeypatch, tmp_path, capsys):
    def fail(*args):
        raise RuntimeError("PRIVATE_TOKEN")
    monkeypatch.setattr("pocs.poc03_polly.polly.synthesize", fail)
    assert main(["synthesize", "--text", "hello", "--output", str(tmp_path / "file.mp3"), "--allow-live"]) == 1
    assert "PRIVATE_TOKEN" not in capsys.readouterr().out
