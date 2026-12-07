---
name: emind-workflow
description: 'End-to-end production workflow untuk konten video Seamless Loop @emind.indonesia: penulisan naskah loop (yt-script + humanizer), render video vertikal 9:16 (emind-motion Opsi A + thumbnail terpisah), paket SEO YouTube, Instagram, TikTok & Threads, serta upload YouTube resmi (yt_upload.py), promosi Dual Post Threads via GitHub Actions (emind-threads-scheduler), dan penjadwalan Instagram & TikTok via Zernio.'
---
# EMIND WORKFLOW (End-to-End SOP — Standar Utama Seamless Loop)

Gunakan skill ini saat membuat konten baru untuk **@emind.indonesia** dari topik sampai tayang. **Semua konten utama wajib berformat *Seamless Loop*** (kecuali pengguna secara eksplisit meminta format non-loop). Ikuti 3 tahap berurutan ini dan **jangan melompat ke tahap berikutnya sebelum pengguna memberi konfirmasi/aset**.

---

## Tahap 1: Topik → Naskah Loop Siap Baca (Tunggu Voiceover)
1. **Profil Suara & Audit `@emind.indonesia`:**
   - **Gaya tutur:** Tenang, reflektif, jernih, langsung ke inti, dan selalu terdengar seperti penutur asli (*native speaker*) bahasa Indonesia (sapaan *"kamu"*, kalimat pendek-menengah ~150 kata/menit, transisi lisan seperti *"Padahal..."*, *"Soalnya..."*, *"Masalahnya..."*, *"Makanya..."*; tanpa pembukaan klise, hiperbola, atau terjemahan kaku).
   - **3 Pilar Konten:** Pisahkan tegas antara *Fakta Psikologi* (mekanisme internal/bias kognitif), *Trik & Taktik* (strategi komunikasi & pertahanan manipulasi), dan *Gimana Kalau?* (eksperimen pikiran ekstrem).
   - **Penutup Wajib Seamless Loop:** Kalimat penutup **tidak** memakai pertanyaan diskusi terpisah, melainkan dibuat menggantung dan menyambung langsung ke kalimat pembuka (mis. `"...coba tanya ke diri sendiri..."` → `"Kenapa barang yang kamu idam-idamkan..."`).
2. **Proses internal (jangan ditampilkan):** Susun dan uji hook dengan `hookscore.py` (`yt-script`), lalu bersihkan gaya bahasa AI dengan `humanizer` (natural dibacakan, bebas pola klise dan *em-dash* `—`).
3. **Output Tahap 1:** Tampilkan **hanya teks naskah siap baca di dalam satu blok kode (` ```text ... ``` `) agar bisa langsung disalin satu klik** (bersih, tanpa panel skor `hookscore.py`, tanpa catatan pengujian). Lalu tunggu pengguna mengirimkan file voiceover.

---

