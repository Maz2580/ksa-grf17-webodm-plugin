# KSA-GRF17 WebODM Plugin

A [WebODM](https://www.opendronemap.org/webodm/) plugin that automatically configures the **KSA-GRF17** (Saudi Arabia Geodetic Reference Frame 2017) coordinate system for drone image processing.

Users simply upload their drone images — the plugin reads GPS coordinates from the image EXIF data, detects the correct UTM zone, and injects the appropriate KSA-GRF17 PROJ string. No manual CRS configuration needed.

## Features

- **Automatic UTM zone detection** from drone image GPS (EXIF) data
- **Supports all 5 KSA UTM zones** (36N–40N, EPSG 9356–9360)
- **Auto-injects KSA-GRF17 PROJ string** with the 7-parameter Helmert transformation
- **KSA boundary check** — only applies to images within Saudi Arabia
- **Zero configuration** for end users — just upload and process
- **No external network calls** — fully self-contained and auditable
- **REST API** for programmatic access to zone detection and presets

## Quick Start

### 1. Download

Download `ksa_grf17_auto.zip` from the [`dist/`](dist/) folder or from [Releases](https://github.com/Maz2580/ksa-grf17-webodm-plugin/releases).

### 2. Extract

```bash
unzip ksa_grf17_auto.zip
```

### 3. Install

Copy the plugin into **both** WebODM containers:

```bash
docker cp ksa_grf17_auto webapp:/webodm/coreplugins/ksa_grf17_auto
docker cp ksa_grf17_auto worker:/webodm/coreplugins/ksa_grf17_auto
docker restart webapp worker
```

### 4. Use

Upload drone images from Saudi Arabia to WebODM. The plugin automatically sets the correct coordinate system. That's it.

## KSA-GRF17 Technical Details

| Parameter | Value |
|-----------|-------|
| **Datum** | ITRF2014 at epoch 2017.0 |
| **Ellipsoid** | GRS 1980 |
| **TOWGS84** | `0, 0, 0, -8.393, 0.749, -10.276, 0` |
| **Transformation** | EPSG:9383 (7-parameter Helmert) |

### Supported UTM Zones

| Zone | EPSG | Coverage |
|------|------|----------|
| 36N | 9356 | Western border (30°–36° E) |
| 37N | 9357 | Jeddah, Mecca (36°–42° E) |
| 38N | 9358 | Riyadh, Medina (42°–48° E) |
| 39N | 9359 | Dammam, Dhahran (48°–54° E) |
| 40N | 9360 | Eastern border (54°–60° E) |

## Repository Structure

```
├── plugin/                     # Plugin source code
│   ├── __init__.py             # Module init (exports Plugin class + signals)
│   ├── plugin.py               # Plugin class, menu, API endpoints
│   ├── signals.py              # Auto-injection via Django signals
│   ├── ksa_grf17.py            # Core module: zones, PROJ strings, GPS detection
│   ├── manifest.json           # WebODM plugin metadata
│   ├── requirements.txt        # Python dependencies (exifread)
│   ├── public/
│   │   ├── app.jsx             # React UI panel for task creation
│   │   └── main.js             # Dashboard hook registration
│   └── templates/
│       └── index.html          # Plugin info page
├── dist/
│   └── ksa_grf17_auto.zip      # Ready-to-install package
├── scripts/
│   └── modify_exif_gps.py      # Utility: modify image GPS for testing
├── docs/
│   ├── installation-guide.md   # Step-by-step installation (Linux + Windows)
│   └── complete-guide.md       # Full KSA-GRF17 reference guide
├── LICENSE
└── README.md
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/plugins/ksa_grf17_auto/zones/` | List all KSA-GRF17 zones |
| `GET /api/plugins/ksa_grf17_auto/detect/{task_id}/` | Detect zone from task images |
| `GET /api/plugins/ksa_grf17_auto/preset/{zone}/` | Get processing options for a zone |

## Documentation

- **[Installation Guide](docs/installation-guide.md)** — Step-by-step setup for Linux servers and Windows testing
- **[Complete Guide](docs/complete-guide.md)** — Full KSA-GRF17 background, PROJ strings, GCP preparation, validation

## Requirements

- WebODM 2.0.0 or later (Docker-based installation)
- Docker with access to `webapp` and `worker` containers

## Author

**Mazdak Ghasemi**
[CSDILA](https://eng.unimelb.edu.au/csdila) — Centre for Spatial Data Infrastructures and Land Administration
University of Melbourne

## License

[MIT](LICENSE)
