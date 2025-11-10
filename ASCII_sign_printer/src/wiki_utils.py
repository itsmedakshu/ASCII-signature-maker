# src/wiki_utils.py
import re
import requests
from bs4 import BeautifulSoup
WIKI_API = "https://en.wikipedia.org/w/api.php"
HEADERS = {
    "User-Agent": "ASCII-Signature-Printer/1.0 (https://github.com/yourusername)" #change username here
}

def search_wikipedia_page(title):
    """Search for a Wikipedia page and return its exact title."""
    params = {
        "action": "query",
        "list": "search",
        "srsearch": title,
        "format": "json",
    }
    r = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=15)
    data = r.json()
    if "query" not in data or not data["query"]["search"]:
        return None
    return data["query"]["search"][0]["title"]

def get_page_html(title):
    """Get the HTML content of a Wikipedia page."""
    params = {
        "action": "parse",
        "page": title,
        "format": "json",
        "prop": "text",
    }
    r = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=15)
    data = r.json()
    if "parse" not in data:
        return None
    html = data["parse"]["text"]["*"]
    return html

def find_signature_image(name):
    """
    Searches Wikipedia for the given name and finds a signature image.
    Returns (image_url, page_title) or (None, page_title)
    """
    page_title = search_wikipedia_page(name)
    if not page_title:
        print(f"[!] Could not find Wikipedia page for {name}")
        return None, None

    html = get_page_html(page_title)
    if not html:
        print(f"[!] Could not fetch HTML for {page_title}")
        return None, page_title

    soup = BeautifulSoup(html, "html.parser")
    for img in soup.find_all("img"):
        src = img.get("src", "")
        alt = img.get("alt", "").lower()
        if re.search(r"signatur|signature", src, re.I) or "signature" in alt:
            if src.startswith("//"):
                src = "https:" + src
            elif src.startswith("/"):
                src = "https://en.wikipedia.org" + src
            return src, page_title

    print(f"[!] No signature image found on page {page_title}")
    return None, page_title
