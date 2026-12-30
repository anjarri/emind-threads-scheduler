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


def wait_until_finished(creation_id: str, token: str, timeout_sec: int = 180, poll_interval: int = 5) -> str:
    start = time.time()
    while time.time() - start < timeout_sec:
        res = api_request(
            "GET",
            f"/{creation_id}",
            params={"fields": "status,error_message"},
            token=token,
        )
        status = res.get("status")
        if status in ("FINISHED", "PUBLISHED"):
            return status
        if status is None:
            return "UNKNOWN"
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Threads media processing failed: {res}")
        print(f"Menunggu proses Threads... (status: {status})")
        time.sleep(poll_interval)
    raise TimeoutError("Timeout menunggu Threads memproses media.")


def _is_retryable_error(err: Exception) -> bool:
    if isinstance(err, (urllib.error.URLError, TimeoutError)):
        return True
    err_str = str(err)
    return (
        "4279009" in err_str
        or "Media Not Found" in err_str
        or "does not exist" in err_str
        or "not finished" in err_str.lower()
        or "Threads API Error 5" in err_str
    )


def _find_existing_post_id(th_user_id: str, token: str, text: str) -> str | None:
    target = (text or "")[:500].strip()
    if not target:
        return None
    try:
        res = api_request(
            "GET",
            f"/{th_user_id}/threads",
            params={"fields": "id,text,timestamp", "limit": 25},
            token=token,
        )
        for item in res.get("data", []):
            if (item.get("text") or "").strip() == target:
                return item.get("id")
    except Exception as e:
        print(f"Peringatan: gagal mengecek duplikat Post 1 di Threads: {e}")
    return None


def _find_existing_reply_id(parent_id: str, token: str, text: str, username: str | None = None) -> str | None:
    target = (text or "")[:500].strip()
    if not target or not parent_id:
        return None
    try:
        res = api_request(
            "GET",
            f"/{parent_id}/replies",
            params={"fields": "id,text,username,timestamp", "limit": 25},
            token=token,
        )
        for item in res.get("data", []):
            if username and item.get("username") and item.get("username") != username:
                continue
            if (item.get("text") or "").strip() == target:
                return item.get("id")
    except Exception as e:
        print(f"Peringatan: gagal mengecek duplikat reply di bawah {parent_id}: {e}")
    return None


