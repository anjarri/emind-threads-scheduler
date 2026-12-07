import os
import sys
import time
import json
import argparse
import urllib.request
import urllib.parse
import urllib.error

API_BASE = "https://graph.threads.net/v1.0"


def api_request(method: str, path: str, params: dict = None, token: str = None) -> dict:
    url = f"{API_BASE}{path}"
    query = dict(params or {})
    if token:
        query["access_token"] = token

    if method == "GET":
        url = f"{url}?{urllib.parse.urlencode(query)}"
        req = urllib.request.Request(url, method="GET")
    else:
        data = urllib.parse.urlencode(query).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Threads API Error {e.code}: {err_body}") from e


def wait_until_finished(creation_id: str, token: str, timeout_sec: int = 180):
    start = time.time()
    while time.time() - start < timeout_sec:
        res = api_request(
            "GET",
            f"/{creation_id}",
            params={"fields": "status,error_message"},
            token=token,
        )
        status = res.get("status")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Threads media processing failed: {res}")
        print(f"Menunggu proses Threads... (status: {status})")
        time.sleep(5)
    raise TimeoutError("Timeout menunggu Threads memproses media.")


def upload_threads(
    token: str,
    text: str = "",
    video_url: str = None,
    image_url: str = None,
) -> str:
    if not text and not video_url and not image_url:
        raise ValueError("Harus mengisi minimal text, video_url, atau image_url")

    me = api_request("GET", "/me", params={"fields": "id,username"}, token=token)
    th_user_id = me["id"]
    print(f"Akun Threads terhubung: @{me.get('username', th_user_id)}")

    params = {}
    if text:
        params["text"] = text[:500]
    if video_url:
        params["media_type"] = "VIDEO"
        params["video_url"] = video_url
    elif image_url:
        params["media_type"] = "IMAGE"
        params["image_url"] = image_url
    else:
        params["media_type"] = "TEXT"

    container = api_request("POST", f"/{th_user_id}/threads", params=params, token=token)
    creation_id = container["id"]
    print(f"Container Threads dibuat: {creation_id}")

    if video_url or image_url:
        wait_until_finished(creation_id, token)

    published = api_request(
        "POST",
        f"/{th_user_id}/threads_publish",
        params={"creation_id": creation_id},
        token=token,
    )
    post_id = published["id"]
    print(f"BERHASIL tayang di Threads! Post ID: {post_id}")
    return post_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload postingan/video ke Threads via Meta Threads Graph API")
    parser.add_argument("--video-url", help="URL publik HTTPS video MP4")
    parser.add_argument("--image-url", help="URL publik HTTPS gambar JPG/PNG")
    parser.add_argument("--text", default="", help="Teks Threads (maks 500 karakter)")
    parser.add_argument("--token-env", default="THREADS_TOKEN_EMIND", help="Nama env var token")
    args = parser.parse_args()

    token = os.environ.get(args.token_env)
    if not token:
        print(f"Error: Environment variable {args.token_env} tidak ditemukan.", file=sys.stderr)
        sys.exit(1)

    upload_threads(
        token=token,
        text=args.text,
        video_url=args.video_url,
        image_url=args.image_url,
    )
