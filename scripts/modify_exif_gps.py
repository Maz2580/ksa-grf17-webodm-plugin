"""
Modify EXIF GPS coordinates in JPEG images to simulate KSA location.
Copies images to a new directory with modified GPS data pointing to Riyadh area.

Usage:
    python modify_exif_gps.py <input_dir> <output_dir> [lat] [lon]

    Default location: Riyadh (24.7136, 46.6753) -> UTM Zone 38N
"""

import os
import sys
import shutil

try:
    import piexif
    HAS_PIEXIF = True
except ImportError:
    HAS_PIEXIF = False
    print("Warning: piexif not installed. Install with: pip install piexif")
    print("Falling back to copy-only mode (no GPS modification)")


def decimal_to_dms_rational(decimal_degrees):
    """Convert decimal degrees to (degrees, minutes, seconds) as piexif rational tuples."""
    is_negative = decimal_degrees < 0
    decimal_degrees = abs(decimal_degrees)

    degrees = int(decimal_degrees)
    minutes_float = (decimal_degrees - degrees) * 60
    minutes = int(minutes_float)
    seconds = int((minutes_float - minutes) * 60 * 10000)

    return ((degrees, 1), (minutes, 1), (seconds, 10000)), is_negative


def set_gps_location(image_path, output_path, lat, lon, alt=600.0):
    """Set GPS coordinates in a JPEG image's EXIF data."""
    if not HAS_PIEXIF:
        shutil.copy2(image_path, output_path)
        return False

    try:
        exif_dict = piexif.load(image_path)
    except Exception:
        # If EXIF can't be loaded, create minimal EXIF
        exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}}

    lat_dms, lat_neg = decimal_to_dms_rational(lat)
    lon_dms, lon_neg = decimal_to_dms_rational(lon)

    gps_ifd = {
        piexif.GPSIFD.GPSVersionID: (2, 3, 0, 0),
        piexif.GPSIFD.GPSLatitudeRef: b'S' if lat_neg else b'N',
        piexif.GPSIFD.GPSLatitude: lat_dms,
        piexif.GPSIFD.GPSLongitudeRef: b'W' if lon_neg else b'E',
        piexif.GPSIFD.GPSLongitude: lon_dms,
        piexif.GPSIFD.GPSAltitudeRef: 0,
        piexif.GPSIFD.GPSAltitude: (int(alt * 100), 100),
    }

    exif_dict['GPS'] = gps_ifd

    try:
        exif_bytes = piexif.dump(exif_dict)
    except Exception as e:
        print(f"  Warning: Could not dump EXIF for {image_path}: {e}")
        # Try stripping problematic tags and retry
        for key in list(exif_dict.get("0th", {}).keys()):
            if key not in (piexif.ImageIFD.Make, piexif.ImageIFD.Model,
                           piexif.ImageIFD.Orientation):
                del exif_dict["0th"][key]
        exif_dict["Exif"] = {}
        exif_dict["1st"] = {}
        try:
            exif_bytes = piexif.dump(exif_dict)
        except Exception:
            shutil.copy2(image_path, output_path)
            return False

    from PIL import Image
    img = Image.open(image_path)
    img.save(output_path, exif=exif_bytes)
    return True


def main():
    if len(sys.argv) < 3:
        print("Usage: python modify_exif_gps.py <input_dir> <output_dir> [lat] [lon]")
        print("Default location: Riyadh (24.7136, 46.6753) -> UTM Zone 38N")
        print()
        print("Examples:")
        print("  python modify_exif_gps.py ./mygla/images ./ksa-simulated/images")
        print("  python modify_exif_gps.py ./mygla/images ./ksa-jeddah/images 21.4858 39.1925")
        sys.exit(1)

    input_dir = sys.argv[1]
    output_dir = sys.argv[2]
    base_lat = float(sys.argv[3]) if len(sys.argv) > 3 else 24.7136
    base_lon = float(sys.argv[4]) if len(sys.argv) > 4 else 46.6753

    if not os.path.isdir(input_dir):
        print(f"Error: Input directory does not exist: {input_dir}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    image_extensions = {'.jpg', '.jpeg'}
    count = 0
    success = 0

    for fname in sorted(os.listdir(input_dir)):
        ext = os.path.splitext(fname)[1].lower()
        if ext not in image_extensions:
            continue

        input_path = os.path.join(input_dir, fname)
        output_path = os.path.join(output_dir, fname)

        # Add small offsets to simulate a drone flight path grid
        offset_lat = (count % 5) * 0.0002  # ~22m spacing
        offset_lon = (count // 5) * 0.0003  # ~33m spacing

        lat = base_lat + offset_lat
        lon = base_lon + offset_lon

        ok = set_gps_location(input_path, output_path, lat, lon)
        status = "GPS SET" if ok else "COPY-ONLY"
        print(f"  [{status}] {fname} -> ({lat:.6f}, {lon:.6f})")
        count += 1
        if ok:
            success += 1

    # Calculate expected UTM zone
    expected_zone = int((base_lon + 180) / 6) + 1

    print(f"\nProcessed {count} images -> {output_dir}")
    print(f"GPS modified: {success}/{count}")
    print(f"Base location: ({base_lat}, {base_lon})")
    print(f"Expected UTM zone: {expected_zone}")


if __name__ == '__main__':
    main()
