#!/usr/bin/env python3
"""Find your Instagram Business Account ID given a long-lived user token.

Usage:
    python3 find_ig_user_id.py <LONG_LIVED_TOKEN>

The IG Business Account ID is what you put in .env as IG_USER_ID.
"""

import sys
import requests

if len(sys.argv) != 2:
    sys.exit("Usage: python3 find_ig_user_id.py <LONG_LIVED_TOKEN>")

token = sys.argv[1]

r = requests.get(
    "https://graph.facebook.com/v21.0/me/accounts",
    params={"access_token": token},
    timeout=30,
)
if r.status_code != 200:
    sys.exit(f"/me/accounts failed: {r.text}")

pages = r.json().get("data", [])
if not pages:
    sys.exit("No Facebook Pages found. IG must be linked to an FB Page.")

print(f"\nFound {len(pages)} FB Page(s):")
for page in pages:
    page_id = page["id"]
    name = page["name"]
    print(f"\n  Page: {name} (id={page_id})")

    r2 = requests.get(
        f"https://graph.facebook.com/v21.0/{page_id}",
        params={"fields": "instagram_business_account", "access_token": token},
        timeout=30,
    )
    iba = r2.json().get("instagram_business_account")
    if iba:
        print(f"    IG Business Account ID: {iba['id']}  <-- put this in .env as IG_USER_ID")
    else:
        print(f"    (no IG account linked to this page)")
