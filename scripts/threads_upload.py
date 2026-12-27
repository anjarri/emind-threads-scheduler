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


def _publish_single(
    th_user_id: str,
    token: str,
    text: str = "",
    video_url: str = None,
    image_url: str = None,
    reply_to_id: str = None,
) -> str:
    params = {}
    if text:
        params["text"] = text[:500]
    if reply_to_id:
        params["reply_to_id"] = reply_to_id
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
    return published["id"]


def upload_threads(
    token: str,
    text: str = "",
    reply_text: str = None,
    reply2_text: str = None,
    video_url: str = None,
    image_url: str = None,
) -> dict:
    if not text and not video_url and not image_url:
        raise ValueError("Harus mengisi minimal text, video_url, atau image_url")

    me = api_request("GET", "/me", params={"fields": "id,username"}, token=token)
    th_user_id = me["id"]
    print(f"Akun Threads terhubung: @{me.get('username', th_user_id)}")

    post_id = _publish_single(
        th_user_id=th_user_id,
        token=token,
        text=text,
        video_url=video_url,
        image_url=image_url,
    )
    print(f"BERHASIL tayang di Threads (Post 1)! Post ID: {post_id}")

    result = {"post_id": post_id}
    if reply_text:
        time.sleep(2)
        reply_id = _publish_single(
            th_user_id=th_user_id,
            token=token,
            text=reply_text,
            reply_to_id=post_id,
        )
        print(f"BERHASIL tayang di Threads (Reply / Post 2)! Post ID: {reply_id}")
        result["reply_id"] = reply_id

        if reply2_text:
            time.sleep(2)
            reply2_id = _publish_single(
                th_user_id=th_user_id,
                token=token,
                text=reply2_text,
                reply_to_id=reply_id,
            )
            print(f"BERHASIL tayang di Threads (Reply ke Post 2 / Post 3)! Post ID: {reply2_id}")
            result["reply2_id"] = reply2_id

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Upload postingan teks / utas ke Threads via Meta Threads Graph API")
    parser.add_argument("--text", default="", help="Teks Post 1 Threads (maks 500 karakter)")
    parser.add_argument("--reply-text", default="", help="Teks Reply / Post 2 Threads (maks 500 karakter)")
    parser.add_argument("--reply2-text", default="", help="Teks Reply ke Post 2 / Post 3 Threads (maks 500 karakter)")
    parser.add_argument("--video-url", help="Opsional: URL publik HTTPS video MP4")
    parser.add_argument("--image-url", help="Opsional: URL publik HTTPS gambar JPG/PNG")
    parser.add_argument("--token-env", default="THREADS_TOKEN_EMIND", help="Nama env var token")
    args = parser.parse_args()

    token = os.environ.get(args.token_env)
    if not token:
        print(f"Error: Environment variable {args.token_env} tidak ditemukan.", file=sys.stderr)
        sys.exit(1)

    upload_threads(
        token=token,
        text=args.text,
        reply_text=args.reply_text or None,
        reply2_text=args.reply2_text or None,
        video_url=args.video_url,
        image_url=args.image_url,
    )
