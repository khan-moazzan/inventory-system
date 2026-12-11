# Visually-Guided Inventory System

A smart inventory management system using individually
addressable LEDs to guide users to physical stock locations.

## Hardware
- Raspberry Pi 5
- GLEDOPTO ESP32 WLED Controller
- BTF-LIGHTING 800-pixel COB LED Strip

## Software
- Python
- FastAPI
- SQLite
- React + TypeScript
- WLED JSON API

## Owner interface

Run from the project root. The frontend needs Node 22.12+ and pnpm only at build time.
Skip the frontend build if you have the bundle with `frontend/dist/index.html`.

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm build
cd ..
```

Use a fresh Python environment for the Pi. The old Mac .venv in Git is machine-specific.
Install dependencies once while online, then run locally.

```sh
python3 -m venv .shelf
.shelf/bin/python -m pip install -r requirements.txt
.shelf/bin/python -m pytest -q
.shelf/bin/python -m backend.main
```

Choose an owner password at the terminal prompt. Open [the editor](http://127.0.0.1:8000)
on the same computer and enter the password. It lasts until the server stops.
An existing `adminPassword` environment variable skips the prompt.
Use one process and keep it on loopback. All API routes require the owner password.
Do not forward plain HTTP to the school network.

The default controller is simulated. It uses the same JSON requests and the same
local `inventory.sqlite3` as live mode. Preview does not save an item.
Click the ruler's strip to position an item in quarter-inch steps, or type both
measurements with up to three decimal places. Select a saved item to edit or delete it.

## Physical check

On the Pi connected to LED-Shelf, start with the read-only check.

```sh
.shelf/bin/python -m backend.check http://192.168.50.2
```

For the school proxy, substitute `https://10.37.14.80:8443` if it is configured
to forward WLED requests. TLS verification stays enabled. An unreachable device,
an unexpected pixel count, or incompatible segment settings should be investigated
before any preview. The app never changes controller configuration.

Once the check passes, test the first four LEDs and start the editor in live mode.

```sh
.shelf/bin/python -m backend.check http://192.168.50.2 --preview
wledUrl=http://192.168.50.2 .shelf/bin/python -m backend.main
```

Look for a three-second green highlight at the data-input end on the left.
The rest of the strip goes dark during the test. The backend then releases the
temporary pixel control and restores the prior power state. If power or network
access is interrupted, check the controller for a frozen segment. A successful
HTTP response alone cannot confirm wiring, physical direction or color.

## How it works

- `backend/inventory/locations.py` converts inches into pixel boundaries.
  The scale is 800 × 25.4 / 5000 = 4.064 pixels per inch.
  Round the start and the end separately, with half pixels rounded up.
  A 12-inch item starting at zero uses [0, 49), so its last LED is 48.
- `backend/inventory/repository.py` checks measured space and LED ranges
  inside one SQLite write transaction. Adjacent items can share a boundary.
- `backend/lighting/controller.py` reads WLED state and sends temporary pixel ranges
  through the [WLED JSON API](https://kno.wled.ge/interfaces/json-api/).
  Only one preview can run at a time. The mock uses an in-memory array of 800 pixels.
- `backend/main.py` serves the compiled React assets and the owner API. The browser
  displays an immediate estimate. Python validates and recalculates every submitted range.

| Owner route | Purpose |
| --- | --- |
| GET /api/shelf | Read geometry, preview duration, mode and items in strip order |
| GET /api/controller | Check preview readiness |
| POST /api/preview | Test startInches and lengthInches, with optional itemId query parameter when editing |
| POST /api/items | Save name, startInches and lengthInches |
| PUT /api/items/{id} | Replace a saved item using the same fields |
| DELETE /api/items/{id} | Remove the assignment |
