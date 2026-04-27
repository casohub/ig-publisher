# ig-publisher

Publish Instagram carousels via the Meta Graph API. Slides are hosted as raw GitHub files; the script creates child containers, assembles the carousel, and publishes.

## One-time setup

### 1. Instagram + Facebook prerequisites
- IG account must be **Business** or **Creator** (not Personal).
- IG account must be linked to a **Facebook Page**.

### 2. Meta app
1. Go to https://developers.facebook.com/apps/ -> Create app -> type **Business**.
2. Add product **Instagram Graph API**.
3. (For testing as the app owner you don't need App Review; for other accounts you do.)

### 3. Long-lived access token
1. Open Graph API Explorer: https://developers.facebook.com/tools/explorer/
2. Pick your app, then "User Token" with these permissions:
   - `instagram_basic`
   - `instagram_content_publish`
   - `pages_show_list`
   - `pages_read_engagement`
   - `business_management`
3. Click "Generate Access Token" and authorize.
4. Exchange the short-lived token for a long-lived one (60 days):
   ```bash
   curl -G "https://graph.facebook.com/v21.0/oauth/access_token" \
     -d grant_type=fb_exchange_token \
     -d client_id=<APP_ID> \
     -d client_secret=<APP_SECRET> \
     -d fb_exchange_token=<SHORT_LIVED_TOKEN>
   ```
5. Save the long-lived token in `.env` as `IG_ACCESS_TOKEN`.

### 4. Find your IG Business Account ID
```bash
python3 find_ig_user_id.py <LONG_LIVED_TOKEN>
```
Put the printed ID in `.env` as `IG_USER_ID`.

### 5. .env
```bash
cp .env.example .env
# fill in IG_ACCESS_TOKEN, IG_USER_ID, PUBLIC_BASE_URL
```

`PUBLIC_BASE_URL` default for this repo:
```
https://raw.githubusercontent.com/<your-gh-user>/ig-publisher/main/carousels
```

## Usage

### Layout
```
carousels/
  owasp-apts/
    slide_1.png ... slide_11.png
    caption.txt
```

### Publish
```bash
# Dry run (verify URLs and caption)
python3 publish_carousel.py owasp-apts --dry-run

# Real publish
python3 publish_carousel.py owasp-apts
```

The script:
1. POSTs each slide URL to `/{ig-user-id}/media` with `is_carousel_item=true`
2. Creates a `CAROUSEL` container with all child IDs and the caption
3. Polls until `status_code=FINISHED`
4. Calls `/{ig-user-id}/media_publish` with the carousel container ID

## Limits
- Max 20 images per carousel
- Image must be JPG/PNG, max 8 MB, served over HTTPS
- 25 publishes per IG account per 24h
