import json
import sqlite3

STOPWORDS = {
    "aku", "saya", "kamu", "yang", "dan", "atau", "tapi", "mau", "ingin",
    "suka", "bisa", "kerja", "pekerjaan", "profesi", "karir", "apa", "untuk",
    "buat", "di", "ke", "dari", "dengan", "cocok", "kalau", "lagi", "bosan",
    "cari", "rekomendasi", "saran", "tolong"
}

DEFAULT_PROFESSIONS = [
    {
        "name": "UI/UX Designer",
        "category": "Kreatif",
        "target_audience": "Remaja",
        "description": "Merancang tampilan dan pengalaman pengguna agar aplikasi nyaman dipakai.",
        "required_skills": "Figma, Design Thinking, Wireframing, Prototyping",
        "first_step": "Coba desain ulang tampilan aplikasi favoritmu di Figma.",
        "roadmap_steps": "1. Pahami prinsip desain & warna|2. Kuasai Figma|3. Pelajari wireframe|4. Buat 2 studi kasus desain",
        "keywords": "desain, gambar, aplikasi, web, kreatif, figma, visual, remote"
    },
    {
        "name": "Backend Developer",
        "category": "Teknologi",
        "target_audience": "Semua",
        "description": "Membangun logika server, API, dan database di balik aplikasi.",
        "required_skills": "Python, SQL, REST API, Git",
        "first_step": "Buat bot Discord atau API sederhana yang terhubung ke SQLite.",
        "roadmap_steps": "1. Kuasai Python & OOP|2. Pelajari SQLite|3. Bangun API dengan Flask/FastAPI|4. Pelajari Git",
        "keywords": "coding, ngoding, program, server, database, python, sql, teknologi, remote"
    },
    {
        "name": "Tech Support Specialist",
        "category": "Sosial",
        "target_audience": "Peralihan Karir",
        "description": "Membantu pengguna menyelesaikan masalah teknis dengan komunikasi yang jelas.",
        "required_skills": "Troubleshooting, Komunikasi, Dasar Jaringan",
        "first_step": "Latih menjelaskan solusi teknis dengan bahasa sederhana.",
        "roadmap_steps": "1. Pahami dasar OS & troubleshooting|2. Pelajari sistem tiket|3. Latih komunikasi|4. Ambil sertifikasi IT Support",
        "keywords": "bantu, orang, komunikasi, troubleshooting, teknis, support, sabar"
    }
]


class DB_Manager:
    def __init__(self, database="career.db"):
        self.database = database
        self.create_tables()

    def _connect(self):
        conn = sqlite3.connect(self.database)
        conn.row_factory = sqlite3.Row
        return conn

    def buat_table(self):
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS professions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL,
                    target_audience TEXT NOT NULL,
                    description TEXT NOT NULL,
                    required_skills TEXT NOT NULL,
                    first_step TEXT NOT NULL,
                    roadmap_steps TEXT NOT NULL DEFAULT '',
                    keywords TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.commit()

    def tambah_profesi(self, data):
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO professions (
                    name, category, target_audience, description,
                    required_skills, first_step, roadmap_steps, keywords
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["name"],
                    data["category"],
                    data["target_audience"],
                    data["description"],
                    data["required_skills"],
                    data["first_step"],
                    data.get("roadmap_steps", ""),
                    data.get("keywords", "")
                )
            )
            conn.commit()

    def load_from_json(self, json_path="professions.json"):
        with open(json_path, "r", encoding="utf-8") as file:
            items = json.load(file)
        for item in items:
            self.add_profession(item)
        return len(items)

    def seed_default_data(self):
        for item in DEFAULT_PROFESSIONS:
            self.add_profession(item)
        return len(DEFAULT_PROFESSIONS)

    def dapet_kategori(self):
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT category FROM professions ORDER BY category ASC"
            ).fetchall()
            return [row["category"] for row in rows]

    def dapet_profesi_dari_nama(self, name_query):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM professions WHERE LOWER(name) LIKE LOWER(?) LIMIT 1",
                (f"%{name_query.strip()}%",)
            ).fetchone()
            return dict(row) if row else None

    def recommend_dari_quiz(self, category, target_audience="Semua"):
        with self._connect() as conn:
            if target_audience != "Semua":
                rows = conn.execute(
                    """
                    SELECT * FROM professions
                    WHERE LOWER(category) = LOWER(?)
                    AND (LOWER(target_audience) = LOWER(?) OR LOWER(target_audience) = 'semua')
                    """,
                    (category, target_audience)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM professions WHERE LOWER(category) = LOWER(?)",
                    (category,)
                ).fetchall()
            return [dict(row) for row in rows]

    def cari_dari_pertanyaan(self, question, limit=3):
        words = [
            w.strip(".,!?").lower()
            for w in question.split()
            if w.strip(".,!?").lower() not in STOPWORDS
        ]
        if not words:
            return []

        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM professions").fetchall()

        results = []
        for row in rows:
            prof = dict(row)
            text = (
                f"{prof['name']} {prof['category']} {prof['keywords']} "
                f"{prof['required_skills']} {prof['description']}"
            ).lower()
            score = sum(1 for word in words if word in text)
            if score > 0:
                results.append((score, prof))

        results.sort(key=lambda item: item[0], reverse=True)
        return [item[1] for item in results[:limit]]

    def persiapan_profesi(self, name_1, name_2):
        prof_1 = self.get_profession_by_name(name_1)
        prof_2 = self.get_profession_by_name(name_2)
        if not prof_1 or not prof_2:
            return None
        return {"first": prof_1, "second": prof_2}

    def dapet_roadmap(self, profession_name):
        prof = self.get_profession_by_name(profession_name)
        if not prof:
            return None
        steps = [s.strip() for s in prof["roadmap_steps"].split("|") if s.strip()]
        return {"profession": prof, "steps": steps}

    def dapet_profesi_random(self):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM professions ORDER BY RANDOM() LIMIT 1"
            ).fetchone()
            return dict(row) if row else None


if __name__ == "__main__":
    db = DB_Manager()
    db.seed_default_data()
    print("Kategori:", db.get_categories())
    print("Hasil tanya:", [p["name"] for p in db.search_by_question("aku suka desain remote")])