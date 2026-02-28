# KSA-GRF17 Auto Plugin — Installation & Usage Guide

**Version:** 1.0.0
**Date:** February 2026
**Author:** CSDILA (University of Melbourne)
**For:** KSA Geospatial Team

---

## What This Plugin Does

The **KSA-GRF17 Auto** plugin makes WebODM automatically use the correct
Saudi Arabia coordinate system (KSA-GRF17) when processing drone images.

**Before this plugin:** You had to manually find your UTM zone, look up the
PROJ string, and paste it into the task options every time you created a task.

**After this plugin:** You just upload your drone images. The plugin reads the
GPS location from the images, detects which UTM zone you are in (36N–40N),
and sets the correct KSA-GRF17 coordinate system automatically. No manual
configuration needed.

---

## What You Will Need

- A working WebODM installation (Docker-based, version 2.0.0 or later)
- SSH or terminal access to the server running WebODM
- The plugin ZIP file: `ksa_grf17_auto.zip`
- Admin access to WebODM

---

## Testing on Your Windows Computer First (Optional)

If you want to test the plugin locally on your Windows PC before deploying
to the production server, follow this section. If you already have WebODM
running on a Linux server, skip to **Step 1**.

### A. Install Docker Desktop

1. Download Docker Desktop from https://www.docker.com/products/docker-desktop/
2. Run the installer and follow the prompts
3. Restart your computer when asked
4. Open Docker Desktop and wait for it to show **"Docker is running"**

> **System Requirements:**
> - Windows 10/11 (64-bit, Pro/Enterprise/Education recommended)
> - At least 8 GB RAM (16 GB recommended for drone processing)
> - At least 20 GB free disk space
> - Hardware virtualization must be enabled in BIOS (usually called VT-x or AMD-V)

> **Note:** If you see a message about WSL 2, follow Docker's instructions
> to install the WSL 2 Linux kernel update.

### B. Install Git for Windows

1. Download Git from https://git-scm.com/download/win
2. Run the installer — use default settings
3. This gives you **Git Bash**, a terminal that supports Linux-style commands

### C. Install WebODM

1. Open **Git Bash** (search for it in the Start menu)
2. Choose a folder for WebODM and clone the repository:
   ```bash
   cd /c/Users/YourUsername/
   git clone --depth 1 https://github.com/OpenDroneMap/WebODM.git
   cd WebODM
   ```
3. Start WebODM:
   ```bash
   ./webodm.sh start
   ```
4. The first time, Docker will download about 3–5 GB of images. This may
   take 10–30 minutes depending on your internet speed.
5. When you see the message:
   ```
   Congratulations! └@(·◡·)@┐
   Open a web browser and navigate to http://localhost:8000
   ```
   WebODM is ready.

