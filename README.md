# HueStock

A small web app for tracking thread spools and finding the closest available shade for a customer order. It runs locally with Python and SQLite.

## Features
- Add spools, picking the colour from a photo or a colour picker
- Use and restock spools, with a low-stock label (2 or fewer)
- Match a requested colour against stock using CIE76 colour difference
- Save and view customer orders
- Browse a 40-shade reference library

## Tech stack
Python (standard library), SQLite, HTML, CSS, JavaScript

## Run it
Requires Python 3.8 or newer. There are no packages to install.

```bash
python server.py    # or: python3 server.py
```

Open http://127.0.0.1:8000. Data is saved in `huestock.db`.

## Project structure
| File | Purpose |
|---|---|
| `server.py` | Web server, API, database and colour matching |
| `index.html` | User interface |

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/data` | Spools, orders and shades |
| POST | `/api/spools` | Add a spool |
| POST | `/api/stock` | Change stock by one |
| POST | `/api/match` | Find the closest shades |
| POST | `/api/orders` | Save an order |

## Colour matching
Colours are converted to CIELAB. A difference (ΔE) up to 12 is a close match, up to 22 is approximate, and above that is not suitable.

## Limitations
Single user, no login, intended for local use only. Colours picked from photos depend on lighting.

## Credit
The idea is modelled on [ShadeVault](https://github.com/VinayakGawade009/ShadeVault) by Vinayak Gawade. HueStock is a separate implementation written with AI assistance.
