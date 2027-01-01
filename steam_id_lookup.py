#!/usr/bin/env python3
"""
Resolve Steam vanity URLs / profile URLs / SteamID64s to SteamID64.

The 7DTD whitelist and admin entries use the 64-bit SteamID (e.g.
76561198020175388). Friends usually only know their vanity URL or their
profile URL, so this converts whatever they give you.

Usage:
    steam_id_lookup.py <input> [<input> ...]

Accepts, in any combination:
    https://steamcommunity.com/profiles/76561198020175388
    https://steamcommunity.com/id/somevanityname
    https://steamcommunity.com/id/somevanityname/?l=english
    76561198020175388
    STEAM_0:0:3893569
    somevanityname

Resolution order per input:
    1. already a SteamID64 (17 digits)          -> used as-is
    2. already a legacy STEAM_X:Y:Z            -> converted
    3. a numeric /profiles/ URL                -> SteamID64 taken from the URL
    4. an /id/ vanity URL                      -> read from the profile XML
    5. a bare name                              -> resolved via steamid.io

Outputs a CSV-style table plus a copy-paste-ready WHITELIST_IDS value.
"""
import csv
import io
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
TIMEOUT = 25


def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "en-US,en;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def legacy_to_64(steamid):
    """STEAM_0:Y:Z -> 76561197960265728 + Z*2 + Y"""
    m = re.match(r"STEAM_(\d+):(\d+):(\d+)$", steamid.strip(), re.I)
    if not m:
        return None
    _y, acct, z = (int(x) for x in m.groups())
    return str(76561197960265728 + z * 2 + acct)


def from_profile_xml(url):
    """Pull <steamID64> out of a Steam Community profile's XML."""
    body = get(url).decode("utf-8", "replace")
    m = re.search(r"<steamID64>(\d{17})</steamID64>", body)
    if m:
        name = re.search(r"<steamID><!\[CDATA\[(.*?)\]\]></steamID>", body)
        return m.group(1), (name.group(1) if name else "")
    return None, ""


def resolve(raw):
    """Return (steam_id64, display_name, method) or (None, '', reason)."""
    raw = raw.strip()
    if not raw:
        return None, "", "empty"

    # 1. already a SteamID64
    if re.fullmatch(r"\d{17}", raw):
        sid, name = from_profile_xml(f"https://steamcommunity.com/profiles/{raw}?xml=1")
        return (sid or raw), name, "steamid64"

    # 2. legacy STEAM_X:Y:Z
    if raw.upper().startswith("STEAM_"):
        sid = legacy_to_64(raw)
        if sid:
            name = ""
            try:
                _, name = from_profile_xml(
                    f"https://steamcommunity.com/profiles/{sid}?xml=1")
            except Exception:
                pass
            return sid, name, "legacy"

    # 3/4. a community URL
    if "steamcommunity.com" in raw:
        m = re.search(r"/profiles/(\d{17})", raw)
        if m:
            sid, name = from_profile_xml(
                f"https://steamcommunity.com/profiles/{m.group(1)}?xml=1")
            return (sid or m.group(1)), name, "profile-url"
        m = re.search(r"/id/([^/?#]+)", raw)
        if m:
            vanity = m.group(1)
            sid, name = from_profile_xml(
                f"https://steamcommunity.com/id/{vanity}?xml=1")
            if sid:
                return sid, name, "vanity-url"
            return None, "", f"no public profile for '{vanity}'"

    # 5. bare vanity name
    if re.fullmatch(r"[A-Za-z0-9_.-]{2,64}", raw):
        try:
            html = get(f"https://steamid.io/lookup/{urllib.parse.quote(raw)}").decode(
                "utf-8", "replace")
        except Exception as e:
            return None, "", f"lookup failed: {type(e).__name__}"
        m = re.search(r"\b(\d{17})\b", html)
        if m:
            return m.group(1), raw, "steamid.io"
        return None, "", f"no SteamID found for '{raw}'"

    return None, "", "unrecognized format"


def main(argv):
    inputs = argv[1:]
    if not inputs:
        print(__doc__)
        return 2

    rows, ids = [], []
    for raw in inputs:
        sid, name, method = resolve(raw)
        ok = sid is not None
        rows.append((raw, sid or "", name or "", method, "OK" if ok else "FAIL"))
        if ok and sid not in ids:
            ids.append(sid)

    w = csv.writer(sys.stdout)
    w.writerow(["input", "steam_id64", "name", "method", "status"])
    for r in rows:
        w.writerow(r)

    print()
    if ids:
        print("WHITELIST_IDS value to paste into the Portainer stack Env:")
        print(",".join(ids))
        print()
        print("ADMIN_IDS value (only if they should be admins):")
        print(",".join(ids))
    else:
        print("No IDs resolved.")
    return 0 if ids else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
