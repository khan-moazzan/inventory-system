# Visually-Guided Inventory System

- Keep the owner interface first. Customer workflows, routing and multi-user lighting come later.
- Python FastAPI serves the locally built React + TypeScript app. Run one process on loopback. Require the owner password for every admin API. Keep secrets and databases out of Git.
- Use camelCase for project variables and functions. Keep HTTP in backend/main.py, measurements and SQLite in backend/inventory, and all WLED calls in backend/lighting.
- Measure from the data input on the left. Round both absolute boundaries independently. Use [start, stop) throughout, including overlap checks. Show the last lit pixel as stop minus one.
- Use a mock by default. Verify the live pixel count before lighting. Never write WLED configuration, current limits, firmware, GPIO or color order. Do not change networking, DHCP, Nginx or system settings without explicit approval.
- Keep everything offline at runtime. Run python -m pytest and build frontend with pnpm build before handoff. Report physical observations separately from simulation.