def _publish_single(
    th_user_id: str,
    token: str,
    text: str = "",
    video_url: str = None,
    image_url: str = None,
    reply_to_id: str = None,
    username: str = None,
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

    retry_delays = [6, 10, 15, 20, 30] if reply_to_id else [5, 10]
    container = None
    last_err = None
    for attempt in range(len(retry_delays) + 1):
        try:
            container = api_request("POST", f"/{th_user_id}/threads", params=params, token=token)
            break
        except (RuntimeError, urllib.error.URLError, TimeoutError) as e:
            last_err = e
            if _is_retryable_error(e) and attempt < len(retry_delays):
                delay = retry_delays[attempt]
                print(f"Parent post/API belum siap di Threads, coba lagi dalam {delay} detik... (percobaan {attempt + 1})")
                time.sleep(delay)
                continue
            raise
    if container is None:
        raise last_err

    creation_id = container["id"]
    print(f"Container Threads dibuat: {creation_id}")

    if video_url or image_url:
        wait_until_finished(creation_id, token, timeout_sec=180, poll_interval=5)
    else:
        wait_until_finished(creation_id, token, timeout_sec=60, poll_interval=2)

    publish_delays = [4, 8, 12, 18, 25]
    last_pub_err = None
    for attempt in range(len(publish_delays) + 1):
        try:
            published = api_request(
                "POST",
                f"/{th_user_id}/threads_publish",
                params={"creation_id": creation_id},
                token=token,
            )
            return published["id"]
        except (RuntimeError, urllib.error.URLError, TimeoutError) as e:
            last_pub_err = e
            # Cek apakah sebenarnya sudah terpublikasi sebelum mencoba ulang
            if reply_to_id:
                existing_id = _find_existing_reply_id(reply_to_id, token, text, username=username)
            else:
                existing_id = _find_existing_post_id(th_user_id, token, text)
            if existing_id:
                print(f"Post sudah terpublikasi sebelumnya (hindari duplikat): {existing_id}")
                return existing_id

            if _is_retryable_error(e) and attempt < len(publish_delays):
                delay = publish_delays[attempt]
                print(f"Container {creation_id} belum siap dipublikasikan, coba lagi dalam {delay} detik... (percobaan {attempt + 1})")
                time.sleep(delay)
                continue
            raise
    raise last_pub_err


def upload_threads(
    token: str,
    text: str = "",
    reply_text: str = None,
    reply2_text: str = None,
    video_url: str = None,
    image_url: str = None,
    existing_post_id: str = None,
    existing_reply_id: str = None,
    existing_reply2_id: str = None,
    progress_cb=None,
) -> dict:
    if not text and not video_url and not image_url and not existing_post_id:
        raise ValueError("Harus mengisi minimal text, video_url, atau image_url")

    me = api_request("GET", "/me", params={"fields": "id,username"}, token=token)
    th_user_id = me["id"]
    username = me.get("username")
    print(f"Akun Threads terhubung: @{username or th_user_id}")

    result = {}
    if existing_post_id:
        post_id = existing_post_id
        print(f"Melanjutkan utas dari Post 1 yang sudah tayang: {post_id}")
    else:
        found_post_id = _find_existing_post_id(th_user_id, token, text)
        if found_post_id:
            post_id = found_post_id
            print(f"Post 1 sudah ada di Threads (hindari duplikat), gunakan Post ID: {post_id}")
        else:
            post_id = _publish_single(
                th_user_id=th_user_id,
                token=token,
                text=text,
                video_url=video_url,
                image_url=image_url,
                username=username,
            )
            print(f"BERHASIL tayang di Threads (Post 1)! Post ID: {post_id}")
    result["post_id"] = post_id
    if progress_cb:
        progress_cb(result)

    if reply_text:
        if existing_reply_id:
            reply_id = existing_reply_id
            print(f"Melanjutkan utas dari Post 2 yang sudah tayang: {reply_id}")
        else:
            found_reply_id = _find_existing_reply_id(post_id, token, reply_text, username=username)
            if found_reply_id:
                reply_id = found_reply_id
                print(f"Reply / Post 2 sudah ada di Threads (hindari duplikat), gunakan Post ID: {reply_id}")
            else:
                time.sleep(8)
                reply_id = _publish_single(
                    th_user_id=th_user_id,
                    token=token,
                    text=reply_text,
                    reply_to_id=post_id,
                    username=username,
                )
                print(f"BERHASIL tayang di Threads (Reply / Post 2)! Post ID: {reply_id}")
        result["reply_id"] = reply_id
        if progress_cb:
            progress_cb(result)

        if reply2_text:
            if existing_reply2_id:
                reply2_id = existing_reply2_id
                print(f"Melanjutkan utas dari Post 3 yang sudah tayang: {reply2_id}")
            else:
                found_reply2_id = _find_existing_reply_id(reply_id, token, reply2_text, username=username)
                if found_reply2_id:
                    reply2_id = found_reply2_id
                    print(f"Reply / Post 3 sudah ada di Threads (hindari duplikat), gunakan Post ID: {reply2_id}")
                else:
                    time.sleep(8)
                    reply2_id = _publish_single(
                        th_user_id=th_user_id,
                        token=token,
                        text=reply2_text,
                        reply_to_id=reply_id,
                        username=username,
                    )
                    print(f"BERHASIL tayang di Threads (Reply ke Post 2 / Post 3)! Post ID: {reply2_id}")
            result["reply2_id"] = reply2_id
            if progress_cb:
                progress_cb(result)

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