## Tahap 2: Voiceover → Video Loop + Thumbnail Terpisah + SEO (Jangan Upload Dulu)
Begitu pengguna mengirim file voiceover:
1. **Render Video Seamless Loop (`emind-motion` Opsi A — Interaktif, Responsif, & Bebas Stutter):**
   - Palet: Deep Slate `#0F172A`, Off-White `#F8FAFC`, aksen tunggal Teal `#2DD4BF` (serta `#14B8A6` pada maks 1 adegan **kejutan inversi terang Dialek B** berdurasi ~1,8–2 detik).
   - **Gaya Gerak Interaktif & Halus (Wajib — Jangan Lambat/Lesu!):** Pengguna menyukai visual yang **interaktif, dinamis, dan langsung bereaksi tepat pada kata kunci** (mis. sinyal merambat, toggle/selector mengunci, gelombang riak, *stagger cascade*, *ghost trail* pada objek cepat). Jangan memperlambat animasi menjadi lamban; agar gerak cepat tetap mulus tanpa efek *ngejut-ngejut* (stutter): (a) gunakan `easeOutQuart` / `easeOutQuint` (`0,55–0,85 detik`, responsif di awal lalu melambat mulus tanpa berhenti patah di tengah), (b) beri transformasi `zoom` kamera **independen pada `<g>` masing-masing adegan** (jangan mereset satu zoom global bersama saat transisi), dan (c) gunakan `clipPath`/masker halus untuk elemen yang bergulir tanpa teleportasi modulo (`%`) kasar.
   - **Visual Loop (Wajib):** **Jangan** taruh thumbnail di `Frame 0` video (agar tidak berkedip saat video mengulang). Keadaan akhir `g_last` (`Frame N-1`) harus di-*morph* mulus berdurasi `≥1,4 detik` dan dikunci agar identik dengan `Frame 0` (`camZoom = 1.000`, fase periodik siklik dengan turunan kontinu, header & objek kembali ke posisi awal).
   - **Audio Loop (Wajib):** `silencedetect` → `cues.json`, musik orisinal bebas lisensi sesuai pilar dari `emind-motion/scripts/soundtrack_presets.py` (**Fakta Psikologi** `96 BPM` cerah-penasaran, **Trik & Taktik** `108 BPM` tajam-taktis, atau **Gimana Kalau?** `102 BPM` eksploratif — bertempo semangat, tidak lesu), dikunci bar-nya dan di-*crossfade* melingkar (`[N : N+XF]` ke `[0 : XF]`), dengan *ducking* melingkar ~55% di bawah vokal, jeda akhir + awal setara jeda antarkalimat agar sambungan bebas klik, SFX sintetis pada anchor kata kunci, serta normalisasi EBU R128 (`-16 LUFS`).
   - QA wajib: `ffprobe`, `ebur128`, verifikasi selisih piksel `Frame 0` vs `Frame N-1`, dan contact sheet frame dari MP4 final.
2. **Rule Konsistensi Thumbnail Terpisah (`1080x1920`, `.jpg` & `.png`):**
   - **Latar:** `#0F172A` + radial glow `#2DD4BF` (opasitas ~0.42) + lingkaran putus-putus tipis `#475569`.
   - **Pill Kategori (`y~225`):** Outline `#2DD4BF` rounded pill, teks `Space Mono` bold uppercase (sesuai pilar: `TRIK & TAKTIK`, `FAKTA PSIKOLOGI`, atau `GIMANA KALAU?`).
   - **Headline 2 Baris:** Baris 1 `#F8FAFC` (`Plus Jakarta Sans` ExtraBold `94px`), baris 2 `#2DD4BF` (`104px`), diikuti garis pemisah tipis `#64748B` (`y~542`).
   - **Ilustrasi Metafora Utama (`y~620–1290`):** Satu metafora objek fisik hero yang bersih tanpa elemen bertumpuk, dilengkapi bayangan lantai elips teal samar. **DILARANG KERAS menggunakan gambar/siluet kepala MAUPUN gambar otak untuk thumbnail!** Selalu gunakan metafora objek fisik non-anatomi yang kreatif dan tegas (mis. megafon, timbangan, lensa/prisma optik, kompas, jam pasir, kunci, garpu tala, baterai, pintu, dll.). *(Siluet kepala profil anatomis dari `emind-motion` hanya boleh dipakai sesekali di dalam adegan video bila benar-benar dibutuhkan).*
   - **Footer:** Sub-hook singkat (`y~1435`, putih + aksen teal) dan watermark `@emind.indonesia` (`y~1505`, `Space Mono` `#64748B`).
3. **Output Tahap 2:** Tampilkan **hasil lengkap** untuk dicek pengguna:
   - File video MP4 final + gambar thumbnail terpisah (`JPG`/`PNG`) + project ZIP.
   - Paket **SEO YouTube Shorts** (Judul, Deskripsi + timestamps, Tags, Playlist) dan **SEO Instagram Reels & TikTok** (Caption + Hashtags).
   - **JANGAN langsung upload.** Tunggu pengguna mengecek dan memberi persetujuan.

---

