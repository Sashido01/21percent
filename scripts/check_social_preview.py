#!/usr/bin/env python3
"""Independent PNG decoding and geometry checks for PIXEL SIGNAL."""
from pathlib import Path
from social_metadata import check_share_metadata
import struct
import zlib
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
svg = ET.parse(ROOT / "assets/brand/logo-mono.svg")
paths = svg.findall(".//{http://www.w3.org/2000/svg}path")
assert len(paths) == 5
cells = {}
for i, path in enumerate(paths):
    d = path.attrib["d"]
    matches = re.findall(r"M(\d+) (\d+)h1v1h-1z", d)
    assert matches and "".join(f"M{x} {y}h1v1h-1z" for x, y in matches) == d
    for x, y in matches:
        point = int(x), int(y)
        assert 0 <= point[0] < 28 and 0 <= point[1] < 7 and point not in cells
        cells[point] = 2 if i in (0, 4) else 1

def decode(name, dims, dark, avatar):
    data = (ROOT / "docs/portal" / name).read_bytes()
    assert len(data) < 500_000 and data[:8] == b"\x89PNG\r\n\x1a\n"
    offset = 8
    chunks = {}
    while offset < len(data):
        length = struct.unpack(">I", data[offset:offset+4])[0]
        kind = data[offset+4:offset+8]
        value = data[offset+8:offset+8+length]
        assert len(value) == length
        crc = struct.unpack(">I", data[offset+8+length:offset+12+length])[0]
        assert zlib.crc32(kind+value) & 0xffffffff == crc
        chunks.setdefault(kind, []).append(value)
        offset += length + 12
    assert offset == len(data) and b"IEND" in chunks
    w,h,depth,ctype,comp,filt,interlace = struct.unpack(">IIBBBBB", chunks[b"IHDR"][0])
    assert (w,h) == dims and (depth,ctype,comp,filt,interlace) == (4,3,0,0,0)
    palette = chunks[b"PLTE"][0]
    assert len(palette) == 48
    assert palette[:9] == bytes.fromhex("0B1016F5F7FAB5FF3D" if dark else "F5F7FA1D2430476600")
    raw = zlib.decompress(b"".join(chunks[b"IDAT"]))
    stride = 1+w//2
    assert len(raw) == h * stride and all(raw[y*stride] == 0 for y in range(h))
    pixels = bytearray()
    for y in range(h):
        for v in raw[y*stride+1:(y+1)*stride]:
            pixels.extend((v >> 4, v & 15))
    assert len(set(pixels)) >= (3 if avatar else 12)
    x0,y0,s = (74,210,13) if avatar else (70,164,23)
    expected = bytearray(w*h) if avatar else None
    for y in range(7*s):
        for x in range(28*s):
            val = cells.get((x//s,y//s),0)
            pos = (y+y0)*w+x+x0
            assert pixels[pos] == val, f"{name}: logo geometry differs at {x},{y}"
            if avatar:
                expected[pos] = val
                if val:
                    assert (x+x0-w/2)**2+(y+y0-h/2)**2 < (w/2-24)**2
    if avatar:
        assert pixels == expected, f"{name}: unexpected elements outside logo"
    print(f"PASS: {name}, {w}x{h}, {len(data)} bytes; exact logo geometry")

for args in [
    ("social-preview.png",(1280,640),False,False),
    ("social-preview-dark.png",(1280,640),True,False),
    ("avatar-light.png",(512,512),False,True),
    ("avatar-dark.png",(512,512),True,True),
]:
    decode(*args)

base = "https://sashido01.github.io/21percent/"
for route in ("", "universe/", "oasis/"):
    path = ROOT / "docs" / route / "index.html"
    check_share_metadata(path.read_text(encoding="utf-8"), base, route)

# Negative checks: missing, conflicting, duplicated or light metadata must fail.
home = (ROOT / "docs/index.html").read_text(encoding="utf-8")
dark_tag = f'<meta property="og:image" content="{base}portal/social-preview-dark.png">'
assert home.count(dark_tag) == 1
invalid = {
    "missing image": home.replace(dark_tag, "", 1),
    "duplicated image": home.replace(dark_tag, dark_tag + dark_tag, 1),
    "light image": home.replace(dark_tag, dark_tag.replace("-dark.png", ".png"), 1),
    "light default": home.replace('data-theme="dark"', 'data-theme="light"', 1),
    "conflicting alias": home.replace(dark_tag, dark_tag + f'<meta property="og:image:secure_url" content="{base}portal/social-preview.png">', 1),
    "wrong canonical": home.replace(f'rel="canonical" href="{base}"', f'rel="canonical" href="{base}oasis/"', 1),
}
for label, bad in invalid.items():
    try:
        check_share_metadata(bad, base)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Incorrect metadata accepted: {label}")
print("PASS: dark social metadata for home, universe, OASIS; six negative checks")

# Exercise the exact reusable readback without network access in PR CI.
from unittest.mock import patch
from check_public_portal import BASE, SHARE_AGENTS, SHARE_IMAGE, probe_share, share_targets

extra = BASE + "universe/?qa=preview"
assert share_targets(extra)[-1] == ("universe/", "universe/?qa=preview")
assert len(share_targets(BASE + "?utm_source=chatgpt.com")) == 4
for invalid_url in (BASE.replace("https:", "http:"), "https://example.com/",
                    BASE + "ruble/", BASE + "#research", BASE + "../",
                    "https://sashido01.github.io@evil.example/21percent/"):
    try:
        share_targets(invalid_url)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected external or unsupported share URL")

def fixture_fetch(path, *, user_agent, expected_media):
    assert user_agent in SHARE_AGENTS
    route = path.split("?", 1)[0]
    if route == SHARE_IMAGE:
        assert expected_media == {"image/png"}
        return (ROOT / "docs" / SHARE_IMAGE).read_bytes(), "image/png"
    assert expected_media == {"text/html"}
    return (ROOT / "docs" / route / "index.html").read_bytes(), "text/html"

with patch("check_public_portal.fetch", side_effect=fixture_fetch) as mocked:
    probe_share(extra)
    assert mocked.call_count == 12

def light_fetch(path, **kwargs):
    if path == SHARE_IMAGE:
        return (ROOT / "docs/portal/social-preview.png").read_bytes(), "image/png"
    return fixture_fetch(path, **kwargs)

with patch("check_public_portal.fetch", side_effect=light_fetch):
    try:
        probe_share()
    except ValueError as exc:
        assert "Dark cover differs" in str(exc)
    else:
        raise AssertionError("Light preview accepted")
print("PASS: share readback route validation, two user agents and light-image rejection")
