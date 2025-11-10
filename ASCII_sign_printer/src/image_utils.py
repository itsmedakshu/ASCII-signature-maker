# src/image_utils.py
import os
import requests
from io import BytesIO
from PIL import Image
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPM
import numpy as np
import cv2
import tempfile

# === Configuration ===
CACHE_DIR = "cache"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/119.0.0.0 Safari/537.36"
    ),
    "Referer": "https://en.wikipedia.org/",
}

# === Helper functions ===

def ensure_cache_dir():
    """Ensure cache/ folder exists."""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

def normalize_wikimedia_url(url: str) -> str:
    """
    Fix Wikimedia thumbnail URLs to point to the original SVG.
    Example:
      thumb/.../250px-Filename.svg.png → .../Filename.svg
    """
    if "/thumb/" in url:
        # Example input:
        # https://upload.wikimedia.org/wikipedia/commons/thumb/d/d7/Filename.svg/250px-Filename.svg.png
        try:
            parts = url.split("/thumb/")[1].split("/")
            if len(parts) >= 3:
                # Keep first two parts (hash folders) + final filename
                base_path = f"{parts[0]}/{parts[1]}/{parts[2]}"
                if not base_path.endswith(".svg"):
                    # Strip trailing .png if it exists
                    base_path = base_path.split(".svg")[0] + ".svg"
                return f"https://upload.wikimedia.org/wikipedia/commons/{base_path}"
        except Exception as e:
            print(f"[!] Wikimedia URL normalization failed: {e}")
    return url

# === Main function ===

def download_image(url: str, filename: str = None):
    """
    Downloads a Wikimedia image (SVG or PNG) reliably.
    Works on Windows without system cairo.
    """
    ensure_cache_dir()

    if not filename:
        filename = os.path.basename(url.split("?")[0])
    file_path = os.path.join(CACHE_DIR, filename)

    # Normalize Wikimedia thumb URLs
    url = normalize_wikimedia_url(url)
    print(f"[+] Downloading image: {url}")

    response = requests.get(url, headers=HEADERS, timeout=20)
    if response.status_code == 403:
        print("[!] 403 Forbidden, trying fallback thumbnail...")
        if "/commons/" in url and url.endswith(".svg"):
            try:
                base = url.split("/wikipedia/commons/")[1]
                parts = base.split("/")
                thumb_url = (
                    f"https://upload.wikimedia.org/wikipedia/commons/thumb/"
                    f"{parts[0]}/{parts[1]}/{parts[-1]}/800px-{parts[-1]}.png"
                )
                print(f"[+] Fallback URL: {thumb_url}")
                response = requests.get(thumb_url, headers=HEADERS, timeout=20)
                url = thumb_url
            except Exception as e:
                print(f"[!] Fallback build failed: {e}")

    response.raise_for_status()

    # --- Handle SVG ---
    if url.lower().endswith(".svg") or "svg" in response.headers.get("Content-Type", "").lower():
        print("[+] SVG detected — converting to PNG using svglib...")
        with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp_svg:
            tmp_svg.write(response.content)
            tmp_svg_path = tmp_svg.name

        drawing = svg2rlg(tmp_svg_path)
        png_path = tmp_svg_path.replace(".svg", ".png")
        renderPM.drawToFile(drawing, png_path, fmt="PNG")

        img = Image.open(png_path).convert("RGBA")

    # --- Handle other image types ---
    else:
        img = Image.open(BytesIO(response.content)).convert("RGBA")

    img.save(file_path)
    print(f"[+] Saved image to cache: {file_path}")
    return img


def preprocess_image(img: Image.Image):
    """
    Convert image to grayscale and crop white borders.
    """
    gray = img.convert("L")
    np_img = np.array(gray)
    mask = np_img < 250
    coords = np.argwhere(mask)
    if coords.size:
        y0, x0 = coords.min(axis=0)
        y1, x1 = coords.max(axis=0) + 1
        np_img = np_img[y0:y1, x0:x1]
    return np_img


def detect_edges(np_img, width=100):
    """
    Resize, enhance contrast, and produce a smooth grayscale image suitable for ASCII.
    - np_img: 2D numpy grayscale array (0-255)
    - width: target character width (number of characters per line)
    Returns a 2D numpy array (0-255) ready for image_to_ascii.
    """
    h, w = np_img.shape
    aspect_ratio = 0.45
    new_w = max(2, int(width))
    new_h = max(1, int((h / w) * new_w * aspect_ratio))
    resized = cv2.resize(np_img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    equalized = cv2.equalizeHist(resized)
    blurred = cv2.GaussianBlur(equalized, (3, 3), 0)
    amount = 1.0
    sharpen = cv2.addWeighted(equalized, 1.0 + amount, blurred, -amount, 0)
    norm = cv2.normalize(sharpen, None, 0, 255, cv2.NORM_MINMAX)

    return norm
