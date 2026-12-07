# emind-threads-scheduler

Scheduler otomatis untuk posting **Dual Post teks promosi** Threads `@emind.indonesia` (`@emind.idn`) menggunakan Meta Threads Graph API dan GitHub Actions (tanpa video).

## Setup Secret (Wajib 1x)
Buka **Settings → Secrets and variables → Actions → New repository secret**, lalu tambahkan:
- **Name:** `THREADS_TOKEN_EMIND`
- **Secret:** Token Meta Threads API untuk akun `@emind.idn`

## Format Antrean (`threads_queue.json`)
- `text`: Post 1 (teks promosi reflektif, tanpa link & tanpa hashtag, maks 500 karakter).
- `reply_text`: Post 2 (balasan ke Post 1 berisi link video YouTube Shorts langsung + 1 link Shopee Affiliate `s.shopee.co.id/...` tanpa menyebut nama produk).
- `publish_at`: Jadwal tayang ISO-8601 (`+07:00` WIB).
- Workflow `.github/workflows/threads_schedule.yml` berjalan otomatis setiap jam (`cron: "0 * * * *"`) dan juga bisa dijalankan manual lewat `workflow_dispatch`.
