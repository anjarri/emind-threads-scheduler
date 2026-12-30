import os
import sys
import json
import argparse
from datetime import datetime, timezone
from threads_upload import upload_threads


def save_queue(queue_path: str, queue: list):
    with open(queue_path, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)


def _content_signature(item: dict) -> tuple[str, str, str]:
    return (
        (item.get("text") or "").strip(),
        (item.get("reply_text") or "").strip(),
        (item.get("reply2_text") or "").strip(),
    )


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

    published_ids = {
        item.get("id")
        for item in queue
        if item.get("status") == "published" and item.get("id")
    }
    published_signatures = {
        _content_signature(item)
        for item in queue
        if item.get("status") == "published" and (item.get("text") or "").strip()
    }

    for item in queue:
        if item.get("status") != "pending":
            continue

        item_id = item.get("id")
        sig = _content_signature(item)
        if (item_id and item_id in published_ids) or (sig[0] and sig in published_signatures):
            print(f"Melewati antrean duplikat yang sudah pernah tayang: {item_id or 'tanpa-id'}")
            item["status"] = "skipped_duplicate"
            item["last_error"] = "Skipped: duplicate of an already published item in queue."
            updated = True
            save_queue(args.queue, queue)
            continue

        publish_at = datetime.fromisoformat(item["publish_at"])
        if publish_at.tzinfo is None:
            publish_at = publish_at.replace(tzinfo=timezone.utc)

        if now >= publish_at:
            print(f"Memposting antrean Threads: {item_id or 'tanpa-id'}...")

            def on_progress(res_so_far):
                nonlocal updated
                changed = False
                for key in ("post_id", "reply_id", "reply2_id"):
                    if res_so_far.get(key) and item.get(key) != res_so_far[key]:
                        item[key] = res_so_far[key]
                        changed = True
                if changed:
                    updated = True
                    save_queue(args.queue, queue)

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
                    existing_reply2_id=item.get("reply2_id"),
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
                if item_id:
                    published_ids.add(item_id)
                if sig[0]:
                    published_signatures.add(sig)
                updated = True
                save_queue(args.queue, queue)
            except Exception as e:
                print(f"Gagal memposting {item_id}: {e}", file=sys.stderr)
                item["last_error"] = str(e)
                updated = True
                save_queue(args.queue, queue)

    if updated:
        save_queue(args.queue, queue)
        print("threads_queue.json diperbarui.")
    else:
        print("Belum ada jadwal Threads yang jatuh tempo.")


if __name__ == "__main__":
    main()
