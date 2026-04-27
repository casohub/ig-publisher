#!/usr/bin/env python3
"""Publish an Instagram carousel via Meta Graph API.

Usage:
    python3 publish_carousel.py <carousel-folder-name> [--caption-file FILE] [--dry-run]

Folder structure:
    carousels/<name>/slide_1.png ... slide_N.png
    carousels/<name>/caption.txt  (optional, otherwise pass --caption-file)

Pipeline:
    1. For each slide -> create image container (is_carousel_item=true)
    2. Create CAROUSEL container with all child IDs
    3. Poll until status_code == FINISHED
    4. Call media_publish with the carousel container ID
"""

import argparse
import os
import sys
import time
from pathlib import Path

import requests

GRAPH_API = "https://graph.facebook.com/v21.0"
ROOT = Path(__file__).parent


def load_env():
    env_path = ROOT / ".env"
    if not env_path.exists():
        sys.exit(f"Missing {env_path}. Copy .env.example to .env and fill it in.")
    env = {}
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()
    required = ["IG_ACCESS_TOKEN", "IG_USER_ID", "PUBLIC_BASE_URL"]
    missing = [k for k in required if not env.get(k)]
    if missing:
        sys.exit(f"Missing in .env: {', '.join(missing)}")
    return env


def list_slides(folder):
    slides = sorted(
        folder.glob("slide_*.png"),
        key=lambda p: int(p.stem.split("_")[1]),
    )
    if not slides:
        sys.exit(f"No slide_*.png in {folder}")
    if len(slides) > 20:
        sys.exit(f"IG carousel max 20 images, got {len(slides)}")
    return slides


def create_image_container(env, image_url):
    r = requests.post(
        f"{GRAPH_API}/{env['IG_USER_ID']}/media",
        data={
            "image_url": image_url,
            "is_carousel_item": "true",
            "access_token": env["IG_ACCESS_TOKEN"],
        },
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"create image container failed {r.status_code}: {r.text}")
    return r.json()["id"]


def create_carousel_container(env, child_ids, caption):
    r = requests.post(
        f"{GRAPH_API}/{env['IG_USER_ID']}/media",
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
            "access_token": env["IG_ACCESS_TOKEN"],
        },
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"create carousel container failed {r.status_code}: {r.text}")
    return r.json()["id"]


def wait_for_container(env, container_id, max_wait=120):
    deadline = time.time() + max_wait
    while time.time() < deadline:
        r = requests.get(
            f"{GRAPH_API}/{container_id}",
            params={"fields": "status_code,status", "access_token": env["IG_ACCESS_TOKEN"]},
            timeout=30,
        )
        data = r.json()
        status = data.get("status_code", "?")
        if status == "FINISHED":
            return True
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {container_id} failed: {data}")
        print(f"    waiting... status={status}", flush=True)
        time.sleep(3)
    raise RuntimeError(f"container {container_id} timed out")


def publish_container(env, container_id):
    r = requests.post(
        f"{GRAPH_API}/{env['IG_USER_ID']}/media_publish",
        data={
            "creation_id": container_id,
            "access_token": env["IG_ACCESS_TOKEN"],
        },
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"publish failed {r.status_code}: {r.text}")
    return r.json()["id"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name", help="carousel folder name under carousels/")
    p.add_argument("--caption-file", help="path to caption .txt (default: carousels/<name>/caption.txt)")
    p.add_argument("--dry-run", action="store_true", help="print URLs without publishing")
    args = p.parse_args()

    env = load_env()

    folder = ROOT / "carousels" / args.name
    if not folder.is_dir():
        sys.exit(f"Folder not found: {folder}")

    slides = list_slides(folder)
    print(f"Found {len(slides)} slides in {folder.name}")

    caption_path = Path(args.caption_file) if args.caption_file else folder / "caption.txt"
    if not caption_path.exists():
        sys.exit(f"Caption file missing: {caption_path}")
    caption = caption_path.read_text().strip()
    print(f"Caption: {len(caption)} chars")

    base = env["PUBLIC_BASE_URL"].rstrip("/")
    urls = [f"{base}/{args.name}/{s.name}" for s in slides]

    if args.dry_run:
        print("\nDRY RUN - URLs that would be published:")
        for u in urls:
            print(f"  {u}")
        print(f"\nCaption preview:\n  {caption[:200]}{'...' if len(caption) > 200 else ''}")
        return

    print("\n[1/3] Creating image containers...")
    child_ids = []
    for i, url in enumerate(urls, 1):
        cid = create_image_container(env, url)
        child_ids.append(cid)
        print(f"  {i}/{len(urls)}: {cid}")
        time.sleep(0.4)

    print("\n[2/3] Creating carousel container...")
    carousel_id = create_carousel_container(env, child_ids, caption)
    print(f"  carousel container: {carousel_id}")

    print("\n  Waiting for processing...")
    wait_for_container(env, carousel_id)

    print("\n[3/3] Publishing...")
    media_id = publish_container(env, carousel_id)
    print(f"\n  PUBLISHED! Media ID: {media_id}")
    print(f"  Check Instagram in a few seconds.")


if __name__ == "__main__":
    main()
