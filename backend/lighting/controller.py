import asyncio

import httpx

from backend.config import pixelCount, previewSeconds
from .mock import MockWled


class ControllerError(Exception):
    pass


class Controller:
    def __init__(self, url=None):
        self.mock = None if url else MockWled()
        self.lock = asyncio.Lock()
        self.client = httpx.AsyncClient(
            base_url=url or "http://mock",
            transport=httpx.MockTransport(self.mock.handle) if self.mock else None,
            timeout=3,
            trust_env=False,
        )

    async def readState(self, *, forPreview=True):
        try:
            data = (await self.client.get("/json")).raise_for_status().json()
            count = data["info"]["leds"]["count"]
            state = data["state"]
            segments = state["seg"]
            if count != pixelCount:
                raise ControllerError(f"WLED reports {count} pixels. Expected {pixelCount}.")
            if not forPreview:
                return
            if not isinstance(state["on"], bool):
                raise ControllerError("Invalid WLED power state.")
            if data["info"].get("live") or state.get("pl", -1) != -1:
                raise ControllerError("Stop live streaming or the playlist before previewing.")
            if len(segments) != 1:
                raise ControllerError("Preview needs one full-length WLED segment.")
            segment = segments[0]
            if type(segment["id"]) is not int or segment["id"] < 0:
                raise ControllerError("Invalid WLED segment ID.")
            if (segment["start"] != 0 or segment["stop"] != count
                    or segment.get("grp", 1) != 1 or segment.get("spc", 0)
                    or any(segment.get(key) for key in ("rev", "mi", "of", "frz"))
                    or not segment.get("on", True)):
                raise ControllerError("Use one active, unfrozen, left-to-right segment without grouping.")
            return {"on": state["on"], "seg": {"id": segment["id"], "frz": False}}
        except httpx.HTTPError as error:
            raise ControllerError("Cannot reach WLED. Check the address and network.") from error
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            raise ControllerError("Unexpected WLED response. Check the controller URL.") from error

    async def send(self, state):
        try:
            response = await self.client.post("/json/state", json=state)
            if response.raise_for_status().json().get("success") is not True:
                raise ControllerError("WLED did not acknowledge the command.")
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise ControllerError("WLED did not confirm the lighting change.") from error

    async def preview(self, start, stop):
        if not 0 <= start < stop <= pixelCount:
            raise ControllerError("Invalid LED range.")
        if self.lock.locked():
            raise ControllerError("A preview is already running.")
        async with self.lock:
            restore = await self.readState()
            # WLED freezes the segment for individual pixel control. Release it afterward.
            pixels = [0, pixelCount, "000000", start, stop, "002018"]
            try:
                await self.send({"on": True, "seg": {"id": restore["seg"]["id"], "i": pixels}})
                await asyncio.sleep(previewSeconds)
            finally:
                try:
                    await self.send(restore)
                except ControllerError as error:
                    raise ControllerError("Could not restore WLED. Check the strip and unfreeze the segment.") from error
