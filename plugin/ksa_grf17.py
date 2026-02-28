"""
KSA-GRF17 Geodetic Reference Frame configuration and utilities.

KSA-GRF17 (Kingdom of Saudi Arabia Geodetic Reference Frame 2017)
- Based on ITRF2014 at epoch 2017.0
- Ellipsoid: GRS 1980
- 7-Parameter Helmert Transformation to WGS84 (EPSG:9383):
  Translations: 0, 0, 0 (m)
  Rotations: -8.393, 0.749, -10.276 (milliarc-seconds)
  Scale: 0 (ppm)
"""

import os
import logging

logger = logging.getLogger('app.logger')

TOWGS84 = "0,0,0,-8.393,0.749,-10.276,0"

KSA_ZONES = {
    36: {
        "epsg": 9356,
        "proj": f"+proj=utm +zone=36 +ellps=GRS80 +towgs84={TOWGS84} +units=m +no_defs +type=crs",
        "label": "Zone 36N (30-36 E)",
        "lon_min": 30, "lon_max": 36,
    },
    37: {
        "epsg": 9357,
        "proj": f"+proj=utm +zone=37 +ellps=GRS80 +towgs84={TOWGS84} +units=m +no_defs +type=crs",
        "label": "Zone 37N (36-42 E) - Jeddah, Mecca",
        "lon_min": 36, "lon_max": 42,
    },
    38: {
        "epsg": 9358,
        "proj": f"+proj=utm +zone=38 +ellps=GRS80 +towgs84={TOWGS84} +units=m +no_defs +type=crs",
        "label": "Zone 38N (42-48 E) - Riyadh, Medina",
        "lon_min": 42, "lon_max": 48,
    },
    39: {
        "epsg": 9359,
        "proj": f"+proj=utm +zone=39 +ellps=GRS80 +towgs84={TOWGS84} +units=m +no_defs +type=crs",
        "label": "Zone 39N (48-54 E) - Dammam, Dhahran",
        "lon_min": 48, "lon_max": 54,
    },
    40: {
        "epsg": 9360,
        "proj": f"+proj=utm +zone=40 +ellps=GRS80 +towgs84={TOWGS84} +units=m +no_defs +type=crs",
        "label": "Zone 40N (54-60 E)",
        "lon_min": 54, "lon_max": 60,
    },
}

KSA_LAT_MIN = 16.0
KSA_LAT_MAX = 33.0
KSA_LON_MIN = 34.0
KSA_LON_MAX = 56.0


def lon_to_utm_zone(longitude):
    """Convert longitude to UTM zone number."""
    return int((longitude + 180) / 6) + 1


def is_in_ksa(lat, lon):
    """Check if coordinates fall within Saudi Arabia's approximate bounds."""
    return (KSA_LAT_MIN <= lat <= KSA_LAT_MAX and
            KSA_LON_MIN <= lon <= KSA_LON_MAX)


def get_zone_config(zone_number):
    """Get the KSA-GRF17 configuration for a given UTM zone."""
    return KSA_ZONES.get(zone_number)


def get_proj_string(zone_number):
    """Get the PROJ string for a given UTM zone."""
    config = get_zone_config(zone_number)
    if config:
        return config["proj"]
    return None


def extract_gps_from_exif(image_path):
    """
    Extract GPS latitude and longitude from a JPEG image's EXIF data.
    Returns (latitude, longitude) as floats, or (None, None) if not found.
    Uses exifread library with PIL fallback.
    """
    try:
        from app.plugins.functions import get_current_plugin
        with get_current_plugin().python_imports():
            import exifread
    except Exception:
        try:
            import exifread
        except ImportError:
            logger.warning("exifread not available, trying PIL fallback")
            return _extract_gps_pil(image_path)

    try:
        with open(image_path, 'rb') as f:
            tags = exifread.process_file(f, details=False)

        lat_tag = tags.get('GPS GPSLatitude')
        lat_ref = tags.get('GPS GPSLatitudeRef')
        lon_tag = tags.get('GPS GPSLongitude')
        lon_ref = tags.get('GPS GPSLongitudeRef')

        if not all([lat_tag, lat_ref, lon_tag, lon_ref]):
            return None, None

        lat = _dms_to_decimal(lat_tag.values)
        lon = _dms_to_decimal(lon_tag.values)

        if str(lat_ref) == 'S':
            lat = -lat
        if str(lon_ref) == 'W':
            lon = -lon

        return lat, lon

    except Exception as e:
        logger.warning(f"Failed to read EXIF from {image_path}: {e}")
        return None, None


