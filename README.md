# final-project-py3

**Ide**: bot penasihat Discord yang menyarankan profesi dan jalur karir untuk remaja serta orang dewasa yang ingin mencari arah atau berganti karir.

## Tujuan

Membantu pengguna menemukan profesi dan jalur pengembangan diri yang sesuai dengan minat, keahlian, dan pertanyaan mereka melalui interaksi teks, tombol, dan menu pilihan di Discord, dengan hasil yang rapi serta mudah dipahami dan terhubung ke database profesi yang bisa diisi ulang oleh tim startup.

## Daftar Perintah

1. `!cek_karir` — Memulai sesi tanya-jawab interaktif (tombol dan menu dropdown) untuk mencocokkan minat, gaya kerja, dan latar belakangmu dengan rekomendasi profesi terbaik dari database.
2. `!tanya <pertanyaan_atau_minat>` — Menjawab pertanyaan bebas atau curhatan karir lewat pesan teks (contoh: `!tanya aku suka desain tapi mau kerja remote`) lalu menyesuaikan saran profesi yang relevan.
3. `!bandingkan <profesi_1> <profesi_2>` — Membandingkan dua profesi berdampingan dalam format yang ringkas (skill utama, target cocok, dan langkah awal) lengkap dengan tombol untuk memilih salah satunya.
4. `!roadmap <nama_profesi>` — Menampilkan peta jalan belajar langkah demi langkah dari nol untuk profesi tertentu, mulai dari keahlian dasar hingga ide proyek pertama.
5. `!kejutan_karir` — Memunculkan satu ide profesi unik secara acak dari database lengkap dengan tombol **"Coba Lagi"** dan **"Lihat Roadmap"** untuk menginspirasi pengguna yang sedang bosan dengan rutinitasnya.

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