6. Open your browser and go to **http://localhost:8000**
7. Create an admin account (you'll be prompted on first visit)

### D. Install the Plugin on Windows

Open **Git Bash** (or any terminal) and run these commands.

**Extract the ZIP file:**
```bash
cd /c/Users/YourUsername/
# If you don't have unzip, use Python:
python -c "import zipfile; zipfile.ZipFile('ksa_grf17_auto.zip').extractall()"
```

**Copy to both containers:**
```bash
docker cp ksa_grf17_auto webapp:/webodm/coreplugins/ksa_grf17_auto
docker cp ksa_grf17_auto worker:/webodm/coreplugins/ksa_grf17_auto
```

**Restart WebODM:**
```bash
docker restart webapp worker
```

**Verify it loaded (wait 30 seconds first):**
```bash
docker logs webapp 2>&1 | grep ksa_grf17_auto
```

You should see: `INFO Registered [coreplugins.ksa_grf17_auto.plugin]`

### E. Test with Sample Images

Upload any set of drone images (at least 5 images with GPS data) through
the WebODM interface at http://localhost:8000. If the images are from
Saudi Arabia, the plugin will automatically detect the zone and inject
the KSA-GRF17 coordinate system.

### F. Windows-Specific Notes

- **Terminal:** Always use **Git Bash** or **PowerShell** for Docker
  commands. The old Windows Command Prompt (cmd.exe) may not work correctly.
- **File paths:** When using `docker cp`, use forward slashes (`/`) not
  backslashes (`\`). Example: `C:/Users/YourName/ksa_grf17_auto`
- **Performance:** Drone image processing is CPU-intensive. On a laptop,
  a 29-image dataset takes about 7–10 minutes. On a desktop with a good
  CPU, it can be faster.
- **Stopping WebODM:** To shut down WebODM and free system resources:
  ```bash
  cd /c/Users/YourUsername/WebODM
  ./webodm.sh stop
  ```
- **Starting WebODM again:** Next time, just run:
  ```bash
  cd /c/Users/YourUsername/WebODM
  ./webodm.sh start
  ```
  It will start much faster since the Docker images are already downloaded.

> **Important:** After installing the plugin on your Windows test setup
> and confirming it works, follow the Linux server instructions below
> to deploy it to your production server.

---

# Production Server Installation (Linux)

The following steps are for installing the plugin on your production
WebODM server running on Linux.

---

## Step 1: Transfer the ZIP File to Your Server

Copy the `ksa_grf17_auto.zip` file to your WebODM server. You can use any
method you prefer:

**Option A — Using SCP (from your local machine):**
```bash
scp ksa_grf17_auto.zip your-user@your-server-ip:/home/your-user/
```

**Option B — Using a USB drive or file manager:**
Just copy the file to any folder on the server.

---

## Step 2: Extract the ZIP File

Connect to your server (SSH or open a terminal) and extract the ZIP:

```bash
cd /home/your-user/
unzip ksa_grf17_auto.zip
```

This will create a folder called `ksa_grf17_auto/` containing the plugin files.

Verify the contents:
```bash
ls ksa_grf17_auto/
```

You should see:
```
__init__.py   ksa_grf17.py   manifest.json   plugin.py
public/       requirements.txt   signals.py   templates/
```

---

## Step 3: Copy the Plugin Into WebODM Containers

**IMPORTANT:** The plugin must be installed in **two** Docker containers:
`webapp` and `worker`. Both need the plugin for it to work correctly.

Run these two commands:

```bash
docker cp ksa_grf17_auto webapp:/webodm/coreplugins/ksa_grf17_auto
```

```bash
docker cp ksa_grf17_auto worker:/webodm/coreplugins/ksa_grf17_auto
```

> **Note:** If your containers have different names, you can find them with:
> ```bash
> docker ps --format "{{.Names}}"
> ```
> Look for containers with "webapp" and "worker" in their names.

---

## Step 4: Restart WebODM

Restart both containers so WebODM discovers the new plugin:

```bash
docker restart webapp worker
```

Wait about 30 seconds for WebODM to fully restart.

---

## Step 5: Verify the Plugin Is Loaded

Check the webapp logs to confirm the plugin registered successfully:

```bash
docker logs webapp 2>&1 | grep ksa_grf17_auto
```

You should see a line like this:
```
INFO Registered [coreplugins.ksa_grf17_auto.plugin]
```

If you see `Failed to instantiate plugin`, go to the **Troubleshooting**
section at the end of this guide.

---

## Step 6: Enable the Plugin in WebODM

1. Open WebODM in your browser (e.g., `http://your-server:8000`)
2. Log in with an **admin** account
3. Go to **Administration** (top menu) > **Plugins**
4. Find **KSA-GRF17 Auto** in the list
5. Make sure the checkbox is **enabled** (checked)
6. Click **Save**

---

## How to Use the Plugin

### The Simple Way (Recommended)

**Just upload your drone images and click Start.** That's it.

1. Create a new project (or open an existing one)
2. Click **+ Add Task**
3. Upload your drone images
4. Click **Start Processing**

The plugin will automatically:
- Read the GPS location from your images
- Detect if the images are from Saudi Arabia
- Identify the correct UTM zone (36N, 37N, 38N, 39N, or 40N)
- Inject the KSA-GRF17 PROJ string into the processing options
- Enable DSM generation

You can verify this worked by checking the task details after processing
starts — the options will show the CRS has been set.

### Checking the Plugin Info Page

Click **KSA-GRF17** in the left sidebar menu to see:
- The 5 UTM zones and their EPSG codes
- The transformation parameters used
- How the automatic detection works

---

## KSA-GRF17 Zone Reference

| UTM Zone | EPSG Code | Coverage Area |
|----------|-----------|---------------|
| 36N | 9356 | Western border (30°–36° E) |
| 37N | 9357 | Jeddah, Mecca (36°–42° E) |
| 38N | 9358 | Riyadh, Medina (42°–48° E) |
| 39N | 9359 | Dammam, Dhahran (48°–54° E) |
| 40N | 9360 | Eastern border (54°–60° E) |

### Transformation Parameters (EPSG:9383)

```
Datum:     ITRF2014 at epoch 2017.0
Ellipsoid: GRS 1980
TOWGS84:   0, 0, 0, -8.393, 0.749, -10.276, 0
           (dX, dY, dZ, rX, rY, rZ, scale)
```

---

## How to Know It Worked

After your task finishes processing, check these things:

### 1. Check Task Options (Quick)
Open the task and look at the processing options. You should see:
- **crs**: A PROJ string containing `+towgs84=0,0,0,-8.393,0.749,-10.276,0`
- **dsm**: true

### 2. Check the Server Logs (Detailed)
Run this command on the server:
```bash
docker logs worker 2>&1 | grep "KSA-GRF17"
```

You should see messages like:
```
INFO KSA-GRF17: Auto-injected CRS for task <task-id> - Zone 38N (EPSG:9358), center: 24.7140, 46.6753
```

### 3. Verify in QGIS (Thorough)
1. Download the orthophoto from WebODM
2. Open it in QGIS
3. Check the CRS in the layer properties
4. The projection should be UTM zone 38N (or whichever zone your site is in)

---

## API Endpoints (For Advanced Users)

The plugin provides three REST API endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/plugins/ksa_grf17_auto/zones/` | GET | List all 5 KSA zones with EPSG and PROJ |
| `/api/plugins/ksa_grf17_auto/detect/{task_id}/` | GET | Detect UTM zone from a task's images |
| `/api/plugins/ksa_grf17_auto/preset/{zone}/` | GET | Get processing options for a specific zone |

Example using curl:
```bash
# Get auth token
TOKEN=$(curl -s -X POST http://localhost:8000/api/token-auth/ \
  -d "username=YOUR_USERNAME&password=YOUR_PASSWORD" | \
  python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")

# List all zones
curl -H "Authorization: JWT $TOKEN" \
  http://localhost:8000/api/plugins/ksa_grf17_auto/zones/

# Detect zone for a specific task
curl -H "Authorization: JWT $TOKEN" \
  http://localhost:8000/api/plugins/ksa_grf17_auto/detect/YOUR_TASK_ID/
```

---

## Updating the Plugin

If you receive a new version of the plugin:

1. Remove the old version from both containers:
   ```bash
   docker exec webapp rm -rf /webodm/coreplugins/ksa_grf17_auto
   docker exec worker rm -rf /webodm/coreplugins/ksa_grf17_auto
   ```

2. Extract the new ZIP and copy it in (repeat Steps 2–4 above)

3. Restart WebODM:
   ```bash
   docker restart webapp worker
   ```

---

## Troubleshooting

### Problem: "Failed to instantiate plugin"

**Cause:** The plugin directory name has hyphens instead of underscores.

**Fix:** Make sure the directory inside the container is named
`ksa_grf17_auto` (with underscores), not `ksa-grf17-auto` (with hyphens).

```bash
# Check the name
docker exec webapp ls /webodm/coreplugins/ | grep ksa

# If it shows ksa-grf17-auto, rename it:
docker exec webapp mv /webodm/coreplugins/ksa-grf17-auto /webodm/coreplugins/ksa_grf17_auto
docker exec worker mv /webodm/coreplugins/ksa-grf17-auto /webodm/coreplugins/ksa_grf17_auto
docker restart webapp worker
```

### Problem: Plugin is registered but CRS is not auto-injected

**Cause:** The plugin might only be installed in the webapp container, not
the worker container.

**Fix:** Make sure the plugin is in both containers:

```bash
# Check webapp
docker exec webapp ls /webodm/coreplugins/ksa_grf17_auto/

# Check worker
docker exec worker ls /webodm/coreplugins/ksa_grf17_auto/

# If missing from worker, copy it:
docker cp ksa_grf17_auto worker:/webodm/coreplugins/ksa_grf17_auto
docker restart worker
```

### Problem: Plugin not visible in Administration > Plugins

**Cause:** WebODM hasn't been restarted after copying the plugin.

**Fix:** Restart both containers:
```bash
docker restart webapp worker
```

### Problem: Images are from KSA but CRS was not injected

**Possible causes:**
1. The drone images don't have GPS data in EXIF tags
2. The GPS coordinates are outside KSA bounds (lat 16–33, lon 34–56)
3. Another CRS was already manually set on the task

**Check:**
```bash
docker logs worker 2>&1 | grep "KSA-GRF17"
```

Look for messages like:
- `Could not detect zone` → images have no GPS EXIF data
- `outside KSA bounds` → GPS is not in Saudi Arabia
- `already has CRS set` → CRS was manually configured before processing

### Problem: Plugin is lost after WebODM update

**Cause:** When WebODM Docker images are rebuilt or updated, the container
filesystem is reset. The plugin files are inside the container, not on a
persistent volume.

**Fix:** After any WebODM update, repeat Steps 3–4 (copy plugin and restart).

> **Tip:** Keep the `ksa_grf17_auto.zip` file on the server so you can
> quickly reinstall after updates.

---

## Security Notes

- This plugin runs entirely on your local server
- It makes **no external network calls**
- All coordinate calculations happen locally
- No data is sent to any external service
- The plugin is open source and fully auditable (~700 lines of Python + JS)

---

## Support

For questions or issues, contact the CSDILA team:
- Email: mazdak.gh1995@gmail.com
- University of Melbourne — Department of Infrastructure Engineering
