"""The combined scene changes work together: saved lists, app DIYs and refresh."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

from custom_components.govee.models.account_diy import AccountDiy
from custom_components.govee.models.device import GoveeCapability, GoveeDevice
from custom_components.govee.scene_cache import SceneCacheManager

DEV = "AA:BB:CC:DD:EE:FF:00:31"
DEVICE = GoveeDevice(
    device_id=DEV,
    sku="H6173",
    name="Strip",
    device_type="devices.types.light",
    capabilities=(GoveeCapability(type="devices.capabilities.dynamic_scene", instance="diyScene", parameters={}),),
)


class _Store:
    saved: dict[str, Any] | None = None

    async def async_load(self) -> None:
        return None

    def async_delay_save(self, func: Any, delay: float) -> None:
        self.saved = func()


async def test_prefetch_saves_the_merged_diy_list_and_refresh_updates_it() -> None:
    api = AsyncMock()
    api.get_diy_scenes.return_value = [{"name": "Red", "value": 1}]
    probe = AsyncMock(return_value=[AccountDiy(code=901, name="Red"), AccountDiy(code=902, name="Blue")])
    cache = SceneCacheManager(api, diy_probe=probe)
    store = _Store()
    cache.attach_store(store)  # type: ignore[arg-type]

    assert await cache.async_prefetch([DEVICE], True, True, timeout=5) == 0
    merged = [{"name": "Red", "value": 1}, {"name": "Blue", "value": 902}]
    assert await cache.async_get_diy_scenes(DEV, DEVICE) == merged
    assert store.saved == {"scenes": {}, "diy": {DEV: merged}}

    api.get_diy_scenes.return_value = [{"name": "Red", "value": 1}, {"name": "Blue", "value": 2}]
    refreshed = await cache.async_get_diy_scenes(DEV, DEVICE, refresh=True)
    assert [scene["value"] for scene in refreshed] == [1, 2]
    assert store.saved == {"scenes": {}, "diy": {DEV: refreshed}}
