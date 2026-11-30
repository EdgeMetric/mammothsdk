"""
Webhook data models matching the backend WebhookStandardSchema / WebhookSpec.
"""

from __future__ import annotations

from enum import Enum

from pydantic import ConfigDict

from ._base import MammothModel


class WebhookMode(str, Enum):
    """Webhook data ingestion mode."""

    REPLACE = "replace"
    COMBINE = "combine"


class WebhookAddEvery(str, Enum):
    """How often the rows a webhook has taken in are added to its dataset."""

    EVERY_5_MIN = "every_5_min"
    HOURLY = "hourly"
    DAILY = "daily"
    BY_HAND = "by_hand"


class WebhookInfo(MammothModel):
    """Information about a webhook dataset (matches WebhookStandardSchema)."""

    model_config = ConfigDict(extra="allow")

    id: int | None = None
    name: str | None = None
    mode: str | None = None
    uri: str | None = None
    ds_id: int | None = None
    origins: str | None = None
    secret: str | None = None
    add_every: str | None = None
    json_columns: bool | None = None


class WebhookCreate(MammothModel):
    """Specification for creating a webhook dataset (matches WebhookSpec)."""

    name: str = "Generic Webhook"
    mode: WebhookMode = WebhookMode.REPLACE
    folder_resource_id: str | None = None
    origins: str = "*"
    is_secure: bool = False