## Tahap 3: Persetujuan → Upload & Jadwalkan (Wajib Terjadwal, Bukan Langsung Post)
Hanya setelah pengguna menyetujui hasil Tahap 2 dan meminta lanjut upload (semua upload wajib **dijadwalkan** sesuai tanggal/jam `+07:00` WIB yang disepakati, bukan langsung post):
1. **YouTube dulu (`yt-auto-upload` — API Resmi YouTube Data API v3):**
   - Jalankan `python3 /home/antigravity/.gemini/skills/yt-auto-upload/scripts/yt_upload.py --video <mp4> --meta <meta.json> --thumbnail <thumb.jpg> --publish-at "<ISO8601_+07:00>"` untuk mengunggah MP4, memasang thumbnail kustom, dan menjadwalkan tayang otomatis (`status.publishAt`).
   - Ambil **URL video/Shorts resminya** (`https://youtube.com/shorts/<video_id>` / `https://youtu.be/<video_id>`) dan laporkan link YouTube Studio.
   - **Selain itu, tetap upload file thumbnail (`.jpg`/`.png`) ke folder Google Drive `1DPGqy_Tk2jcJUWiBm8NhphAsWkxornPA`** (`gdrive upload <thumb> --parent 1DPGqy_Tk2jcJUWiBm8NhphAsWkxornPA`, URL: `https://drive.google.com/drive/u/0/folders/1DPGqy_Tk2jcJUWiBm8NhphAsWkxornPA`) sebagai cadangan manual dari HP.
2. **Threads (`anjarri/emind-threads-scheduler` — Dual Post teks promosi, TANPA video):**
   - **Jangan memposting video di Threads.** Gunakan format **Dual Post (2 post berbalas)** mengikuti aturan `emind-thread-psikologi` (sapaan *kamu/aku*, 0 hashtag, maks 500 karakter/post):
     - **Post 1 (`text`):** Teks promosi singkat & reflektif tentang inti topik (**dilarang menaruh link di Post 1**).
     - **Post 2 (`reply_text`):** Balasan berisi **link video YouTube Shorts langsung** (`https://youtube.com/shorts/<video_id>`, tanpa link channel) **dan 1 link Shopee Affiliate** yang paling relevan dari daftar di `emind-thread-psikologi` (format `s.shopee.co.id/...` tanpa `https://`, dan **produk tidak boleh disebut namanya**).
   - Tambahkan entri ke `threads_queue.json` di repo **`anjarri/emind-threads-scheduler`** dengan jadwal `+07:00` WIB, lalu `git commit` dan `git push` ke `main`.
3. **Instagram & TikTok (`Zernio API` — `ZERNIO_API_KEY`):**
   - Jalankan `python3 /home/antigravity/.gemini/skills/emind-workflow/scripts/zernio_upload.py --video <mp4> --thumbnail <thumb.jpg> --caption "<caption_ig_tiktok>" --scheduled-for "<ISO8601_+07:00>"` (upload MP4 + thumbnail `.jpg` lokal via `POST /v1/media/presign` → `PUT`, lalu menjadwalkan ke `instagram` lengkap dengan `instagramThumbnail` dan `tiktok` `@emind.idn` lengkap dengan `tiktokSettings.video_cover_image_url` melalui `POST https://zernio.com/api/v1/posts`, `timezone: Asia/Jakarta`). Tidak perlu push Instagram ke GitHub.

---

## Aturan Wajib: Belajar dari Setiap Revisi
Setiap kali pengguna meminta revisi atau memberi koreksi (baik pada naskah, gaya visual, bentuk ilustrasi, thumbnail, audio, maupun alur upload):
1. **Perbaiki asetnya** sampai disetujui pengguna.
2. **Catat pelajaran baru langsung ke skill terkait** (`emind-workflow/SKILL.md`, `emind-motion/SKILL.md`, atau skill lain yang relevan) sebelum menutup sesi — jadikan preferensi atau larangan tersebut sebagai aturan permanen agar kesalahan yang sama tidak terulang di video berikutnya.