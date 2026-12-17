import json

from pocs.poc01_aws_foundation.aws_config import AWSConfig
from pocs.poc01_aws_foundation.check_aws import check_aws, main


class FakeSTS:
    def __init__(self, result=None, exception=None):
        self.result = result
        self.exception = exception

    def get_caller_identity(self):
        if self.exception:
            raise self.exception
        return self.result


class FakeSession:
    def __init__(self, sts):
        self.sts = sts
        self.service_name = None

    def client(self, service_name):
        self.service_name = service_name
        return self.sts


def test_successful_identity():
    session = FakeSession(FakeSTS({"Account": "123456789012", "Arn": "arn:aws:iam::123456789012:user/demo"}))
    result = check_aws(AWSConfig("ap-south-1"), session_factory=lambda **kwargs: session)
    assert result.status == "ok"
    assert result.account == "123456789012"
    assert session.service_name == "sts"


def test_profile_forwarded_to_session():
    captured = {}

    def factory(**kwargs):
        captured.update(kwargs)
        return FakeSession(FakeSTS({"Account": "123", "Arn": "arn:test"}))

    assert check_aws(AWSConfig("us-east-1", "dev"), factory).status == "ok"
    assert captured == {"region_name": "us-east-1", "profile_name": "dev"}


def test_sdk_failure_does_not_leak_sensitive_details():
    session = FakeSession(FakeSTS(exception=RuntimeError("SECRET_ACCESS_KEY=topsecret")))
    result = check_aws(AWSConfig(), lambda **kwargs: session)
    assert result.status == "error"
    assert "topsecret" not in result.message
    assert "RuntimeError" in result.message


def test_incomplete_identity_rejected():
    session = FakeSession(FakeSTS({"Account": "123"}))
    assert check_aws(AWSConfig(), lambda **kwargs: session).status == "error"


def test_invalid_environment_returns_error(monkeypatch):
    monkeypatch.setenv("ABHAYAM_AWS_REGION", "invalid")
    assert check_aws().status == "configuration_error"


def test_cli_json_failure_exit_code(monkeypatch, capsys):
    monkeypatch.setenv("ABHAYAM_AWS_REGION", "invalid")
    code = main(["--json"])
    assert code == 1
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["status"] == "configuration_error"
