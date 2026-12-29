import os
import sys
import json
import argparse
from datetime import datetime, timezone
from threads_upload import upload_threads


def main():
    parser = argparse.ArgumentParser(description="Jalankan antrean jadwal posting Threads (dual-post)")
    parser.add_argument("--queue", default="threads_queue.json", help="Path ke file threads_queue.json")
    parser.add_argument("--token-env", default="THREADS_TOKEN_EMIND", help="Nama env var token")
    args = parser.parse_args()

    token = os.environ.get(args.token_env)
    if not token:
        print(f"Error: {args.token_env} tidak ditemukan.", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(args.queue):
        print(f"File {args.queue} tidak ditemukan, tidak ada antrean.")
        return

    with open(args.queue, "r", encoding="utf-8") as f:
        queue = json.load(f)

    now = datetime.now(timezone.utc)
    updated = False

    for item in queue:
        if item.get("status") != "pending":
            continue
        publish_at = datetime.fromisoformat(item["publish_at"])
        if publish_at.tzinfo is None:
            publish_at = publish_at.replace(tzinfo=timezone.utc)

        if now >= publish_at:
            print(f"Memposting antrean Threads: {item.get('id', 'tanpa-id')}...")

            def on_progress(res_so_far):
                nonlocal updated
                for key in ("post_id", "reply_id", "reply2_id"):
                    if res_so_far.get(key) and item.get(key) != res_so_far[key]:
                        item[key] = res_so_far[key]
                        updated = True

            try:
                res = upload_threads(
                    token=token,
                    text=item.get("text", ""),
                    reply_text=item.get("reply_text"),
                    reply2_text=item.get("reply2_text"),
                    video_url=item.get("video_url"),
                    image_url=item.get("image_url"),
                    existing_post_id=item.get("post_id"),
                    existing_reply_id=item.get("reply_id"),
                    progress_cb=on_progress,
                )
                item["status"] = "published"
                item["post_id"] = res["post_id"]
                if res.get("reply_id"):
                    item["reply_id"] = res["reply_id"]
                if res.get("reply2_id"):
                    item["reply2_id"] = res["reply2_id"]
                item.pop("last_error", None)
                item["published_at"] = now.isoformat()
                updated = True
            except Exception as e:
                print(f"Gagal memposting {item.get('id')}: {e}", file=sys.stderr)
                item["last_error"] = str(e)
                updated = True

    if updated:
        with open(args.queue, "w", encoding="utf-8") as f:
            json.dump(queue, f, indent=2, ensure_ascii=False)
        print("threads_queue.json diperbarui.")
    else:
        print("Belum ada jadwal Threads yang jatuh tempo.")


if __name__ == "__main__":
    main()
