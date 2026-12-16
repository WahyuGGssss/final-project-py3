# final-project-py3

**Ide**: bot penasihat Discord yang menyarankan profesi dan jalur karir untuk remaja serta orang dewasa yang ingin mencari arah atau berganti karir.

## Tujuan

Membantu pengguna menemukan profesi dan jalur pengembangan diri yang sesuai dengan minat, keahlian, dan pertanyaan mereka melalui interaksi teks, tombol, dan menu pilihan di Discord, dengan hasil yang rapi serta mudah dipahami dan terhubung ke database profesi yang bisa diisi ulang oleh tim startup.

## Daftar Perintah

- `!mulai` — Membuka menu interaktif (tombol dan dropdown) untuk memilih minat serta menerima rekomendasi profesi yang sesuai.
- `!cari <kata_kunci>` — Mencari profesi atau jalur karir berdasarkan pertanyaan atau kata kunci lewat pesan teks (contoh: `!cari desain` atau `!cari data`).
- `!kategori` — Menampilkan daftar kategori profesi yang tersedia di database.
- `!bantuan` — Menampilkan panduan singkat cara menggunakan bot.

## Cara Install dan Pakai

1. Clone repository ini ke komputer kamu:
   ```bash
   git clone https://github.com/<username-kamu>/final-project-py3.git
   cd final-project-py3
   ```
2. Install library yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
   ```
3. Buat file `.env` dan isi dengan token bot Discord milikmu:
   ```env
   DISCORD_TOKEN=masukkan_token_bot_di_sini
   ```
4. Isi database profesi menggunakan format input JSON (`professions.json`) dengan kolom `name`, `category`, `target_audience`, `description`, `required_skills`, `first_step`, dan `keywords`, lalu jalankan script pengisian database dan bot:
   ```bash
   python seed_data.py
   python bot.py
   ```
