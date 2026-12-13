"""Sensors for macmon."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import time
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    CONF_NAME,
    PERCENTAGE,
    REVOLUTIONS_PER_MINUTE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfInformation,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import MacmonConfigEntry
from .coordinator import MacmonCoordinator
from .entity import MacmonEntity


def _pct(v: Any) -> float | None:
    return None if v is None else round(float(v) * 100, 1)


def _mem(key: str) -> Callable[[dict], Any]:
    return lambda d: (d.get("memory") or {}).get(key)


def _ram_pct(d: dict) -> float | None:
    m = d.get("memory") or {}
    if not m.get("ram_total"):
        return None
    return round(m["ram_usage"] / m["ram_total"] * 100, 1)


@dataclass(frozen=True, kw_only=True)
class MacmonSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]


W = dict(device_class=SensorDeviceClass.POWER, native_unit_of_measurement=UnitOfPower.WATT,
         state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=2)
PCT = dict(native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT,
           suggested_display_precision=1)
TEMP = dict(device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=1)
BYTES = dict(device_class=SensorDeviceClass.DATA_SIZE, native_unit_of_measurement=UnitOfInformation.BYTES,
             suggested_unit_of_measurement=UnitOfInformation.GIBIBYTES,
             state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=2)
RATE = dict(device_class=SensorDeviceClass.DATA_RATE,
            native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
            suggested_unit_of_measurement=UnitOfDataRate.MEGABYTES_PER_SECOND,
            state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=2)
MHZ = dict(device_class=SensorDeviceClass.FREQUENCY, native_unit_of_measurement=UnitOfFrequency.MEGAHERTZ,
           state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=0)

SENSORS: tuple[MacmonSensorDescription, ...] = (
    # Usage
    MacmonSensorDescription(key="cpu_usage", name="CPU usage", icon="mdi:cpu-64-bit",
                            value_fn=lambda d: _pct(d.get("cpu_active_ratio")), **PCT),
    MacmonSensorDescription(key="cpu_load_scaled", name="CPU load (frequency-scaled)", icon="mdi:cpu-64-bit",
                            value_fn=lambda d: _pct(d.get("cpu_scaled_ratio")), entity_registry_enabled_default=False, **PCT),
    MacmonSensorDescription(key="gpu_usage", name="GPU usage", icon="mdi:expansion-card",
                            value_fn=lambda d: _pct(d.get("gpu_active_ratio")), **PCT),
    MacmonSensorDescription(key="gpu_load_scaled", name="GPU load (frequency-scaled)", icon="mdi:expansion-card",
                            value_fn=lambda d: _pct(d.get("gpu_scaled_ratio")), entity_registry_enabled_default=False, **PCT),
    MacmonSensorDescription(key="gpu_freq", name="GPU frequency",
                            value_fn=lambda d: d.get("gpu_freq_mhz"), entity_registry_enabled_default=False, **MHZ),
    # Temperatures
    MacmonSensorDescription(key="cpu_temp", name="CPU temperature",
                            value_fn=lambda d: (d.get("temp") or {}).get("cpu_temp_avg"), **TEMP),
    MacmonSensorDescription(key="gpu_temp", name="GPU temperature",
                            value_fn=lambda d: (d.get("temp") or {}).get("gpu_temp_avg"), **TEMP),
    # Power
    MacmonSensorDescription(key="cpu_power", name="CPU power", value_fn=lambda d: d.get("cpu_power"), **W),
    MacmonSensorDescription(key="gpu_power", name="GPU power", value_fn=lambda d: d.get("gpu_power"), **W),
    MacmonSensorDescription(key="ane_power", name="Neural Engine power", value_fn=lambda d: d.get("ane_power"), **W),
    MacmonSensorDescription(key="ram_power", name="Memory power", value_fn=lambda d: d.get("ram_power"),
                            entity_registry_enabled_default=False, **W),
    MacmonSensorDescription(key="chip_power", name="Chip power",
                            value_fn=lambda d: d.get("chip_power", d.get("all_power")), **W),
    MacmonSensorDescription(key="sys_power", name="System power", value_fn=lambda d: d.get("sys_power"), **W),
    MacmonSensorDescription(key="dc_in_power", name="Power adapter input", value_fn=lambda d: d.get("dc_in_power"),
                            entity_registry_enabled_default=False, **W),
    # Memory
    MacmonSensorDescription(key="ram_usage", name="RAM used", value_fn=_mem("ram_usage"), **BYTES),
    MacmonSensorDescription(key="ram_total", name="RAM total", value_fn=_mem("ram_total"),
                            entity_category=EntityCategory.DIAGNOSTIC, **BYTES),
    MacmonSensorDescription(key="ram_percent", name="RAM usage", icon="mdi:memory", value_fn=_ram_pct, **PCT),
    MacmonSensorDescription(key="swap_usage", name="Swap used", value_fn=_mem("swap_usage"), **BYTES),
    MacmonSensorDescription(key="memory_pressure", name="Memory pressure", icon="mdi:gauge",
                            value_fn=_mem("pressure_percent"), **PCT),
    MacmonSensorDescription(key="gpu_mem_in_use", name="GPU memory in use", value_fn=lambda d: d.get("gpu_mem_in_use"),
                            entity_registry_enabled_default=False, **BYTES),
    # I/O
    MacmonSensorDescription(key="net_in", name="Network download", icon="mdi:download-network",
                            value_fn=lambda d: d.get("net_in"), **RATE),
    MacmonSensorDescription(key="net_out", name="Network upload", icon="mdi:upload-network",
                            value_fn=lambda d: d.get("net_out"), **RATE),
    MacmonSensorDescription(key="disk_read", name="Disk read", icon="mdi:harddisk",
                            value_fn=lambda d: d.get("disk_read"), **RATE),
    MacmonSensorDescription(key="disk_write", name="Disk write", icon="mdi:harddisk",
                            value_fn=lambda d: d.get("disk_write"), **RATE),
    # Misc
    MacmonSensorDescription(key="uptime", name="Uptime", device_class=SensorDeviceClass.DURATION,
                            native_unit_of_measurement=UnitOfTime.SECONDS,
                            suggested_unit_of_measurement=UnitOfTime.DAYS, suggested_display_precision=1,
                            entity_category=EntityCategory.DIAGNOSTIC, value_fn=lambda d: d.get("uptime")),
)

BATTERY = MacmonSensorDescription(
    key="battery", name="Battery", device_class=SensorDeviceClass.BATTERY,
    native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda d: d.get("battery_percent"),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: MacmonConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coord = entry.runtime_data
    name = entry.data[CONF_NAME]
    data = coord.data or {}

    entities: list[SensorEntity] = [MacmonSensor(coord, entry.entry_id, name, d) for d in SENSORS]
    if data.get("battery_percent") is not None:
        entities.append(MacmonSensor(coord, entry.entry_id, name, BATTERY))

    for i, fan in enumerate(data.get("fans") or []):
        fan_name = fan.get("name", f"fan{i}")
        entities.append(MacmonSensor(coord, entry.entry_id, name, MacmonSensorDescription(
            key=f"fan_{fan_name}", name=f"Fan {fan_name}", icon="mdi:fan",
            native_unit_of_measurement=REVOLUTIONS_PER_MINUTE, state_class=SensorStateClass.MEASUREMENT,
            value_fn=lambda d, n=fan_name: next(
                (f.get("rpm") for f in d.get("fans") or [] if f.get("name") == n), None),
        )))

    for tier in data.get("cpu_tiers") or []:
        label = tier.get("label", "_")
        entities.append(MacmonSensor(coord, entry.entry_id, name, MacmonSensorDescription(
            key=f"cpu_{label}_usage", name=f"CPU {label}-cores usage", icon="mdi:cpu-64-bit",
            value_fn=lambda d, l=label: _pct(_tier(d, l).get("active_ratio")), **PCT,
        )))
        entities.append(MacmonSensor(coord, entry.entry_id, name, MacmonSensorDescription(
            key=f"cpu_{label}_freq", name=f"CPU {label}-cores frequency", entity_registry_enabled_default=False,
            value_fn=lambda d, l=label: _tier(d, l).get("freq_mhz"), **MHZ,
        )))

    # One kWh counter per power sensor, for the Energy dashboard and long-term totals.
    entities.extend(
        MacmonEnergySensor(coord, entry.entry_id, name, d)
        for d in SENSORS
        if d.device_class == SensorDeviceClass.POWER
    )

    async_add_entities(entities)


def _tier(d: dict, label: str) -> dict:
    return next((t for t in d.get("cpu_tiers") or [] if t.get("label") == label), {})


class MacmonSensor(MacmonEntity, SensorEntity):
    entity_description: MacmonSensorDescription

    def __init__(self, coord: MacmonCoordinator, entry_id: str, name: str, desc: MacmonSensorDescription) -> None:
        super().__init__(coord, entry_id, name, desc.key)
        self.entity_description = desc

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data or {})


# Readings further apart than this (Mac asleep, off or unreachable) are not
# bridged: the energy for the gap is left out instead of guessed.
MAX_GAP_SECONDS = 300


def integrate_kwh(
    kwh: float, last_w: float | None, last_t: float | None, w: float | None, now: float
) -> float:
    """Add the energy between two power readings (trapezoid rule) to kwh."""
    if w is None or last_w is None or last_t is None:
        return kwh
    dt = now - last_t
    if dt <= 0 or dt > MAX_GAP_SECONDS:
        return kwh
    return kwh + (last_w + w) / 2 * dt / 3_600_000


class MacmonEnergySensor(MacmonEntity, RestoreSensor):
    """Energy in kWh, summed up from one of the power sensors.

    The total survives Home Assistant restarts (restored from the last state).
    """

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 3

    def __init__(
        self, coord: MacmonCoordinator, entry_id: str, name: str, power: MacmonSensorDescription
    ) -> None:
        super().__init__(coord, entry_id, name, power.key.removesuffix("_power") + "_energy")
        self._power_fn = power.value_fn
        label = str(power.name)
        self._attr_name = (
            label.removesuffix(" power") + " energy" if label.endswith(" power") else label + " energy"
        )
        self._attr_entity_registry_enabled_default = power.entity_registry_enabled_default
        self._kwh = 0.0
        self._last_w: float | None = None
        self._last_t: float | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_sensor_data()
        if last is not None and last.native_value is not None:
            try:
                self._kwh = float(last.native_value)
            except (TypeError, ValueError):
                pass
        self._sample()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._sample()
        super()._handle_coordinator_update()

    def _sample(self) -> None:
        now = time.monotonic()
        w = None
        if self.coordinator.last_update_success:
            value = self._power_fn(self.coordinator.data or {})
            w = None if value is None else float(value)
        self._kwh = integrate_kwh(self._kwh, self._last_w, self._last_t, w, now)
        self._last_w, self._last_t = w, now

    @property
    def native_value(self) -> float:
        return round(self._kwh, 6)
