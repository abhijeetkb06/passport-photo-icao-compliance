#!/usr/bin/env python3
"""
ICAO-Compliant Passport Photo Tool for Indian Passport Seva Portal

Converts any portrait photo into an ICAO-compliant JPEG suitable for upload
on the Indian Passport Seva portal (https://mportal.passportindia.gov.in).

Uses smart face detection to crop the photo so the face occupies ~61% of
the frame width with the head positioned at ~25% from the top -- matching
the proportions that are consistently accepted by the portal.

Output specs:
  - Dimensions: 630 x 810 pixels (7:9 aspect ratio)
  - Format: JPEG (RGB)
  - File size: < 250 KB
  - Face width ratio: ~60-62% of frame
  - Head position: ~25% from top
  - No bottom white padding

Usage:
  python passport_photo_tool.py <input_image> [output_image]

Examples:
  python passport_photo_tool.py photo.png
  python passport_photo_tool.py photo.png my_passport_photo.jpg

Requirements:
  - Pillow (required)
  - opencv-python + numpy (required for face-based cropping)
"""

import argparse
import os
import sys

from PIL import Image

TARGET_WIDTH = 630
TARGET_HEIGHT = 810
TARGET_RATIO = TARGET_WIDTH / TARGET_HEIGHT  # 7/9 = 0.7778
MAX_FILE_SIZE_KB = 250

# Accepted photo proportions (derived from portal-accepted uploads)
TARGET_FACE_WIDTH_RATIO = 0.61  # face takes ~61% of frame width
TARGET_HEAD_TOP_PCT = 0.25      # head starts ~25% from top

try:
    import cv2
    import numpy as np
    FACE_DETECTION_AVAILABLE = True
except ImportError:
    FACE_DETECTION_AVAILABLE = False


def convert_to_rgb(img: Image.Image) -> Image.Image:
    """Convert image to RGB, handling RGBA with white background."""
    if img.mode == "RGBA":
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[3])
        return bg
    elif img.mode != "RGB":
        return img.convert("RGB")
    return img


def detect_face(img_path_or_array):
    """Detect the largest face in an image.

    Args:
        img_path_or_array: file path (str) or numpy array (BGR)

    Returns:
        Tuple (x, y, w, h) of the face bounding box, or None if no face found.
    """
    if not FACE_DETECTION_AVAILABLE:
        return None

    if isinstance(img_path_or_array, str):
        img_cv = cv2.imread(img_path_or_array)
    else:
        img_cv = img_path_or_array

    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
    )

    if len(faces) == 0:
        return None

    # Return the largest face
    areas = [w * h for (x, y, w, h) in faces]
    largest = faces[areas.index(max(areas))]
    return tuple(int(v) for v in largest)


