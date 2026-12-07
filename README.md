# emind-threads-scheduler

Scheduler otomatis untuk posting Threads `@emind.indonesia` (`@emind.idn`) menggunakan Meta Threads Graph API dan GitHub Actions.

## Setup Secret (Wajib 1x)
Buka **Settings → Secrets and variables → Actions → New repository secret**, lalu tambahkan:
- **Name:** `THREADS_TOKEN_EMIND`
- **Secret:** Token Meta Threads API untuk akun `@emind.idn`

## Cara Kerja
- Antrean jadwal disimpan di `threads_queue.json` (zona waktu `+07:00` WIB).
- File video disimpan di `assets/` dan diakses via `https://raw.githubusercontent.com/anjarri/emind-threads-scheduler/main/assets/<file>.mp4`.
- Workflow `.github/workflows/threads_schedule.yml` berjalan otomatis setiap jam (`cron: "0 * * * *"`) dan juga bisa dijalankan manual lewat `workflow_dispatch`.
