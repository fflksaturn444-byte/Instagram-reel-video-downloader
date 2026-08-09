import requests
import json
import html
import re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

URL = "https://www.instagram.com/reel/DbbK-O-Tvg3/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "text/html,*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/",
}

resp = requests.get(URL, headers=HEADERS, timeout=15)
resp.raise_for_status()

soup = BeautifulSoup(resp.text, "html.parser")

json_text = None
for s in soup.find_all("script"):
    if s.string and "video_dash_manifest" in s.string:
        json_text = s.string
        break

if not json_text:
    raise Exception("video_dash_manifest not found in page")

json_match = re.search(r"\{.*\}", json_text, re.DOTALL)
data = json.loads(json_match.group())

def find_manifest(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "video_dash_manifest":
                return v
            r = find_manifest(v)
            if r:
                return r
    elif isinstance(obj, list):
        for i in obj:
            r = find_manifest(i)
            if r:
                return r
    return None

manifest_raw = find_manifest(data)
if not manifest_raw:
    raise Exception("Manifest missing")

manifest = html.unescape(manifest_raw)
manifest = re.sub(r"&(?!(amp;|lt;|gt;|quot;|apos;))", "&amp;", manifest)

# use built-in xml instead of lxml
ns = "urn:mpeg:dash:schema:mpd:2011"
ET.register_namespace("", ns)
root = ET.fromstring(manifest.encode("utf-8"))

videos = {}
audio = None

for rep in root.iter(f"{{{ns}}}Representation"):
    base = rep.find(f"{{{ns}}}BaseURL")
    if base is None:
        continue

    url = base.text.replace("&amp;", "&")
    height = rep.attrib.get("height")
    mime = rep.attrib.get("mimeType", "")

    if mime.startswith("video") and height:
        videos[int(height)] = url
    elif mime.startswith("audio"):
        audio = url

print("VIDEO:")
for q in sorted(videos):
    print(f"{q}p → {videos[q]}")

print("\nAUDIO:")
print(audio)
