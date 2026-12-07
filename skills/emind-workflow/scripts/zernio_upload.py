import os
import sys
import json
import argparse
import mimetypes
import urllib.request
import urllib.error

API_BASE = "https://zernio.com/api/v1"


def zernio_request(method: str, path: str, api_key: str, payload: dict = None) -> dict:
    url = f"{API_BASE}{path}"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "ig-scheduler-zernio/1.0",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Zernio API Error {e.code}: {err_body}") from e


def upload_local_media(api_key: str, file_path: str) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File lokal tidak ditemukan: {file_path}")

    filename = os.path.basename(file_path)
    content_type, _ = mimetypes.guess_type(file_path)
    if not content_type:
        content_type = "video/mp4" if filename.lower().endswith(".mp4") else "image/jpeg"
    size = os.path.getsize(file_path)

    presign = zernio_request(
        "POST",
        "/media/presign",
        api_key,
        payload={"filename": filename, "contentType": content_type, "size": size},
    )
    upload_url = presign["uploadUrl"]
    public_url = presign["publicUrl"]

    with open(file_path, "rb") as f:
        data = f.read()

    put_req = urllib.request.Request(
        upload_url,
        data=data,
        headers={"Content-Type": content_type},
        method="PUT",
    )
    try:
        with urllib.request.urlopen(put_req, timeout=300) as resp:
            if resp.status not in (200, 201, 204):
                raise RuntimeError(f"PUT upload gagal dengan status {resp.status}")
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Upload storage error {e.code}: {err_body}") from e

    print(f"File lokal {filename} berhasil diupload ke Zernio.")
    return public_url


def get_active_accounts(api_key: str, target_platforms: list[str] = None) -> list[dict]:
    res = zernio_request("GET", "/accounts", api_key)
    accounts = res.get("accounts", [])
    selected = []
    seen_platforms = set()

    for acc in accounts:
        if not acc.get("isActive", True):
            continue
        platform = acc.get("platform")
        if target_platforms and platform not in target_platforms:
            continue
        if platform in seen_platforms:
            continue
        selected.append(acc)
        seen_platforms.add(platform)

    return selected


def upload_zernio(
    api_key: str,
    caption: str = "",
    video_url: str = None,
    image_url: str = None,
    thumbnail_url: str = None,
    target_platforms: list[str] = None,
    scheduled_for: str = None,
    timezone_str: str = "Asia/Jakarta",
    privacy_level: str = "PUBLIC_TO_EVERYONE",
) -> dict:
    if not video_url and not image_url:
        raise ValueError("Harus mengisi video_url atau image_url")

    if target_platforms is None:
        target_platforms = ["instagram", "tiktok"]

    accounts = get_active_accounts(api_key, target_platforms)
    if not accounts:
        raise RuntimeError(f"Tidak ada akun aktif di Zernio untuk platform: {target_platforms}")

    found_platforms = [a["platform"] for a in accounts]
    print(f"Akun Zernio terhubung: {', '.join(f'{a['platform']}(@{a.get('username', a['_id'])})' for a in accounts)}")

    media_items = []
    if video_url:
        v_item = {"type": "video", "url": video_url}
        if thumbnail_url:
            v_item["thumbnail"] = thumbnail_url
        media_items.append(v_item)
    else:
        media_items.append({"type": "image", "url": image_url})

    platforms_payload = []
    for acc in accounts:
        plat = acc["platform"]
        entry = {"platform": plat, "accountId": acc["_id"]}
        if plat == "instagram" and thumbnail_url:
            entry["platformSpecificData"] = {"instagramThumbnail": thumbnail_url}
        elif plat == "tiktok":
            ts = {
                "privacy_level": privacy_level,
                "allow_comment": True,
                "allow_duet": True,
                "allow_stitch": True,
                "content_preview_confirmed": True,
                "express_consent_given": True,
            }
            if thumbnail_url:
                ts["video_cover_image_url"] = thumbnail_url
            entry["platformSpecificData"] = {"tiktokSettings": ts}
        platforms_payload.append(entry)

    payload = {
        "content": caption,
        "mediaItems": media_items,
        "platforms": platforms_payload,
    }

    if scheduled_for:
        payload["scheduledFor"] = scheduled_for
        payload["timezone"] = timezone_str
    else:
        payload["publishNow"] = True

    if "tiktok" in found_platforms:
        payload["tiktokSettings"] = platforms_payload[found_platforms.index("tiktok")]["platformSpecificData"]["tiktokSettings"]

    result = zernio_request("POST", "/posts", api_key, payload=payload)
    post = result.get("post", result)
    post_id = post.get("_id") or post.get("id")
    print(f"BERHASIL dikirim ke Zernio! Post ID: {post_id}")
    return post


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jadwalkan Video/Foto ke Instagram & TikTok via Zernio API")
    parser.add_argument("--video", help="Path file video lokal (.mp4) untuk diupload ke storage Zernio")
    parser.add_argument("--video-url", help="URL publik HTTPS video MP4")
    parser.add_argument("--image-url", help="URL publik HTTPS gambar JPG/PNG")
    parser.add_argument("--thumbnail", help="Path file thumbnail lokal (.jpg/.png) untuk cover Instagram & TikTok")
    parser.add_argument("--thumbnail-url", help="URL publik HTTPS thumbnail (.jpg/.png)")
    parser.add_argument("--caption", default="", help="Caption dan hashtag")
    parser.add_argument(
        "--platforms",
        nargs="+",
        default=["instagram", "tiktok"],
        help="Target platform (default: instagram tiktok)",
    )
    parser.add_argument("--scheduled-for", help="Jadwal ISO-8601 (mis. 2026-12-17T17:00:00+07:00)")
    parser.add_argument("--publish-now", action="store_true", help="Publish langsung tanpa jadwal (default: wajib pakai --scheduled-for)")
    parser.add_argument("--timezone", default="Asia/Jakarta", help="Timezone untuk scheduled-for")
    parser.add_argument("--key-env", default="ZERNIO_API_KEY", help="Nama env var Zernio API key")
    args = parser.parse_args()

    api_key = os.environ.get(args.key_env)
    if not api_key:
        print(f"Error: Environment variable {args.key_env} tidak ditemukan.", file=sys.stderr)
        sys.exit(1)

    if not args.scheduled_for and not args.publish_now:
        print("Error: Wajib isi --scheduled-for (mis. 2026-12-17T17:00:00+07:00). Gunakan --publish-now jika memang ingin langsung tayang.", file=sys.stderr)
        sys.exit(1)

    video_url = args.video_url
    if args.video:
        video_url = upload_local_media(api_key, args.video)

    thumb_url = args.thumbnail_url
    if args.thumbnail:
        thumb_url = upload_local_media(api_key, args.thumbnail)

    upload_zernio(
        api_key=api_key,
        caption=args.caption,
        video_url=video_url,
        image_url=args.image_url,
        thumbnail_url=thumb_url,
        target_platforms=args.platforms,
        scheduled_for=None if args.publish_now else args.scheduled_for,
        timezone_str=args.timezone,
    )
