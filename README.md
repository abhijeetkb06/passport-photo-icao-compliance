# ICAO Passport Photo Compliance Tool

Convert any portrait photo into an ICAO-compliant JPEG for upload on the **Indian Passport Seva portal**.

## Output Specifications

| Spec | Value |
|------|-------|
| Dimensions | 630 x 810 pixels |
| Aspect Ratio | 7:9 |
| Format | JPEG (RGB) |
| Max File Size | 250 KB |
| Background | White preserved |
| Approach | Crop-width (no bottom white padding) |

## Requirements

- Python 3.8+
- Pillow (image processing)
- OpenCV + NumPy (optional, for face detection validation)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Basic usage (output: photo_630x810.jpg)
python passport_photo_tool.py photo.png

# Custom output path
python passport_photo_tool.py photo.png output.jpg
```

## How It Works

1. **RGB Conversion** -- Handles RGBA (PNG with transparency) by compositing onto white background
2. **Aspect Ratio Crop** -- Crops width (not height) to achieve 7:9 ratio, keeping the face centered. No white padding is added at the bottom.
3. **Resize** -- Scales to exactly 630x810 using LANCZOS interpolation
4. **JPEG Optimization** -- Saves with quality optimization to stay under 250 KB
5. **Face Validation** -- (Optional) Uses OpenCV Haar cascade to verify face position and coverage

## Example Output

```
Source: 1206x1360, RGBA, 623.3 KB, ratio=0.8868

[1/4] Converting to RGB...
  Mode: RGBA -> RGB

[2/4] Cropping to 7:9 aspect ratio...
  Cropped width: 1206 -> 1057px (removed 74px left, 75px right)

[3/4] Resizing to 630x810...
  Result: 630x810

[4/4] Saving as optimized JPEG...
  Saved at JPEG quality=95, size=124.4 KB

==================================================
VALIDATION RESULTS
==================================================
  Dimensions              630x810  (req:         630x810)  [PASS]
  Format                     JPEG  (req:            JPEG)  [PASS]
  Color mode                  RGB  (req:             RGB)  [PASS]
  File size             124.4 KB   (req:       < 250 KB)   [PASS]
  Face width ratio         61.6%  (req:          50-75%)  [PASS]
  Head top position        24.8%  (req:         ~20-30%)  [PASS]
  Face center X            50.6%  (req:            ~50%)  [PASS]
==================================================
All mandatory specs PASS. Ready for Passport Seva upload.
```

## Input Photo Tips

- White background
- Front-facing, full face visible
- No glasses
- Colored shirt (to contrast with white background)
- Taken within last 6 months
- Good lighting on face

## References

- [Passport Seva Portal](https://mportal.passportindia.gov.in/mission/)
- [VFS Global Photo Specifications](https://services.vfsglobal.com/usa/en/ind)
