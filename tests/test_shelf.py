import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.inventory.locations import Item
from backend.inventory.repository import Conflict, Inventory
from backend.lighting.controller import Controller, ControllerError
from backend.main import createApp


def location(start=0, length=12, name="Bagels"):
    return {"name": name, "startInches": start, "lengthInches": length}


@pytest.fixture
def client(tmp_path):
    with TestClient(createApp("owner", database=tmp_path / "items.db")) as client:
        client.headers["Authorization"] = "Bearer owner"
        yield client


@pytest.mark.parametrize("start,length,first,stop", [
    (0, 12, 0, 49),
    (12, 18, 49, 122),
    (30, 10, 122, 163),
    (0, 196.85, 0, 800),
    (196.6, 0.25, 799, 800),
    (15.625, 1, 64, 68),
])
def testBoundaries(start, length, first, stop):
    item = Item(**location(start, length))
    assert (item.start, item.stop) == (first, stop)


@pytest.mark.parametrize("start,length", [
    (-1, 1), (0, 0), (0, 0.01), (0, 196.851), (1, 0.1234), (1, "NaN"),
])
def testInvalidRange(client, start, length):
    data = location(start, length)
    assert client.post("/api/items", json=data).status_code == 422
    del data["name"]
    assert client.post("/api/preview", json=data).status_code == 422


def testAccess(client):
    for password in ("", "Bearer wrong"):
        client.headers["Authorization"] = password
        for method, path in [
            ("GET", "shelf"), ("GET", "controller"), ("POST", "items"),
            ("PUT", "items/1"), ("DELETE", "items/1"), ("POST", "preview"),
        ]:
            assert client.request(method, "/api/" + path, json={}).status_code == 401


def testLocations(client):
    assert client.get("/api/shelf").json()["simulated"]
    assert client.get("/api/controller").json() == {"pixelCount": 800}
    assert client.post("/api/items", json=location(name="  ")).status_code == 422
    first = client.post("/api/items", json=location()).json()
    assert first["stop"] == 49
    second = client.post("/api/items", json=location(12, 18, "Cream cheese"))
    assert second.status_code == 201
    assert client.post("/api/items", json=location(0, 40)).status_code == 409
    assert client.put("/api/items/1", json=location(1, 12)).status_code == 409
    assert client.put("/api/items/1", json=location(1, 11)).status_code == 200
    assert client.get("/api/shelf").json()["items"][0]["start"] == 4
    preview = {"startInches": 12, "lengthInches": 2}
    assert client.post("/api/preview", json=preview).status_code == 409
    assert client.delete("/api/items/1").status_code == 204
    assert client.get("/api/shelf").json()["items"] == [second.json()]


def testConcurrentSaveAndReopen(tmp_path):
    path = tmp_path / "items.db"
    inventory = Inventory(path)

    def save(name):
        try:
            inventory.save(Item(**location(name=name)))
            return True
        except Conflict:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(save, ["Bagels", "Bread"])) == 1
    assert len(Inventory(path).items()) == 1


def testPreviewAndRestore():
    async def run():
        controller = Controller()
        mock = controller.mock
        async with controller.client:
            preview = asyncio.create_task(controller.preview(49, 122))
            await asyncio.sleep(0.01)
            assert mock.state["on"] and mock.segment["frz"]
            assert [i for i, color in enumerate(mock.pixels) if color != "000000"] == list(range(49, 122))
            with pytest.raises(ControllerError, match="already running"):
                await controller.preview(0, 4)
            preview.cancel()
            with pytest.raises(asyncio.CancelledError):
                await preview
            assert not mock.state["on"] and not mock.segment["frz"]
            assert set(mock.pixels) == {"000000"}

    asyncio.run(run())


def testWrongHardware():
    async def run():
        controller = Controller()
        mock = controller.mock
        async with controller.client:
            mock.segment["rev"] = True
            with pytest.raises(ControllerError, match="left-to-right"):
                await controller.preview(0, 4)
            mock.pixels.pop()
            with pytest.raises(ControllerError, match="799"):
                await controller.preview(0, 4)
            assert not mock.state["on"]

    asyncio.run(run())


def testPhysicalOverlapSmallerThanOneLed(client):
    client.post("/api/items", json=location())
    # Both boundaries round to LED 49, but the two items would touch the same shelf space.
    assert client.post("/api/items", json=location(11.99, 1)).status_code == 409
    assert client.post("/api/items", json=location(12, 1)).status_code == 201


def testPreviewDoesNotSave(client, monkeypatch):
    monkeypatch.setattr("backend.lighting.controller.previewSeconds", 0)
    placement = {"startInches": 12, "lengthInches": 18}
    assert client.post("/api/preview", json=placement).json() == {"start": 49, "stop": 122}
    assert client.get("/api/shelf").json()["items"] == []
    client.post("/api/items", json=location(12, 18))
    assert client.post("/api/preview?itemId=1", json=placement).status_code == 200
    assert client.post("/api/preview?itemId=2", json=placement).status_code == 409
