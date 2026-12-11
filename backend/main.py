import os
from contextlib import asynccontextmanager
from getpass import getpass
from secrets import compare_digest
from typing import Optional
from urllib.parse import unquote

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import pixelCount, pixelsPerInch, previewSeconds, project
from backend.inventory.locations import Item, Placement
from backend.inventory.repository import Conflict, Inventory
from backend.lighting.controller import Controller, ControllerError


def createApp(password, url=None, database=project / "inventory.sqlite3"):
    if not password.strip():
        raise ValueError("Set a non-empty owner password.")
    inventory = Inventory(database)
    controller: Controller

    @asynccontextmanager
    async def lifespan(app):
        nonlocal controller
        controller = Controller(url)
        async with controller.client:
            yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def requireOwner(authorization: str = Header(default="")):
        expected = f"Bearer {password}".encode()
        if not compare_digest(unquote(authorization).encode(), expected):
            raise HTTPException(401, "Incorrect owner password.")

    api = APIRouter(prefix="/api", dependencies=[Depends(requireOwner)])

    @app.exception_handler(Conflict)
    @app.exception_handler(ControllerError)
    async def showError(request, error):
        code = 503 if isinstance(error, ControllerError) else 409
        return JSONResponse({"detail": str(error)}, status_code=code)

    @api.get("/shelf")
    def shelf():
        return {
            "items": inventory.items(),
            "pixelCount": pixelCount,
            "pixelsPerInch": float(pixelsPerInch),
            "previewSeconds": previewSeconds,
            "simulated": controller.mock is not None,
        }

    @api.get("/controller")
    async def checkController():
        await controller.readState()
        return {"pixelCount": pixelCount}

    @api.post("/preview")
    async def preview(placement: Placement, itemId: Optional[int] = None):
        inventory.checkPreview(placement, itemId)
        await controller.preview(placement.start, placement.stop)
        return {"start": placement.start, "stop": placement.stop}

    async def verifyCount():
        await controller.readState(forPreview=False)

    @api.post("/items", status_code=201, dependencies=[Depends(verifyCount)])
    def addItem(item: Item):
        return inventory.save(item)

    @api.put("/items/{itemId}", dependencies=[Depends(verifyCount)])
    def editItem(itemId: int, item: Item):
        return inventory.save(item, itemId)

    @api.delete("/items/{itemId}", status_code=204)
    def deleteItem(itemId: int):
        inventory.delete(itemId)

    app.include_router(api)
    assets = project / "frontend" / "dist"
    if assets.is_dir():
        app.mount("/", StaticFiles(directory=assets, html=True))
    return app


if __name__ == "__main__":
    password = os.getenv("adminPassword") or getpass("Choose the owner password for this run: ")
    app = createApp(password, os.getenv("wledUrl"))
    uvicorn.run(app, host="127.0.0.1", port=8000)