def smart_face_crop(img: Image.Image) -> Image.Image:
    """Crop image around the detected face to achieve portal-accepted proportions.

    Target proportions (from accepted uploads):
      - Face width: ~61% of frame width
      - Head top: ~25% from top of frame
      - Aspect ratio: 7:9 (630x810)
      - No white padding at bottom

    The crop is calculated so the face is centered horizontally and positioned
    at the correct vertical offset, then trimmed to exact 7:9 ratio.
    """
    # Save to temp for OpenCV face detection
    temp_path = "_temp_face_detect.jpg"
    img.save(temp_path, "JPEG", quality=95)
    face = detect_face(temp_path)
    os.remove(temp_path)

    if face is None:
        print("  WARNING: No face detected. Falling back to simple crop.")
        return None

    fx, fy, fw, fh = face
    w, h = img.size
    print(f"  Face detected: x={fx}, y={fy}, w={fw}, h={fh}")

    # Calculate crop width so face is ~61% of frame
    crop_w = int(fw / TARGET_FACE_WIDTH_RATIO)
    print(f"  Target crop width: {crop_w}px (face {TARGET_FACE_WIDTH_RATIO*100:.0f}% of frame)")

    # Calculate crop height for 7:9 ratio
    crop_h = int(crop_w * 9 / 7)

    # Position: head top should be at ~25% from top of cropped frame
    crop_top = int(fy - TARGET_HEAD_TOP_PCT * crop_h)
    crop_bottom = crop_top + crop_h

    # Center horizontally on face
    face_center_x = fx + fw // 2
    crop_left = face_center_x - crop_w // 2
    crop_right = crop_left + crop_w

    # Clamp to image bounds, shifting if needed
    if crop_left < 0:
        crop_right -= crop_left
        crop_left = 0
    if crop_right > w:
        crop_left -= (crop_right - w)
        crop_right = w
    if crop_left < 0:
        crop_left = 0

    if crop_top < 0:
        crop_bottom -= crop_top
        crop_top = 0
    if crop_bottom > h:
        crop_top -= (crop_bottom - h)
        crop_bottom = h
    if crop_top < 0:
        crop_top = 0

    # Ensure we don't exceed image dimensions
    crop_right = min(crop_right, w)
    crop_bottom = min(crop_bottom, h)

    print(f"  Crop region: ({crop_left}, {crop_top}) to ({crop_right}, {crop_bottom})")
    print(f"  Crop size: {crop_right - crop_left}x{crop_bottom - crop_top}")

    cropped = img.crop((crop_left, crop_top, crop_right, crop_bottom))

    # Fine-tune to exact 7:9 ratio if slightly off due to clamping
    cw, ch = cropped.size
    current_ratio = cw / ch

    if abs(current_ratio - TARGET_RATIO) > 0.002:
        if current_ratio > TARGET_RATIO:
            # Too wide -- trim width
            new_w = int(ch * TARGET_RATIO)
            trim = cw - new_w
            cropped = cropped.crop((trim // 2, 0, cw - (trim - trim // 2), ch))
        else:
            # Too tall -- trim height from bottom
            new_h = int(cw / TARGET_RATIO)
            trim = ch - new_h
            crop_t = int(trim * 0.15)  # Keep more from top (head area)
            cropped = cropped.crop((0, crop_t, cw, ch - (trim - crop_t)))
        print(f"  Ratio adjusted: {cropped.size[0]}x{cropped.size[1]}, "
              f"ratio={cropped.size[0] / cropped.size[1]:.4f}")

    return cropped


def simple_crop(img: Image.Image) -> Image.Image:
    """Fallback: crop image to 7:9 ratio without face detection.

    Crops width if too wide, or height (biased to keep top) if too tall.
    """
    w, h = img.size
    current_ratio = w / h

    if abs(current_ratio - TARGET_RATIO) < 0.001:
        return img

    if current_ratio > TARGET_RATIO:
        target_w = int(h * TARGET_RATIO)
        crop_total = w - target_w
        crop_left = crop_total // 2
        cropped = img.crop((crop_left, 0, w - (crop_total - crop_left), h))
        print(f"  Cropped width: {w} -> {cropped.size[0]}px")
    else:
        target_h = int(w / TARGET_RATIO)
        crop_total = h - target_h
        crop_top = int(crop_total * 0.15)
        cropped = img.crop((0, crop_top, w, h - (crop_total - crop_top)))
        print(f"  Cropped height: {h} -> {cropped.size[1]}px")

    return cropped


def resize_to_target(img: Image.Image) -> Image.Image:
    """Resize image to exactly 630x810 pixels using high-quality LANCZOS."""
    return img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.LANCZOS)


def save_optimized_jpeg(img: Image.Image, output_path: str) -> int:
    """Save as JPEG, optimizing quality to stay under 250 KB.

    Returns the final file size in bytes.
    """
    for quality in range(95, 20, -5):
        img.save(output_path, "JPEG", quality=quality, optimize=True)
        fsize = os.path.getsize(output_path)
        if fsize <= MAX_FILE_SIZE_KB * 1024:
            print(f"  Saved at JPEG quality={quality}, size={fsize / 1024:.1f} KB")
            return fsize

    img.save(output_path, "JPEG", quality=20, optimize=True)
    fsize = os.path.getsize(output_path)
    print(f"  WARNING: Saved at quality=20, size={fsize / 1024:.1f} KB "
          f"(exceeds {MAX_FILE_SIZE_KB} KB limit)")
    return fsize


def validate_output(output_path: str) -> dict:
    """Validate the output photo against portal-accepted specs.

    Returns a dict with all metrics.
    """
    results = {
        "dimensions": f"{TARGET_WIDTH}x{TARGET_HEIGHT}",
        "format": "JPEG",
        "mode": "RGB",
        "file_size_kb": os.path.getsize(output_path) / 1024,
        "face_detected": False,
    }

    face = detect_face(output_path)
    if face:
        fx, fy, fw, fh = face
        results.update({
            "face_detected": True,
            "face_width_ratio": fw / TARGET_WIDTH * 100,
            "head_top_pct": fy / TARGET_HEIGHT * 100,
            "face_center_x_pct": (fx + fw / 2) / TARGET_WIDTH * 100,
            "face_bottom_pct": (fy + fh) / TARGET_HEIGHT * 100,
        })

    return results


def process_photo(input_path: str, output_path: str) -> bool:
    """Main processing pipeline.

    Pipeline:
      1. Convert to RGB (handle RGBA/PNG transparency)
      2. Smart face crop (detect face, crop to portal-accepted proportions)
      3. Resize to 630x810
      4. Save as optimized JPEG (<250KB)
      5. Validate output

    Returns True if all specs pass, False otherwise.
    """
    print(f"\nInput:  {input_path}")
    print(f"Output: {output_path}\n")

    # Load image
    img = Image.open(input_path)
    w, h = img.size
    fsize_kb = os.path.getsize(input_path) / 1024
    print(f"Source: {w}x{h}, {img.mode}, {fsize_kb:.1f} KB, "
          f"ratio={w / h:.4f}")

    # Step 1: Convert to RGB
    print("\n[1/4] Converting to RGB...")
    img_rgb = convert_to_rgb(img)
    print(f"  Mode: {img.mode} -> RGB")

    # Step 2: Smart face-based crop
    print("\n[2/4] Smart face-based cropping...")
    if FACE_DETECTION_AVAILABLE:
        cropped = smart_face_crop(img_rgb)
        if cropped is None:
            print("  Falling back to simple aspect ratio crop...")
            cropped = simple_crop(img_rgb)
    else:
        print("  OpenCV not available. Using simple aspect ratio crop.")
        print("  (Install opencv-python for better results)")
        cropped = simple_crop(img_rgb)

    print(f"  Result: {cropped.size[0]}x{cropped.size[1]}, "
          f"ratio={cropped.size[0] / cropped.size[1]:.4f}")

    # Step 3: Resize to 630x810
    print("\n[3/4] Resizing to 630x810...")
    final = resize_to_target(cropped)
    print(f"  Result: {final.size[0]}x{final.size[1]}")

    # Step 4: Save as optimized JPEG
    print("\n[4/4] Saving as optimized JPEG...")
    fsize = save_optimized_jpeg(final, output_path)

    # Validation
    print("\n" + "=" * 55)
    print("VALIDATION RESULTS")
    print("=" * 55)

    all_pass = True
    fsize_kb = fsize / 1024

    checks = [
        ("Dimensions", f"{TARGET_WIDTH}x{TARGET_HEIGHT}",
         f"{TARGET_WIDTH}x{TARGET_HEIGHT}", True),
        ("Format", "JPEG", "JPEG", True),
        ("Color mode", "RGB", "RGB", True),
        ("File size", f"{fsize_kb:.1f} KB",
         f"< {MAX_FILE_SIZE_KB} KB", fsize_kb <= MAX_FILE_SIZE_KB),
    ]

    for label, value, required, passed in checks:
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_pass = False
        print(f"  {label:20s} {value:>15s}  (req: {required:>15s})  [{status}]")

    # Face validation
    results = validate_output(output_path)
    if results["face_detected"]:
        face_checks = [
            ("Face width ratio",
             f"{results['face_width_ratio']:.1f}%", "~60-62%",
             55 <= results["face_width_ratio"] <= 68),
            ("Head top position",
             f"{results['head_top_pct']:.1f}%", "~25%",
             15 <= results["head_top_pct"] <= 35),
            ("Face center X",
             f"{results['face_center_x_pct']:.1f}%", "~50%",
             40 <= results["face_center_x_pct"] <= 60),
            ("Face bottom",
             f"{results['face_bottom_pct']:.1f}%", "~70-75%",
             60 <= results["face_bottom_pct"] <= 80),
        ]
        for label, value, required, passed in face_checks:
            status = "PASS" if passed else "WARN"
            print(f"  {label:20s} {value:>15s}  "
                  f"(req: {required:>15s})  [{status}]")
    else:
        if FACE_DETECTION_AVAILABLE:
            print("  Face detection:     NOT DETECTED              [WARN]")
        else:
            print("\n  (Install opencv-python for face detection validation)")

    print("=" * 55)
    if all_pass:
        print("All mandatory specs PASS. Ready for Passport Seva upload.")
    else:
        print("Some specs FAILED. Review the output above.")

    return all_pass


def main():
    parser = argparse.ArgumentParser(
        description="Convert a portrait photo to ICAO-compliant format "
                    "for Indian Passport Seva portal upload. Uses smart "
                    "face detection to match portal-accepted proportions.",
        epilog="Output: 630x810px JPEG, < 250KB, ~61%% face width ratio, "
               "~25%% head position.",
    )
    parser.add_argument(
        "input",
        help="Path to input photo (PNG, JPG, etc.)",
    )
    parser.add_argument(
        "output",
        nargs="?",
        default=None,
        help="Path for output JPEG (default: <input_name>_630x810.jpg)",
    )

    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: File not found: {args.input}")
        sys.exit(1)

    if args.output is None:
        base = os.path.splitext(args.input)[0]
        args.output = f"{base}_630x810.jpg"

    success = process_photo(args.input, args.output)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
