import os
import sys
import json
import re
import argparse
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))
SLOT_HOURS_WIB = [7, 12, 19]

BOOKS = [
    {
        "slug": "deep-work",
        "title": "Deep Work",
        "link": "s.shopee.co.id/2qWfkMFIUL",
        "theme": "fokus mendalam, kerja tanpa distraksi, ketenangan berkarya",
    },
    {
        "slug": "mindset",
        "title": "Mindset",
        "link": "s.shopee.co.id/gSBAYxWa6",
        "theme": "pola pikir bertumbuh, belajar dari kesalahan, menurunkan ego",
    },
    {
        "slug": "indistractable",
        "title": "Indistractable",
        "link": "s.shopee.co.id/2qWfkIhegb",
        "theme": "mengelola pemicu distraksi internal, jeda sebelum impuls, kendali perhatian",
    },
    {
        "slug": "digital-minimalism",
        "title": "Digital Minimalism",
        "link": "s.shopee.co.id/1LhrxeJvvy",
        "theme": "mengurangi kebisingan layar, hening, kehadiran penuh tanpa notifikasi",
    },
    {
        "slug": "bodo-amat",
        "title": "Sebuah Seni untuk Bersikap Bodo Amat",
        "link": "s.shopee.co.id/1BORlcrzAD",
        "theme": "memilih hal yang layak dipedulikan, menjaga energi mental, batas sehat",
    },
    {
        "slug": "meaning",
        "title": "Man's Search for Meaning",
        "link": "s.shopee.co.id/5VXQvhSt20",
        "theme": "menemukan makna di tengah ujian, ketangguhan batin, arah hidup",
    },
    {
        "slug": "psychology-money",
        "title": "The Psychology of Money",
        "link": "s.shopee.co.id/2VtpLyA18Y",
        "theme": "rasa cukup, ketenangan finansial, berhenti membandingkan gaya hidup",
    },
    {
        "slug": "atomic-habits",
        "title": "Atomic Habits",
        "link": "s.shopee.co.id/5qAHJkNskk",
        "theme": "kebiasaan kecil harian, menata lingkungan, konsistensi tanpa mengandalkan motivasi",
    },
    {
        "slug": "filosofi-teras",
        "title": "Filosofi Teras",
        "link": "s.shopee.co.id/9Kk9UaDWLO",
        "theme": "dikotomi kendali, ketenangan emosi, tidak cemas soal hal di luar kendali",
    },
]


def _pick_next_books(queue: list, count: int) -> list[dict]:
    """Pilih buku secara bergiliran berdasarkan yang paling lama tidak dipakai."""
    last_used_idx = {b["slug"]: -1 for b in BOOKS}
    for idx, item in enumerate(queue):
        reply2 = item.get("reply2_text") or ""
        item_id = item.get("id") or ""
        for b in BOOKS:
            if b["link"] in reply2 or b["slug"] in item_id:
                last_used_idx[b["slug"]] = idx

    ordered = sorted(BOOKS, key=lambda b: last_used_idx[b["slug"]])
    picked = []
    for i in range(count):
        picked.append(ordered[i % len(ordered)])
    return picked


def _next_slots(queue: list, count: int, now_wib: datetime) -> list[datetime]:
    """Tentukan slot jadwal berikutnya (07:00, 12:00, 19:00 WIB) yang belum terisi."""
    existing_iso = set()
    latest_dt = now_wib
    for item in queue:
        try:
            dt = datetime.fromisoformat(item["publish_at"]).astimezone(WIB)
            existing_iso.add(dt.replace(second=0, microsecond=0).isoformat())
            if item.get("status") == "pending" and dt > latest_dt:
                latest_dt = dt
        except Exception:
            pass

    slots = []
    cursor_date = max(now_wib.date(), latest_dt.date())
    min_dt = now_wib + timedelta(minutes=10)

    while len(slots) < count:
        for hour in SLOT_HOURS_WIB:
            candidate = datetime(
                cursor_date.year, cursor_date.month, cursor_date.day,
                hour, 0, 0, tzinfo=WIB
            )
            if candidate < min_dt:
                continue
            key = candidate.replace(second=0, microsecond=0).isoformat()
            if key in existing_iso:
                continue
            slots.append(candidate)
            existing_iso.add(key)
            if len(slots) >= count:
                break
        cursor_date += timedelta(days=1)

    return slots


