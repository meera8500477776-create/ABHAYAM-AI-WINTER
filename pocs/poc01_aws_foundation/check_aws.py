"""Check AWS identity using STS without exposing credentials.

Run: python -m pocs.poc01_aws_foundation.check_aws --json
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Any, Callable

from .aws_config import AWSConfig, ConfigurationError


@dataclass(frozen=True)
class CheckResult:
    status: str
    region: str | None
    message: str
    account: str | None = None
    arn: str | None = None


def check_aws(
    config: AWSConfig | None = None,
    session_factory: Callable[..., Any] | None = None,
) -> CheckResult:
    """Read-only STS GetCallerIdentity check; session is injectable for tests."""
    if config is None:
        try:
            config = AWSConfig.from_environment()
        except ConfigurationError as exc:
            return CheckResult("configuration_error", None, str(exc))
    if session_factory is None:
        try:
            import boto3
        except ImportError:
            return CheckResult("dependency_missing", config.region, "Install dependencies: pip install -r requirements.txt")
        session_factory = boto3.Session

    try:
        kwargs: dict[str, str] = {"region_name": config.region}
        if config.profile is not None:
            kwargs["profile_name"] = config.profile
        session = session_factory(**kwargs)
        identity = session.client("sts").get_caller_identity()
        account = identity.get("Account")
        arn = identity.get("Arn")
        if not isinstance(account, str) or not isinstance(arn, str):
            return CheckResult("error", config.region, "AWS STS returned an incomplete identity")
        return CheckResult("ok", config.region, "AWS authentication verified", account=account, arn=arn)
    except Exception as exc:
        # SDK error messages could contain sensitive details; expose only type.
        return CheckResult("error", config.region, f"AWS authentication failed ({type(exc).__name__}). Check credentials and network access.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check ABHAYAM AWS access using read-only STS")
    parser.add_argument("--json", action="store_true", help="Print structured result")
    args = parser.parse_args(argv)
    result = check_aws()
    if args.json:
        print(json.dumps(asdict(result), indent=2))
    else:
        print(f"Status: {result.status}\nRegion: {result.region or 'not configured'}\n{result.message}")
        if result.status == "ok":
            print(f"Account: {result.account}\nARN: {result.arn}")
    return 0 if result.status == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
