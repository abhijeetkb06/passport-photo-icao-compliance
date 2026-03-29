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
- **opencv-python** -- face detection validation (optional but recommended)
- **numpy** -- numerical operations for OpenCV (optional)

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

The tool prints a validation report showing all specs. Look for `[PASS]` on every line:

```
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

### Step 7: Upload to Passport Seva

1. Go to https://mportal.passportindia.gov.in/mission/
2. Log in and navigate to your application
3. Click **Upload Photo/Signature**
4. Select the generated `*_630x810.jpg` file
5. The portal should accept it without errors

## How It Works

1. **RGB Conversion** -- Handles RGBA (PNG with transparency) by compositing onto white background
2. **Aspect Ratio Crop** -- Crops width (not height) to achieve 7:9 ratio, keeping the face centered. No white padding is added at the bottom.
3. **Resize** -- Scales to exactly 630x810 using LANCZOS interpolation
4. **JPEG Optimization** -- Saves with quality optimization to stay under 250 KB
5. **Face Validation** -- (Optional) Uses OpenCV Haar cascade to verify face position and coverage

## Full Example

```bash
$ python passport_photo_tool.py newcrop.png Abhijeet_630x810.jpg

Input:  newcrop.png
Output: Abhijeet_630x810.jpg

Source: 1206x1360, RGBA, 623.3 KB, ratio=0.8868

[1/4] Converting to RGB...
  Mode: RGBA -> RGB

[2/4] Cropping to 7:9 aspect ratio...
  Cropped width: 1206 -> 1057px (removed 74px left, 75px right)
  Result: 1057x1360, ratio=0.7772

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
