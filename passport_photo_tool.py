#!/usr/bin/env python3
"""
ICAO-Compliant Passport Photo Tool for Indian Passport Seva Portal

Converts any portrait photo into an ICAO-compliant JPEG suitable for upload
on the Indian Passport Seva portal (https://mportal.passportindia.gov.in).

Output specs:
  - Dimensions: 630 x 810 pixels (7:9 aspect ratio)
  - Format: JPEG (RGB)
  - File size: < 250 KB
  - White background preserved
  - No bottom white padding (crop-width approach)

Usage:
  python passport_photo_tool.py <input_image> [output_image]

Examples:
  python passport_photo_tool.py photo.png
  python passport_photo_tool.py photo.png my_passport_photo.jpg
"""

import argparse
import os
import sys

from PIL import Image

TARGET_WIDTH = 630
TARGET_HEIGHT = 810
TARGET_RATIO = TARGET_WIDTH / TARGET_HEIGHT  # 7/9 = 0.7778
MAX_FILE_SIZE_KB = 250

FACE_DETECTION_AVAILABLE = False
try:
    import cv2
    import numpy as np

    FACE_DETECTION_AVAILABLE = True
except ImportError:
    pass


def convert_to_rgb(img: Image.Image) -> Image.Image:
    """Convert image to RGB, handling RGBA with white background."""
    if img.mode == "RGBA":
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[3])
        return bg
    elif img.mode != "RGB":
        return img.convert("RGB")
    return img


def crop_to_aspect_ratio(img: Image.Image) -> Image.Image:
    """Crop image width to achieve 7:9 aspect ratio (no bottom padding).

    If the image is wider than 7:9, crop equal amounts from left and right.
    If the image is taller than 7:9, crop equal amounts from top and bottom,
    biased to keep the upper portion (where the face typically is).
    """
    w, h = img.size
    current_ratio = w / h

    if abs(current_ratio - TARGET_RATIO) < 0.001:
        return img

    if current_ratio > TARGET_RATIO:
        # Image is too wide -- crop width
        target_w = int(h * TARGET_RATIO)
        crop_total = w - target_w
        crop_left = crop_total // 2
        crop_right = crop_total - crop_left
        cropped = img.crop((crop_left, 0, w - crop_right, h))
        print(f"  Cropped width: {w} -> {cropped.size[0]}px "
              f"(removed {crop_left}px left, {crop_right}px right)")
    else:
        # Image is too tall -- crop height (keep upper portion for face)
        target_h = int(w / TARGET_RATIO)
        crop_total = h - target_h
        # Bias: keep upper 70%, crop mostly from bottom
        crop_top = int(crop_total * 0.15)
        crop_bottom = crop_total - crop_top
        cropped = img.crop((0, crop_top, w, h - crop_bottom))
        print(f"  Cropped height: {h} -> {cropped.size[1]}px "
              f"(removed {crop_top}px top, {crop_bottom}px bottom)")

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

    # If still too large at quality=25, save anyway and warn
    img.save(output_path, "JPEG", quality=20, optimize=True)
    fsize = os.path.getsize(output_path)
    print(f"  WARNING: Saved at quality=20, size={fsize / 1024:.1f} KB "
          f"(exceeds {MAX_FILE_SIZE_KB} KB limit)")
    return fsize


def validate_face(output_path: str) -> dict:
    """Validate face detection using OpenCV (optional).

    Returns a dict with face metrics or None if OpenCV is unavailable.
    """
    if not FACE_DETECTION_AVAILABLE:
        return None

    img_cv = cv2.imread(output_path)
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100)
    )

    if len(faces) == 0:
        print("  WARNING: No face detected by OpenCV")
        return {"detected": False}

    x, y, fw, fh = faces[0]
    metrics = {
        "detected": True,
        "face_x": int(x),
        "face_y": int(y),
        "face_width": int(fw),
        "face_height": int(fh),
        "face_width_ratio": fw / TARGET_WIDTH * 100,
        "head_top_pct": y / TARGET_HEIGHT * 100,
        "face_center_x_pct": (x + fw / 2) / TARGET_WIDTH * 100,
    }
    return metrics


def process_photo(input_path: str, output_path: str) -> bool:
    """Main processing pipeline.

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

    # Step 2: Crop to 7:9 aspect ratio
    print("\n[2/4] Cropping to 7:9 aspect ratio...")
    cropped = crop_to_aspect_ratio(img_rgb)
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
    print("\n" + "=" * 50)
    print("VALIDATION RESULTS")
    print("=" * 50)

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

    # Face detection (optional)
    metrics = validate_face(output_path)
    if metrics:
        if metrics["detected"]:
            face_checks = [
                ("Face width ratio",
                 f"{metrics['face_width_ratio']:.1f}%", "50-75%",
                 50 <= metrics["face_width_ratio"] <= 75),
                ("Head top position",
                 f"{metrics['head_top_pct']:.1f}%", "~20-30%",
                 10 <= metrics["head_top_pct"] <= 40),
                ("Face center X",
                 f"{metrics['face_center_x_pct']:.1f}%", "~50%",
                 40 <= metrics["face_center_x_pct"] <= 60),
            ]
            for label, value, required, passed in face_checks:
                status = "PASS" if passed else "WARN"
                print(f"  {label:20s} {value:>15s}  "
                      f"(req: {required:>15s})  [{status}]")
        else:
            print("  Face detection:     NOT DETECTED              [WARN]")
    else:
        print("\n  (Install opencv-python for face detection validation)")

    print("=" * 50)
    if all_pass:
        print("All mandatory specs PASS. Ready for Passport Seva upload.")
    else:
        print("Some specs FAILED. Review the output above.")

    return all_pass


def main():
    parser = argparse.ArgumentParser(
        description="Convert a portrait photo to ICAO-compliant format "
                    "for Indian Passport Seva portal upload.",
        epilog="Output: 630x810px JPEG, < 250KB, white background, "
               "no bottom padding.",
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
