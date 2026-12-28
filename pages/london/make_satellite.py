#!/usr/bin/env python3
"""Build sat.jpg, the map background, from open Copernicus Sentinel-2 images.

    pip install rasterio pillow
    python3 make_satellite.py

The area comes from geo.json: map tile numbers x0 and y0 at zoom z, and the size in pixels.
For another city, change those and list cloud-free images of it in SCENES. Find them on
https://browser.dataspace.copernicus.eu, or search the open catalogue at
https://earth-search.aws.element84.com/v1 (collection sentinel-2-l2a, asset "visual").

Sentinel-2 sees 10 m per pixel, so parks, the river and big roads are clear but houses are not.
Credit to show with the image: "Contains modified Copernicus Sentinel data <year>".
"""
import json
import math
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling

BASE = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/30/U/"
SCENES = [BASE + "XC/2026/4/S2B_30UXC_20260430_0_L2A/TCI.tif",
          BASE + "YC/2026/4/S2B_30UYC_20260430_0_L2A/TCI.tif"]
BRIGHTER = 1.0  # raise for a lighter map, but the white labels need a dark one

here = Path(__file__).resolve().parent
g = json.loads((here / "geo.json").read_text())
half = math.pi * 6378137
tile = 2 * half / 2 ** g["z"]
west, north = g["x0"] * tile - half, half - g["y0"] * tile
w, h = g["w"], g["h"]
box = (west, north - h / 256 * tile, west + w / 256 * tile, north)

out = np.zeros((3, h, w), "uint8")
for url in SCENES:
    with rasterio.open(url) as src, WarpedVRT(src, crs="EPSG:3857", transform=from_bounds(*box, w, h),
                                              width=w, height=h, resampling=Resampling.cubic, src_nodata=0, nodata=0) as v:
        px = v.read((1, 2, 3))
    gap = (out == 0).all(axis=0)
    out[:, gap] = px[:, gap]
empty = (out == 0).all(axis=0).mean()
img = np.clip(out.astype("float32") * BRIGHTER, 0, 255).astype("uint8").transpose(1, 2, 0)
Image.fromarray(img).save(here / "sat.jpg", quality=82, optimize=True, progressive=True)
print(f"sat.jpg {w}x{h}, {empty:.2%} empty")
