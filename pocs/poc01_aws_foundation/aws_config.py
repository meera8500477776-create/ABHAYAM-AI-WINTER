"""Validated, secret-free AWS settings for ABHAYAM AI POC-01.

Credentials are handled by the standard AWS provider chain, never by this config.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Mapping

_REGION_PATTERN = re.compile(r"^[a-z]{2}(?:-gov)?-[a-z]+-\d+$")


class ConfigurationError(ValueError):
    """Raised when required configuration is invalid."""


@dataclass(frozen=True)
class AWSConfig:
    region: str = "ap-south-1"
    profile: str | None = None

    @classmethod
    def from_environment(cls, env: Mapping[str, str] | None = None) -> "AWSConfig":
        source = os.environ if env is None else env
        region = (source.get("ABHAYAM_AWS_REGION") or source.get("AWS_DEFAULT_REGION") or "ap-south-1").strip()
        profile = (source.get("AWS_PROFILE") or "").strip() or None
        if not _REGION_PATTERN.fullmatch(region):
            raise ConfigurationError("Invalid AWS region. Example: ap-south-1")
        if profile is not None and (len(profile) > 128 or not re.fullmatch(r"[A-Za-z0-9_.@-]+", profile)):
            raise ConfigurationError("Invalid AWS profile name")
        return cls(region=region, profile=profile)

    def sanitized(self) -> dict[str, str | None]:
        """Return only non-secret fields suitable for status responses."""
        return {"region": self.region, "profile": self.profile}
