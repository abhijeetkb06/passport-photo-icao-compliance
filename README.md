# ICAO Passport Photo Compliance Tool

Convert any portrait photo into an ICAO-compliant JPEG for upload on the **Indian Passport Seva portal**.

Uses **smart face detection** to automatically crop and position the face to match portal-accepted proportions -- no manual cropping needed.

## Output Specifications

| Spec | Value |
|------|-------|
| Dimensions | 630 x 810 pixels |
| Aspect Ratio | 7:9 |
| Format | JPEG (RGB) |
| Max File Size | 250 KB |
| Face Width Ratio | ~60-62% of frame |
| Head Position | ~25% from top |
| Approach | Smart face-based crop (no bottom white padding) |

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## Step-by-Step Execution

### Step 1: Clone this repository

```bash
git clone https://github.com/abhijeetkb06/passport-photo-icao-compliance.git
cd passport-photo-icao-compliance
```

### Step 2: (Optional) Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

This installs:
- **Pillow** -- image processing (required)
- **opencv-python** -- face detection and smart cropping (required for best results)
- **numpy** -- numerical operations for OpenCV (required with opencv-python)

### Step 4: Place your photo in the project directory

Copy your passport photo (PNG, JPG, or any common image format) into the project folder:

```bash
cp /path/to/your/photo.png .
```

### Step 5: Run the tool

```bash
# Basic usage -- output will be saved as photo_630x810.jpg
python passport_photo_tool.py photo.png

# Specify a custom output filename
python passport_photo_tool.py photo.png my_passport_photo.jpg

# Full path example
python passport_photo_tool.py ~/Documents/my_photo.png ~/Desktop/passport_ready.jpg
```

### Step 6: Review the output

The tool prints a validation report. Look for `[PASS]` on every line:

```
=======================================================
VALIDATION RESULTS
=======================================================
  Dimensions              630x810  (req:         630x810)  [PASS]
  Format                     JPEG  (req:            JPEG)  [PASS]
  Color mode                  RGB  (req:             RGB)  [PASS]
  File size             142.5 KB   (req:       < 250 KB)   [PASS]
  Face width ratio         60.8%  (req:         ~60-62%)  [PASS]
  Head top position        25.1%  (req:            ~25%)  [PASS]
  Face center X            50.2%  (req:            ~50%)  [PASS]
  Face bottom              72.3%  (req:         ~70-75%)  [PASS]
=======================================================
All mandatory specs PASS. Ready for Passport Seva upload.
```

### Step 7: Upload to Passport Seva

1. Go to https://mportal.passportindia.gov.in/mission/
2. Log in and navigate to your application
3. Click **Upload Photo/Signature**
4. Select the generated `*_630x810.jpg` file
5. The portal should accept it without errors

## How It Works

1. **RGB Conversion** -- Handles RGBA (PNG with transparency) by compositing onto white background
2. **Smart Face Detection** -- Uses OpenCV Haar cascade to locate the face in the source photo
3. **Face-Based Crop** -- Calculates a crop region so the face occupies ~61% of the frame width, with the head at ~25% from the top. This matches the proportions consistently accepted by the Passport Seva portal.
4. **Aspect Ratio** -- Ensures exact 7:9 ratio with no white padding at the bottom. The image extends naturally to all edges.
5. **Resize** -- Scales to exactly 630x810 using LANCZOS interpolation
6. **JPEG Optimization** -- Saves with quality optimization to stay under 250 KB
7. **Validation** -- Checks all output specs including face position and coverage

If OpenCV is not installed, the tool falls back to a simple center-crop approach (less reliable for portal acceptance).

## Full Example

```bash
$ python passport_photo_tool.py Suman.jpg Suman_630x810.jpg

Input:  Suman.jpg
Output: Suman_630x810.jpg

Source: 2000x2000, RGB, 1239.9 KB, ratio=1.0000

[1/4] Converting to RGB...
  Mode: RGB -> RGB

[2/4] Smart face-based cropping...
  Face detected: x=594, y=509, w=847, h=847
  Target crop width: 1388px (face 61% of frame)
  Crop region: (323, 63) to (1711, 1847)
  Crop size: 1388x1784
  Result: 1388x1784, ratio=0.7780

[3/4] Resizing to 630x810...
  Result: 630x810

[4/4] Saving as optimized JPEG...
  Saved at JPEG quality=95, size=142.5 KB

=======================================================
VALIDATION RESULTS
=======================================================
  Dimensions              630x810  (req:         630x810)  [PASS]
  Format                     JPEG  (req:            JPEG)  [PASS]
  Color mode                  RGB  (req:             RGB)  [PASS]
  File size             142.5 KB   (req:       < 250 KB)   [PASS]
  Face width ratio         60.8%  (req:         ~60-62%)  [PASS]
  Head top position        25.1%  (req:            ~25%)  [PASS]
  Face center X            50.2%  (req:            ~50%)  [PASS]
  Face bottom              72.3%  (req:         ~70-75%)  [PASS]
=======================================================
All mandatory specs PASS. Ready for Passport Seva upload.
```

## Input Photo Tips

- White background
- Front-facing, full face visible
- No glasses
- Colored shirt (to contrast with white background)
- Taken within last 6 months
- Good lighting on face
- Any resolution works -- the tool handles cropping and resizing automatically

## References

- [Passport Seva Portal](https://mportal.passportindia.gov.in/mission/)
- [VFS Global Photo Specifications](https://services.vfsglobal.com/usa/en/ind)