def _extract_gps_pil(image_path):
    """Fallback GPS extraction using PIL (already available in WebODM)."""
    try:
        from PIL import Image
        from PIL.ExifTags import TAGS, GPSTAGS

        img = Image.open(image_path)
        exif_data = img._getexif()
        if not exif_data:
            return None, None

        gps_info = {}
        for tag_id, value in exif_data.items():
            tag = TAGS.get(tag_id)
            if tag == 'GPSInfo':
                for gps_tag_id, gps_value in value.items():
                    gps_tag = GPSTAGS.get(gps_tag_id)
                    gps_info[gps_tag] = gps_value

        if not gps_info:
            return None, None

        lat = _gps_to_decimal(
            gps_info.get('GPSLatitude'),
            gps_info.get('GPSLatitudeRef', 'N')
        )
        lon = _gps_to_decimal(
            gps_info.get('GPSLongitude'),
            gps_info.get('GPSLongitudeRef', 'E')
        )

        return lat, lon

    except Exception as e:
        logger.warning(f"PIL fallback failed for {image_path}: {e}")
        return None, None


def _dms_to_decimal(dms_values):
    """Convert exifread DMS Ratio values to decimal degrees."""
    d = float(dms_values[0].num) / float(dms_values[0].den)
    m = float(dms_values[1].num) / float(dms_values[1].den)
    s = float(dms_values[2].num) / float(dms_values[2].den)
    return d + (m / 60.0) + (s / 3600.0)


def _gps_to_decimal(dms_tuple, ref):
    """Convert PIL GPS DMS tuple to decimal degrees."""
    if not dms_tuple:
        return None
    d, m, s = [float(x) for x in dms_tuple]
    decimal = d + (m / 60.0) + (s / 3600.0)
    if ref in ('S', 'W'):
        decimal = -decimal
    return decimal


def detect_zone_from_images(image_dir, max_images=5):
    """
    Scan images in a directory and detect the UTM zone from GPS EXIF data.
    Returns dict with zone info or None if detection fails.
    """
    image_extensions = {'.jpg', '.jpeg', '.tif', '.tiff', '.png'}
    lats = []
    lons = []

    try:
        files = sorted(os.listdir(image_dir))
    except OSError as e:
        logger.error(f"Cannot list directory {image_dir}: {e}")
        return None

    count = 0
    for fname in files:
        if count >= max_images:
            break
        ext = os.path.splitext(fname)[1].lower()
        if ext not in image_extensions:
            continue

        lat, lon = extract_gps_from_exif(os.path.join(image_dir, fname))
        if lat is not None and lon is not None:
            lats.append(lat)
            lons.append(lon)
            count += 1

    if not lats:
        logger.warning(f"No GPS data found in images at {image_dir}")
        return None

    avg_lat = sum(lats) / len(lats)
    avg_lon = sum(lons) / len(lons)
    zone = lon_to_utm_zone(avg_lon)
    in_ksa = is_in_ksa(avg_lat, avg_lon)

    zone_config = get_zone_config(zone)
    if not zone_config:
        logger.warning(f"UTM zone {zone} not configured for KSA-GRF17")
        return {
            "zone": zone,
            "epsg": None,
            "proj": None,
            "label": f"Zone {zone}N (outside KSA range 36-40)",
            "avg_lat": avg_lat,
            "avg_lon": avg_lon,
            "in_ksa": False,
        }

    return {
        "zone": zone,
        "epsg": zone_config["epsg"],
        "proj": zone_config["proj"],
        "label": zone_config["label"],
        "avg_lat": avg_lat,
        "avg_lon": avg_lon,
        "in_ksa": in_ksa,
    }
