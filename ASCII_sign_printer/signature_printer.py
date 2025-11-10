# main file

import argparse
from src.wiki_utils import find_signature_image
from src.image_utils import download_image, preprocess_image, detect_edges
from src.ascii_art import image_to_ascii

# optional: color printing
try:
    from rich.console import Console
    console = Console()
    USE_RICH = True
except Exception:
    console = None
    USE_RICH = False

def main():
    parser = argparse.ArgumentParser(description="ASCII Signature Printer")
    parser.add_argument("name", help="Name of the person (e.g. 'Albert Einstein')")
    parser.add_argument("--width", type=int, default=100, help="Width of ASCII art (chars)")
    parser.add_argument("--save", action="store_true", help="Save ASCII to cache/<name>_signature.txt")
    args = parser.parse_args()

    print(f"[+] Searching Wikipedia for '{args.name}' ...")
    img_url, page_title = find_signature_image(args.name)

    if not img_url:
        print(f"[!] No signature found for '{args.name}'.")
        return

    print(f"[+] Found signature on page: {page_title}")
    print(f"[+] Image URL: {img_url}")

    img = download_image(img_url)
    if img is None:
        print("[!] Failed to download or convert the image.")
        return

    np_img = preprocess_image(img)
    # Use detect_edges to get a good grayscale array for ASCII mapping
    edge_img = detect_edges(np_img, width=args.width)

    ascii_result = image_to_ascii(edge_img)

    print("\n" + "=" * 60)
    print(f"Signature of: {page_title}")
    print("=" * 60 + "\n")

    if USE_RICH:
        console.print(ascii_result, style="white on black")
    else:
        print(ascii_result)

    print("\n" + "=" * 60)

    if args.save:
        safe_name = page_title.replace(" ", "_").replace("/", "_")
        out_path = f"cache/{safe_name}_signature.txt"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(ascii_result)
        print(f"[+] Saved ASCII to {out_path}")

if __name__ == "__main__":
    main()
