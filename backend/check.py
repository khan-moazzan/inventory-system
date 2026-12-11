import argparse
import asyncio

from backend.config import pixelCount
from backend.lighting.controller import Controller, ControllerError


async def check(url, preview):
    controller = Controller(url)
    try:
        await controller.readState()
        print(f"{url or 'Simulation'} ready, {pixelCount} pixels")
        if preview:
            await controller.preview(0, 4)
            if url:
                print("Preview finished. Confirm that only the first four LEDs lit on the left.")
            else:
                print("Simulation complete. No hardware contacted.")
    except ControllerError as error:
        raise SystemExit(str(error))
    finally:
        await controller.client.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    asyncio.run(check(args.url, args.preview))
