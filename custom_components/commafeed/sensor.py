"""Sensor platform for CommaFeed."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CommaFeedConfigEntry
from .coordinator import CommaFeedCoordinator, CommaFeedData
from .entity import CommaFeedEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class CommaFeedSensorDescription(SensorEntityDescription):
    value_fn: Callable[[CommaFeedData], Any]


DESCRIPTIONS: tuple[CommaFeedSensorDescription, ...] = (
    CommaFeedSensorDescription(
        key="unread_total",
        translation_key="unread_total",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("unread_total"),
    ),
    CommaFeedSensorDescription(
        key="feeds_total",
        translation_key="feeds_total",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("feeds_total"),
    ),
    CommaFeedSensorDescription(
        key="categories_total",
        translation_key="categories_total",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("categories_total"),
    ),
    CommaFeedSensorDescription(
        key="starred_total",
        translation_key="starred_total",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("starred_total"),
    ),
    CommaFeedSensorDescription(
        key="version",
        translation_key="version",
        value_fn=lambda d: d.get("version"),
    ),
    CommaFeedSensorDescription(
        key="latest_article",
        translation_key="latest_article",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda d: (d.get("latest") or {}).get("date"),
    ),
)


class CommaFeedSensor(CommaFeedEntity, SensorEntity):
    entity_description: CommaFeedSensorDescription

    def __init__(
        self, coordinator: CommaFeedCoordinator, description: CommaFeedSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{description.key}"

    @property
    def native_value(self) -> Any:
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "latest_article":
            return None
        latest = (self.coordinator.data or {}).get("latest")
        if not latest:
            return None
        return {
            "title": latest.get("title"),
            "author": latest.get("author"),
            "feed_name": latest.get("feed_name"),
            "feed_id": latest.get("feed_id"),
            "url": latest.get("url"),
            "entry_id": latest.get("id"),
        }


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CommaFeedConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(CommaFeedSensor(coordinator, desc) for desc in DESCRIPTIONS)
