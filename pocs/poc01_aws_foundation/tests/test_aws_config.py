import pytest

from pocs.poc01_aws_foundation.aws_config import AWSConfig, ConfigurationError


def test_default_region():
    assert AWSConfig.from_environment({}).region == "ap-south-1"


def test_environment_overrides_region():
    config = AWSConfig.from_environment({"ABHAYAM_AWS_REGION": "us-east-1", "AWS_DEFAULT_REGION": "eu-west-1"})
    assert config.region == "us-east-1"


def test_aws_default_region_is_supported():
    assert AWSConfig.from_environment({"AWS_DEFAULT_REGION": "eu-west-1"}).region == "eu-west-1"


@pytest.mark.parametrize("region", ["", "not-a-region", "us-east-1;rm -rf /", "../secrets", "US-EAST-1"])
def test_invalid_regions_or_fallback(region):
    if region == "":
        assert AWSConfig.from_environment({"ABHAYAM_AWS_REGION": region}).region == "ap-south-1"
    else:
        with pytest.raises(ConfigurationError):
            AWSConfig.from_environment({"ABHAYAM_AWS_REGION": region})


def test_profile_and_redacted_status():
    config = AWSConfig.from_environment({"AWS_PROFILE": "hackathon-dev", "AWS_SECRET_ACCESS_KEY": "should-not-appear"})
    assert config.sanitized() == {"region": "ap-south-1", "profile": "hackathon-dev"}
    assert "should-not-appear" not in str(config.sanitized())


def test_bad_profile_rejected():
    with pytest.raises(ConfigurationError):
        AWSConfig.from_environment({"AWS_PROFILE": "a name with spaces"})