def _call_gemini(api_key: str, prompt: str, model: str = "gemini-3.5-flash-lite") -> list[dict]:
    import time
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "responseMimeType": "application/json",
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    delays = [5, 10, 20]
    last_err = None
    for attempt in range(len(delays) + 1):
        req = urllib.request.Request(
            url,
            data=body_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return json.loads(text)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            last_err = RuntimeError(f"Gemini API Error {e.code}: {err_body}")
            if e.code in (429, 500, 502, 503, 504) and attempt < len(delays):
                time.sleep(delays[attempt])
                continue
            raise last_err from e
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            if attempt < len(delays):
                time.sleep(delays[attempt])
                continue
            raise
    raise last_err


def _slugify(value: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return s[:36] or "post"


def generate_batch(queue_path: str, api_key: str, min_pending: int = 3, target_pending: int = 6) -> int:
    if os.path.exists(queue_path):
        with open(queue_path, "r", encoding="utf-8") as f:
            queue = json.load(f)
    else:
        queue = []

    pending_count = sum(1 for item in queue if item.get("status") == "pending")
    if pending_count >= min_pending:
        print(f"Autopilot: masih ada {pending_count} antrean pending (>= {min_pending}), tidak perlu generate.")
        return 0

    need = max(1, target_pending - pending_count)
    now_wib = datetime.now(WIB)
    slots = _next_slots(queue, need, now_wib)
    books = _pick_next_books(queue, need)

    recent_texts = [
        (item.get("text") or "").strip()
        for item in queue[-18:]
        if (item.get("text") or "").strip()
    ]
    existing_ids = {item.get("id") for item in queue if item.get("id")}
    existing_texts = {(item.get("text") or "").strip().lower() for item in queue if item.get("text")}

    specs = []
    for idx, (slot, book) in enumerate(zip(slots, books), start=1):
        specs.append({
            "index": idx,
            "publish_at": slot.isoformat(),
            "book_title": book["title"],
            "book_slug": book["slug"],
            "book_link": book["link"],
            "theme": book["theme"],
        })

    prompt = f"""Kamu adalah penulis konten psikologi harian & produktivitas untuk akun Threads @avrillio.elio (bahasa Indonesia santai, membumi, tajam, tanpa klise AI).

Tugas: Buat {need} utas Threads baru (masing-masing 3 post berantai: text, reply_text, reply2_text) sesuai daftar spesifikasi berikut:
{json.dumps(specs, indent=2, ensure_ascii=False)}

Aturan WAJIB:
1. "text" (Post 1): 1 kalimat atau rumus psikologi/kehidupan yang tajam, mudah diingat, relatable, TANPA link dan TANPA hashtag. Bisa berbentuk rumus ringkas seperti "(A + B) × C = D." atau pernyataan reflektif 1-2 kalimat pendek. Maksimal 220 karakter.
2. "reply_text" (Post 2): Penjelasan praktis & membumi dalam 2-3 kalimat (maksimal 380 karakter). Jangan pakai pola klise AI ("bukan X tapi Y", "jujur aja", "di era modern").
3. "reply2_text" (Post 3): Kalimat pengantar natural ke buku yang tercantum di spesifikasi, diakhiri baris baru dan link persis seperti di spesifikasi (tanpa https://). Maksimal 260 karakter.
4. DILARANG mengulang atau memparafrase Post 1 yang sudah pernah tayang berikut:
{json.dumps(recent_texts, indent=2, ensure_ascii=False)}

Kembalikan HANYA JSON array berisi {need} objek dengan key persis:
"index", "topic_slug", "text", "reply_text", "reply2_text"."""

    generated = _call_gemini(api_key, prompt)
    if not isinstance(generated, list):
        raise ValueError("Respons Gemini bukan JSON array.")

    added = 0
    for spec, gen in zip(specs, generated):
        text = (gen.get("text") or "").strip()
        reply_text = (gen.get("reply_text") or "").strip()
        reply2_text = (gen.get("reply2_text") or "").strip()

        if not text or not reply_text or not reply2_text:
            continue
        if len(text) > 480 or len(reply_text) > 480 or len(reply2_text) > 480:
            continue
        if text.lower() in existing_texts:
            continue
        if spec["book_link"] not in reply2_text:
            reply2_text = f"{reply2_text}\n{spec['book_link']}"
            if len(reply2_text) > 480:
                continue

        date_tag = spec["publish_at"][:10].replace("-", "")
        topic_slug = _slugify(gen.get("topic_slug") or spec["book_slug"])
        base_id = f"threads-auto-{spec['book_slug']}-{topic_slug}-{date_tag}"
        item_id = base_id
        suffix = 1
        while item_id in existing_ids:
            suffix += 1
            item_id = f"{base_id}-{suffix}"

        queue.append({
            "id": item_id,
            "text": text,
            "reply_text": reply_text,
            "reply2_text": reply2_text,
            "publish_at": spec["publish_at"],
            "status": "pending",
        })
        existing_ids.add(item_id)
        existing_texts.add(text.lower())
        added += 1

    if added > 0:
        with open(queue_path, "w", encoding="utf-8") as f:
            json.dump(queue, f, indent=2, ensure_ascii=False)
        print(f"Autopilot: berhasil menambahkan {added} utas baru ke {queue_path}.")
    else:
        print("Autopilot: tidak ada utas baru yang lolos validasi.")
    return added


def main():
    parser = argparse.ArgumentParser(description="Autopilot generator antrean Threads @avrillio.elio")
    parser.add_argument("--queue", default="threads_queue.json", help="Path ke threads_queue.json")
    parser.add_argument("--min-pending", type=int, default=3, help="Generate jika pending < nilai ini")
    parser.add_argument("--target-pending", type=int, default=6, help="Target jumlah pending setelah generate")
    parser.add_argument("--api-key-env", default="GEMINI_API_KEY", help="Nama env var Gemini API key")
    args = parser.parse_args()

    api_key = os.environ.get(args.api_key_env)
    if not api_key:
        print(f"Autopilot dilewati: {args.api_key_env} belum diset.")
        return

    generate_batch(
        queue_path=args.queue,
        api_key=api_key,
        min_pending=args.min_pending,
        target_pending=args.target_pending,
    )


if __name__ == "__main__":
    main()
