# KSA-GRF17 Implementation in WebODM - Complete Guide
## From Zero to Production: Installation, Configuration, Processing & Validation

**Prepared:** February 2026
**Project:** KSA-GRF17 Geodetic Reference Frame Implementation
**Purpose:** Step-by-step guide for implementing KSA-GRF17 coordinate system in WebODM for drone mapping in Saudi Arabia

---

# TABLE OF CONTENTS

1. [Background & Concepts](#1-background--concepts)
2. [PHASE 0 - Prerequisites Checklist](#2-phase-0---prerequisites-checklist)
3. [PHASE 1 - Linux Server Setup From Scratch](#3-phase-1---linux-server-setup-from-scratch)
4. [PHASE 2 - Determine the Correct PROJ String](#4-phase-2---determine-the-correct-proj-string)
5. [PHASE 3 - Prepare the GCP File](#5-phase-3---prepare-the-gcp-file)
6. [PHASE 4 - Configure and Run WebODM Task](#6-phase-4---configure-and-run-webodm-task)
7. [PHASE 5 - Validate the Output](#7-phase-5---validate-the-output)
8. [PHASE 6 - Handle Vertical Datum](#8-phase-6---handle-vertical-datum-if-required)
9. [PHASE 7 - CLI Processing (Alternative to WebODM GUI)](#9-phase-7---cli-processing-alternative-to-webodm-gui)
10. [PHASE 8 - Verify Output in QGIS](#10-phase-8---verify-output-in-qgis)
11. [Troubleshooting Quick Reference](#11-troubleshooting-quick-reference)
12. [Summary Workflow Diagram](#12-summary-workflow-diagram)
13. [Glossary](#13-glossary)
14. [Key Resources & Bookmarks](#14-key-resources--bookmarks)

---

# 1. Background & Concepts

## What is this project about?

The team is doing **drone mapping** in Saudi Arabia. Drones fly over an area, take hundreds of overlapping photos, and software stitches them together into:
- **Orthophotos** (a georeferenced aerial map)
- **Digital Surface Models (DSM)** (a 3D elevation model)
- **Point Clouds** (millions of 3D points representing the surface)

The software is **WebODM** (Web OpenDroneMap), running on the **GEOSA server**.

## What is KSA-GRF17?

**KSA-GRF17** = Kingdom of Saudi Arabia Geodetic Reference Frame 2017

- Saudi Arabia's **official national coordinate system** since 2018
- Based on **ITRF2014** at **epoch 2017.0**
- Uses the **GRS 1980 ellipsoid** (Semi-major axis: 6378137.0, Inverse flattening: 298.257222101)
- Replaced older systems: Ain el Abd and MTRF-2000

**Why it matters:** Saudi government requires all survey/mapping deliverables in KSA-GRF17 coordinates.

## KSA-GRF17 to WGS84 Transformation (EPSG:9383)

The 7-Parameter Helmert Transformation (Position Vector method):

| Parameter | Value | Unit |
|-----------|-------|------|
| X-axis translation | 0 | metre |
| Y-axis translation | 0 | metre |
| Z-axis translation | 0 | metre |
| X-axis rotation | -8.393 | milliarc-second |
| Y-axis rotation | 0.749 | milliarc-second |
| Z-axis rotation | -10.276 | milliarc-second |
| Scale difference | 0 | parts per million |

**Accuracy:** 1.0 metre. Valid at 2017.00 and degrading by approximately 2.5cm per year.

## EPSG Codes Reference

| Code | Description |
|------|-------------|
| EPSG:9333 | KSA-GRF17 geographic 2D (lat/lon) |
| EPSG:9332 | KSA-GRF17 geographic 3D (lat/lon/height) |
| EPSG:9331 | KSA-GRF17 geocentric 3D (X, Y, Z) |
| EPSG:9356 | KSA-GRF17 / UTM zone 36N |
| EPSG:9357 | KSA-GRF17 / UTM zone 37N |
| EPSG:9358 | KSA-GRF17 / UTM zone 38N |
| EPSG:9359 | KSA-GRF17 / UTM zone 39N |
| EPSG:9360 | KSA-GRF17 / UTM zone 40N |
| EPSG:9383 | Transformation: KSA-GRF17 -> WGS84 |

## What are GCPs (Ground Control Points)?

Precisely surveyed points on the ground whose coordinates are known with high accuracy. They anchor drone photos to real-world coordinates.

- **Minimum 5 GCPs** per project (8-10 recommended)
- Each GCP must appear in **at least 3-5 images**
- GCPs should be distributed evenly across the survey area

**GCPs vs Checkpoints:**
- **GCPs** = used DURING processing to anchor the model
- **Checkpoints** = EXCLUDED from processing, used AFTER to verify accuracy

---

# 2. PHASE 0 - Prerequisites Checklist

Before any processing, confirm these:

| # | Item | What to Ask/Confirm |
|---|------|-------------------|
| 0.1 | WebODM is running | Can you access the WebODM dashboard at `http://<server-IP>:8000`? |
| 0.2 | Project site location | What is the longitude of the project site? (Determines UTM zone) |
| 0.3 | GCP coordinates available | Do you have surveyed GCPs in KSA-GRF17 format (Easting, Northing, Elevation)? |
| 0.4 | Drone images available | Are all drone images (JPG/TIFF with EXIF GPS data) on the server? |
| 0.5 | Output requirements | Ellipsoidal heights or orthometric heights (KSA-VRF14)? |
| 0.6 | Accuracy requirement | What is the acceptable error tolerance? |

### UTM Zone Quick Lookup

| Longitude Range | UTM Zone | EPSG Code | Example Cities |
|----------------|----------|-----------|----------------|
| 30 E - 36 E | Zone 36N | EPSG:9356 | (Western border areas) |
| 36 E - 42 E | Zone 37N | EPSG:9357 | Jeddah (~39.2 E), Mecca |
| 42 E - 48 E | Zone 38N | EPSG:9358 | Riyadh (~46.7 E), Medina |
| 48 E - 54 E | Zone 39N | EPSG:9359 | Dammam (~50 E), Dhahran |
| 54 E - 60 E | Zone 40N | EPSG:9360 | (Eastern border areas) |

---

# 3. PHASE 1 - Linux Server Setup From Scratch

If you need to set up a fresh Linux server for testing, follow every step below.

## 1.1 Hardware Requirements

| Component | Minimum | Recommended | For Large Projects |
|-----------|---------|-------------|-------------------|
| CPU | 64-bit, 2+ cores | 8+ fast cores | 16+ cores |
| RAM | 4 GB | 16 GB | 32-256 GB |
| Boot Disk | 20 GB | 30 GB | 30 GB |
| Data Storage | 20 GB free | 100 GB free | 10x image set size |
| OS | Ubuntu 22.04+ 64-bit | Ubuntu 24.04 LTS | Ubuntu 24.04 LTS |

> **Rule of thumb:** Disk usage during processing is approximately **8x the size of your image set**. If you have 10 GB of drone images, you need ~80 GB free.

> **RAM scaling:** 16 GB handles ~250 images. 32 GB handles ~500 images. 64 GB handles ~1500 images.

## 1.2 Initial Server Setup

SSH into your server:
```bash
ssh your-username@your-server-ip
```

Update the system:
```bash
sudo apt update && sudo apt upgrade -y
```

Install essential tools:
```bash
sudo apt install -y git curl wget python3 python3-pip unzip
```

## 1.3 Install Docker

### Step A - Add Docker's official GPG key:
```bash
sudo install -m 0755 -d /etc/apt/keyrings

sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc

sudo chmod a+r /etc/apt/keyrings/docker.asc
```

### Step B - Add the Docker repository:
```bash
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

### Step C - Install Docker packages:
```bash
sudo apt-get update

sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

### Step D - Verify Docker is working:
```bash
sudo docker run hello-world
```
You should see "Hello from Docker!" message.

### Step E - (Optional) Allow running Docker without sudo:
```bash
sudo usermod -aG docker $USER
```
**Log out and log back in** for this to take effect.

### Step F - Verify docker compose:
```bash
docker compose version
```
Should return a version number (e.g., Docker Compose version v2.x.x).

## 1.4 Configure Docker Storage (IMPORTANT for Production)

By default, Docker stores everything on the root filesystem at `/var/lib/docker`. This can fill up your boot disk quickly with large drone datasets.

**If you have a separate data volume (recommended):**

```bash
# Stop Docker
sudo systemctl stop docker

# Create a directory on your large volume
sudo mkdir -p /data/docker

# Move existing Docker data
sudo rsync -aP /var/lib/docker/ /data/docker/

# Create a symbolic link
sudo rm -rf /var/lib/docker
sudo ln -s /data/docker /var/lib/docker

# Restart Docker
sudo systemctl start docker

# Verify
sudo docker info | grep "Docker Root Dir"
```

## 1.5 Install WebODM

### Step A - Clone the repository:
```bash
cd ~
git clone https://github.com/OpenDroneMap/WebODM --config core.autocrlf=input --depth 1
cd WebODM
```

### Step B - Start WebODM:
```bash
sudo ./webodm.sh start
```

**First run will take several minutes** as Docker downloads all required container images (~3-5 GB). You'll see progress messages for:
- webapp container
- node-odm-1 container (the processing engine)
- database container

### Step C - Verify it's running:
```bash
sudo ./webodm.sh status
```

### Step D - Access the dashboard:

Open a browser and navigate to:
```
http://your-server-ip:8000
```

**First-time setup:** You'll be prompted to create an admin account (username and password). Remember these credentials!

### Step E - Essential WebODM commands:

| Command | Purpose |
|---------|---------|
| `sudo ./webodm.sh start` | Start WebODM |
| `sudo ./webodm.sh stop` | Stop WebODM |
| `sudo ./webodm.sh restart` | Restart WebODM |
| `sudo ./webodm.sh update` | Update to latest version |
| `sudo ./webodm.sh resetadminpassword newpass` | Reset admin password |
| `sudo ./webodm.sh status` | Check if running |

## 1.6 Verify Firewall / Port Access

WebODM needs these ports open:

| Port | Service |
|------|---------|
| 8000 | WebODM web interface |
| 80 | HTTP (if using reverse proxy) |
| 443 | HTTPS (if using SSL) |
| 22 | SSH access |
| 3000 | NodeODM (processing node, internal) |

```bash
# Check if UFW firewall is active
sudo ufw status

# If active, open required ports
sudo ufw allow 8000/tcp
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

## 1.7 Verify PROJ Library Version (Important for KSA-GRF17)

Check if the PROJ library inside the Docker container supports EPSG:9358:

```bash
# Enter the NodeODM container
sudo docker exec -it $(sudo docker ps --filter "ancestor=opendronemap/nodeodm" -q) bash

# Inside the container, test the EPSG code
projinfo EPSG:9358

# If it works, you'll see KSA-GRF17 / UTM zone 38N details
# If it fails, you'll need to use the full PROJ string (see Phase 2)

# Exit the container
exit
```

**If EPSG:9358 is NOT recognized:** Don't worry, the full PROJ string will work as a fallback. This is expected on older WebODM installations.

## 1.8 Create Project Directory Structure

Set up a clean directory structure for your KSA project:

```bash
# Create project directories
sudo mkdir -p /data/projects/ksa-grf17/images
sudo mkdir -p /data/projects/ksa-grf17/gcp
sudo mkdir -p /data/projects/ksa-grf17/output
sudo mkdir -p /data/projects/ksa-grf17/validation

# Set permissions
sudo chown -R $USER:$USER /data/projects/
```

## 1.9 Install QGIS (For Output Verification)

```bash
# Add QGIS repository
sudo apt install -y gnupg software-properties-common

# For Ubuntu 22.04/24.04
sudo apt install -y qgis qgis-plugin-grass
```

If you need the latest QGIS version:
```bash
# Add the official QGIS signing key
sudo mkdir -m755 -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/qgis-archive-keyring.gpg https://download.qgis.org/downloads/qgis-archive-keyring.gpg

# Add the QGIS repo (for Ubuntu 24.04 = noble)
sudo tee /etc/apt/sources.list.d/qgis.sources << EOF
Types: deb deb-src
URIs: https://qgis.org/ubuntu-ltr
Suites: noble
Architectures: amd64
Components: main
Signed-By: /etc/apt/keyrings/qgis-archive-keyring.gpg
EOF

sudo apt update
sudo apt install -y qgis qgis-plugin-grass
```

## 1.10 Install GDAL Tools (For Coordinate Verification)

GDAL provides command-line tools for inspecting and reprojecting geospatial data:

```bash
sudo apt install -y gdal-bin python3-gdal
```

Verify installation:
```bash
gdalinfo --version
# Should show something like: GDAL 3.x.x

# Test a PROJ transformation
echo "46.7 24.7" | cs2cs +proj=longlat +datum=WGS84 +to +proj=utm +zone=38 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs
```

---

# 4. PHASE 2 - Determine the Correct PROJ String

Based on the UTM zone from Phase 0, select the matching PROJ string. **Only the zone number changes** - everything else is identical.

### Zone 36N (EPSG:9356):
```
+proj=utm +zone=36 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs +type=crs
```

### Zone 37N (EPSG:9357):
```
+proj=utm +zone=37 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs +type=crs
```

### Zone 38N (EPSG:9358):
```
+proj=utm +zone=38 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs +type=crs
```

### Zone 39N (EPSG:9359):
```
+proj=utm +zone=39 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs +type=crs
```

### Zone 40N (EPSG:9360):
```
+proj=utm +zone=40 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs +type=crs
```

### PROJ String Breakdown

| Part | Meaning |
|------|---------|
| `+proj=utm` | Use UTM projection (flat grid) |
| `+zone=38` | UTM zone 38 (covers 42 E - 48 E) |
| `+ellps=GRS80` | Use GRS 1980 ellipsoid |
| `+towgs84=0,0,0,-8.393,0.749,-10.276,0` | 7 Helmert transformation parameters to WGS84 |
| `+units=m` | Coordinates in meters |
| `+no_defs` | Don't use any default parameters |
| `+type=crs` | This is a CRS definition |

---

# 5. PHASE 3 - Prepare the GCP File

## 3.1 Gather GCP Survey Data

You need coordinates from the Saudi survey team in this format:

| GCP Name | Easting (m) | Northing (m) | Elevation (m) |
|----------|-------------|--------------|----------------|
| GCP01 | 582637.273 | 2731489.203 | 612.042 |
| GCP02 | 582701.155 | 2731512.876 | 615.331 |
| GCP03 | 582580.492 | 2731445.667 | 609.718 |
| ... | ... | ... | ... |

**Critical questions to ask:**
- Are these coordinates already in KSA-GRF17?
- Are elevations ellipsoidal or orthometric (mean sea level)?
- Which UTM zone are they in?

## 3.2 Decide GCPs vs Checkpoints

| Category | Percentage | Purpose |
|----------|-----------|---------|
| GCPs | 70-80% of points | Used during processing |
| Checkpoints | 20-30% of points | Reserved for accuracy validation |

**Example with 10 measured points:**
- Points 1-7 = GCPs (used in processing)
- Points 8-10 = Checkpoints (for validation only)

**Checkpoint placement:** Spread throughout the project area, NOT clustered. Include at least one near center and others distributed around edges.

## 3.3 Create the gcp_list.txt File

Use a **plain text editor** (Notepad, VS Code, nano, vim - NOT Microsoft Word).

### File Format:
```
<PROJ_STRING>
<Easting> <Northing> <Elevation> <PixelX> <PixelY> <ImageFilename>
<Easting> <Northing> <Elevation> <PixelX> <PixelY> <ImageFilename>
...
```

### Example gcp_list.txt (Zone 38N):
```
+proj=utm +zone=38 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs
582637.273 2731489.203 612.042 1245 3456 DJI_0001.JPG
582637.273 2731489.203 612.042 2105 1893 DJI_0015.JPG
582637.273 2731489.203 612.042 987 2341 DJI_0022.JPG
582701.155 2731512.876 615.331 3012 1567 DJI_0003.JPG
582701.155 2731512.876 615.331 1876 2904 DJI_0016.JPG
582701.155 2731512.876 615.331 567 1234 DJI_0025.JPG
582580.492 2731445.667 609.718 2345 789 DJI_0005.JPG
582580.492 2731445.667 609.718 1567 3210 DJI_0018.JPG
582580.492 2731445.667 609.718 890 1567 DJI_0029.JPG
```

### Important Rules:
- Line 1 = PROJ string (NO coordinates on this line)
- Each GCP must appear in **at least 3 images** (one line per GCP-image pair)
- Values are **space-separated** (or tab-separated)
- Do NOT use "NaN" for elevation - use 0.0 instead
- File MUST be named `gcp_list.txt` for auto-detection
- Keep decimal precision reasonable (3-4 decimal places for meters)

## 3.4 How to Get Pixel Coordinates

### Method A - WebODM GCP Interface (RECOMMENDED)

1. Upload images to WebODM
2. Upload CSV with GCP coordinates (no pixel values needed yet)
3. The GCP Interface shows images on a map
4. Click each GCP location, then click "Tag"
5. Click the GCP target position in each photo (border turns green)
6. Use Shift + mouse wheel to zoom in
7. Mark checkpoints using the "Checkpoint" toggle
8. Export the completed `gcp_list.txt`

### Method B - GCP Editor Pro

1. Download from https://github.com/OpenDroneMap/GCPEditorPro
2. Load images and GCP coordinates
3. Visually tag GCPs on images
4. Export the file

### Method C - Manual (Last Resort)

1. Open each image in an image viewer
2. Find the GCP target in the photo
3. Note pixel coordinates (X from left edge, Y from top edge)
4. Type them into the text file manually

---

# 6. PHASE 4 - Configure and Run WebODM Task

## 4.1 Log Into WebODM

1. Open browser: `http://<server-IP>:8000`
2. Log in with your credentials
3. You should see the WebODM Dashboard

## 4.2 Create a New Project

1. Click **"+ Add Project"** (top right)
2. Name it descriptively: `KSA_SiteName_Zone38_2026`
3. Click **"Create Project"**

## 4.3 Upload Images + GCP File

1. Click **"Select Images and GCP"**
2. Select ALL drone images (JPG/TIFF files)
3. Also select the `gcp_list.txt` file
4. Click **"Open"**
5. You should see a flight path map with blue dots (camera positions)

## 4.4 Set the Coordinate Reference System

When WebODM asks for the CRS:

**Try first:** Type `EPSG:9358` (or your zone's EPSG code)

**If not recognized** (Next button stays grayed out): Paste the full PROJ string:
```
+proj=utm +zone=38 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs
```

## 4.5 Configure Task Options

Click **"Edit"** to access processing options:

| Option | Value | Purpose |
|--------|-------|---------|
| `dsm` | Enabled | Digital Surface Model |
| `dtm` | Enabled (if needed) | Digital Terrain Model |
| `orthophoto-resolution` | e.g., 2 (cm/px) | Output resolution |
| `auto-boundary` | Enabled | Clips output to survey area |
| `crs` | EPSG:9358 or PROJ string | Forces output CRS |

## 4.6 Start Processing

1. Click **"Review"**
2. Click **"Start Processing"**
3. Wait for processing to complete

### Processing Stages:
1. Load Dataset
2. Running OpenSfM (structure from motion)
3. Running Dense Pointcloud
4. Running Meshing
5. Running Texturing
6. Running Georeferencing
7. Running DEM
8. Running Orthophoto
9. Completed

## 4.7 Download Outputs

After processing completes, you can download:
- Orthophoto (GeoTIFF)
- DSM (GeoTIFF)
- Point Cloud (LAS/LAZ)
- 3D Model (OBJ)
- Processing Report

---

# 7. PHASE 5 - Validate the Output

## 5.1 Checkpoint Comparison (Primary Validation)

Using your reserved checkpoint coordinates:

1. Open the orthophoto in WebODM's map viewer (or QGIS)
2. Navigate to each checkpoint location
3. Read the coordinates from the output
4. Compare against known KSA-GRF17 checkpoint values

### Validation Table Template:

| Checkpoint | Known Easting | Output Easting | Delta-E (m) | Known Northing | Output Northing | Delta-N (m) | Known Elev | Output Elev | Delta-Z (m) |
|------------|--------------|----------------|-------------|----------------|-----------------|-------------|------------|-------------|-------------|
| CP01 | | | | | | | | | |
| CP02 | | | | | | | | | |
| CP03 | | | | | | | | | |

### Calculate RMSE:
```
Horizontal RMSE = sqrt( (sum of (Delta-E^2 + Delta-N^2)) / N )
Vertical RMSE = sqrt( (sum of Delta-Z^2) / N )
```

### Acceptable Accuracy:
| Metric | Excellent | Good | Investigate |
|--------|-----------|------|-------------|
| Horizontal RMSE | < 5 cm | 5-10 cm | > 10 cm |
| Vertical RMSE | < 10 cm | 10-15 cm | > 15 cm |

If errors are in **meters**, something is wrong with the CRS or GCP file.

## 5.2 Cross-Validate with GASGI GRF-TT

1. Go to https://gds.geoportal.sa/grf17
2. Pick sample points from your WebODM output
3. Enter them into the GRF-TT tool
4. Transform to another known reference frame
5. Verify consistency

The GRF-TT supports:
- Single point mode
- MultiPoints mode
- Geographic and UTM projected coordinates
- Ellipsoidal to orthometric height conversion

## 5.3 Command-Line Verification with GDAL

```bash
# Check the CRS of the output orthophoto
gdalinfo /path/to/odm_orthophoto/odm_orthophoto.tif | head -30

# Look for the "Coordinate System is:" line
# It should reference GRS 1980 and UTM zone 38N

# Get a specific pixel's coordinate
gdallocationinfo -wgs84 /path/to/odm_orthophoto/odm_orthophoto.tif <lon> <lat>

# Reproject to verify (output to different CRS for comparison)
gdalwarp -s_srs "+proj=utm +zone=38 +ellps=GRS80 +towgs84=0,0,0,-8.393,0.749,-10.276,0 +units=m +no_defs" \
         -t_srs EPSG:4326 \
         input.tif output_wgs84.tif
```

---

# 8. PHASE 6 - Handle Vertical Datum (If Required)

By default, WebODM outputs **ellipsoidal heights** (height above GRS80 ellipsoid). If orthometric heights (KSA-VRF14) are needed:

## Option A - Pre-processing Conversion
- Before creating the GCP file, convert GCP elevations from orthometric to ellipsoidal
- Add the geoid undulation value to each elevation
- Use GASGI GRF-TT tool for this

## Option B - Post-processing Conversion
- Process with ellipsoidal heights
- Convert final output using:
  - GASGI GRF-TT tool (individual points)
  - GDAL with Saudi geoid model (entire rasters)

**Key question:** Which height system did the surveyor use for the GCP elevations?

---

# 9. PHASE 7 - CLI Processing (Alternative to WebODM GUI)

If you need to process via command line instead of the web interface:

## 7.1 Prepare the Directory Structure

```bash
# Create project structure
mkdir -p /data/projects/ksa-site/images

# Copy drone images
cp /path/to/drone/images/*.JPG /data/projects/ksa-site/images/

# Copy GCP file INTO the images directory (important!)
cp /path/to/gcp_list.txt /data/projects/ksa-site/images/gcp_list.txt
```

**Important:** The `gcp_list.txt` must be placed inside the `images/` directory for auto-detection in CLI mode.

## 7.2 Basic Processing Command

```bash
sudo docker run -ti --rm \
  -v /data/projects/:/datasets \
  opendronemap/odm \
  --project-path /datasets ksa-site \
  --dsm \
  --auto-boundary
```

## 7.3 Processing with Explicit GCP File

```bash
sudo docker run -ti --rm \
  -v /data/projects/:/datasets \
  opendronemap/odm \
  --project-path /datasets ksa-site \
  --gcp /datasets/ksa-site/images/gcp_list.txt \
  --dsm \
  --dtm \
  --auto-boundary \
  --orthophoto-resolution 2
```

## 7.4 Full Production Command

```bash
sudo docker run -ti --rm \
  -v /data/projects/:/datasets \
  opendronemap/odm \
  --project-path /datasets ksa-site \
  --gcp /datasets/ksa-site/images/gcp_list.txt \
  --dsm \
  --dtm \
  --auto-boundary \
  --orthophoto-resolution 2 \
  --dem-resolution 2 \
  --3d-tiles \
  --min-num-features 8000 \
  --feature-quality high \
  --pc-quality high
```

## 7.5 Output Location

After processing, outputs will be at:
```
/data/projects/ksa-site/
  |-- images/              (your input images)
  |-- odm_orthophoto/      (orthophoto GeoTIFF)
  |-- odm_dem/             (DSM/DTM GeoTIFF)
  |-- odm_georeferencing/  (georeferenced point cloud)
  |-- odm_texturing/       (3D textured mesh)
  |-- odm_report/          (processing report)
  |-- opensfm/             (intermediate reconstruction data)
```

---

# 10. PHASE 8 - Verify Output in QGIS

## 8.1 Open the Orthophoto

1. Launch QGIS
2. Layer > Add Layer > Add Raster Layer
3. Browse to the orthophoto GeoTIFF
4. Click "Add"

## 8.2 Check the CRS

1. Right-click the layer > Properties
2. Go to "Information" tab
3. Look for "CRS" - it should show:
   - Name: something containing "UTM zone 38N" or similar
   - PROJ string containing `+towgs84=0,0,0,-8.393,0.749,-10.276,0`

## 8.3 Verify Coordinates

1. Move your mouse over a known GCP location
2. Read the coordinates from the status bar at the bottom
3. Compare with known KSA-GRF17 coordinates

## 8.4 Overlay with Reference Data

1. Load any existing Saudi base map data or known boundary shapefiles
2. Check visual alignment
3. Large misalignments indicate CRS problems

---

# 11. Troubleshooting Quick Reference

| Problem | Likely Cause | Solution |
|---------|-------------|----------|
| EPSG:9358 not recognized | Old PROJ library in WebODM | Use the full PROJ string instead |
| GCP file rejected | Wrong format, separators, or "NaN" in elevation | Check format matches Section 3.3 exactly. Use 0.0 not NaN |
| Output wrong by meters | Wrong transformation parameters or UTM zone | Verify zone matches project longitude |
| Output wrong by thousands of meters | GCPs in lat/lon instead of UTM | Convert GCPs to projected coordinates |
| Large vertical errors | Mixing ellipsoidal and orthometric heights | Confirm height type matches WebODM expectation |
| Processing fails at georeferencing | Not enough GCPs in images / wrong pixel coords | Each GCP needs 3+ images minimum |
| Checkpoint RMSE is large | Too few GCPs or poor distribution | Add more GCPs, redistribute checkpoints |
| Can't access WebODM | Server down or firewall | Check ports 8000, 80, 443, 22 are open |
| Docker out of disk space | Default Docker uses root filesystem | Move Docker storage to larger volume (Section 1.4) |
| Processing killed (OOM) | Not enough RAM | Add RAM or reduce `--pc-quality` and `--feature-quality` |
| `webodm.sh start` fails | Docker not running | `sudo systemctl start docker` then retry |
| Images not displaying on map | Missing EXIF GPS data | Check image metadata with `exiftool` |

---

# 12. Summary Workflow Diagram

```
PHASE 0: Prerequisites
  [ ] WebODM running on server
  [ ] Know project longitude -> UTM zone
  [ ] Have GCP survey data in KSA-GRF17
  [ ] Have drone images with EXIF GPS
  [ ] Know height type requirement
        |
        v
PHASE 1: Server Setup (if from scratch)
  [ ] Install Docker
  [ ] Install WebODM
  [ ] Configure storage
  [ ] Verify PROJ support
  [ ] Install QGIS + GDAL
        |
        v
PHASE 2: Select PROJ String
  [ ] Pick correct UTM zone string
        |
        v
PHASE 3: Prepare GCP File
  [ ] Separate: GCPs (70%) + Checkpoints (30%)
  [ ] Create gcp_list.txt with PROJ header
  [ ] Tag GCPs in images (pixel coordinates)
  [ ] Each GCP in at least 3-5 images
        |
        v
PHASE 4: Run WebODM Processing
  [ ] Create project, upload images + GCP file
  [ ] Set CRS to EPSG:9358 or PROJ string
  [ ] Enable DSM, orthophoto, auto-boundary
  [ ] Start processing
        |
        v
PHASE 5: Validate Output
  [ ] Compare checkpoints (calculate RMSE)
  [ ] Cross-check with GASGI GRF-TT tool
  [ ] Verify CRS with gdalinfo
        |
        v
PHASE 6: Vertical Datum (if needed)
  [ ] Convert heights to KSA-VRF14
        |
        v
PHASE 7: CLI Alternative (if needed)
  [ ] Process via Docker command line
        |
        v
PHASE 8: Final Verification in QGIS
  [ ] Visual inspection + CRS check
        |
        v
    DELIVERABLES READY
```

---

# 13. Glossary

| Term | What It Means |
|------|---------------|
| KSA-GRF17 | Saudi Arabia's national coordinate system (2017) |
| ITRF2014 | International reference frame KSA-GRF17 is based on |
| GRS 1980 | The ellipsoid (mathematical Earth shape) used |
| WGS84 | The GPS coordinate system (what drones record) |
| UTM | Universal Transverse Mercator - a flat-grid projection divided into zones |
| EPSG | A registry of coordinate system codes |
| PROJ | Open-source library that does coordinate transformations |
| GCP | Ground Control Point - surveyed point to anchor drone maps |
| Checkpoint | A GCP reserved for accuracy verification (not used in processing) |
| Helmert transform | A 7-parameter formula to convert between coordinate systems |
| KSA-VRF14 | Saudi vertical datum (heights above mean sea level) |
| GASGI / GEOSA | Saudi government agencies managing geodetic infrastructure |
| Orthophoto | A geometrically corrected aerial photograph |
| DSM | Digital Surface Model (3D elevation including buildings/trees) |
| DTM | Digital Terrain Model (3D elevation of bare ground) |
| RMSE | Root Mean Square Error (accuracy metric) |
| EXIF | Metadata embedded in image files (includes GPS position) |
| GDAL | Geospatial Data Abstraction Library (tools for geospatial data) |
| Docker | Container platform that packages software with all dependencies |
| OpenSfM | Structure from Motion library (reconstructs 3D from photos) |
| GeoTIFF | TIFF image with embedded georeferencing information |
| Ellipsoidal height | Height above the mathematical ellipsoid surface |
| Orthometric height | Height above mean sea level (geoid) |
| Geoid undulation | Difference between ellipsoid and geoid surfaces |
| Photogrammetry | Science of making measurements from photographs |

---

# 14. Key Resources & Bookmarks

| Resource | URL |
|----------|-----|
| KSA-GRF17 / UTM Zone 38N | https://epsg.io/9358 |
| KSA-GRF17 -> WGS84 transform | https://epsg.io/9383 |
| All KSA-GRF17 EPSG codes | https://epsg.io/9333 |
| GASGI Online Transformation Tool | https://gds.geoportal.sa/grf17 |
| Saudi NSRS Implementation Guide | https://www.geoportal.sa/pdf/SANSRS_Implementation_Guidelines_V_2_0.pdf |
| GEOSA Geodetic Tools | https://www.geosa.gov.sa/En/Products/Geodesy/Pages/GeodeticTools.aspx |
| ODM GCP Documentation | https://docs.opendronemap.org/gcp/ |
| ODM Installation Guide | https://docs.opendronemap.org/installation/ |
| ODM CLI Arguments | https://docs.opendronemap.org/arguments/ |
| WebODM GCP Guide | https://docs.webodm.net/how-to/ground-control-points/ |
| WebODM CRS Guide | https://docs.webodm.net/how-to/use-coordinate-systems/ |
| Docker Install (Ubuntu) | https://docs.docker.com/engine/install/ubuntu/ |
| ODM Community Forum | https://community.opendronemap.org/ |
| GCP Editor Pro | https://github.com/OpenDroneMap/GCPEditorPro |

---

*End of Document*
