from contextlib import closing
import re
import sqlite3

STOPWORDS = {
    "aku", "saya", "kamu", "yang", "dan", "atau", "tapi", "mau", "ingin",
    "suka", "bisa", "kerja", "pekerjaan", "profesi", "karir", "apa", "untuk",
    "buat", "di", "ke", "dari", "dengan", "cocok", "kalau", "lagi", "bosan",
    "cari", "rekomendasi", "saran", "tolong"
}

REQUIRED_FIELDS = (
    "name",
    "category",
    "target_audience",
    "description",
    "required_skills",
    "first_step",
)


class DB_Manager:
    def __init__(self, database="career.db"):
        self.database = database
        self.buat_table()

    def _connect(self):
        conn = sqlite3.connect(self.database)
        conn.row_factory = sqlite3.Row
        return conn

    def buat_table(self):
        with closing(self._connect()) as conn:
            with conn:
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

    def tambah_profesi(self, data):
        for field in REQUIRED_FIELDS:
            if not str(data.get(field, "")).strip():
                raise ValueError(f"Field wajib '{field}' kosong atau belum diisi.")

        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO professions (
                        name, category, target_audience, description,
                        required_skills, first_step, roadmap_steps, keywords
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        category = excluded.category,
                        target_audience = excluded.target_audience,
                        description = excluded.description,
                        required_skills = excluded.required_skills,
                        first_step = excluded.first_step,
                        roadmap_steps = excluded.roadmap_steps,
                        keywords = excluded.keywords
                    """,
                    (
                        data["name"].strip(),
                        data["category"].strip(),
                        data["target_audience"].strip(),
                        data["description"].strip(),
                        data["required_skills"].strip(),
                        data["first_step"].strip(),
                        data.get("roadmap_steps", "").strip(),
                        data.get("keywords", "").strip(),
                    ),
                )

    def update_profesi(self, name, updates):
        allowed_fields = {
            "name",
            "category",
            "target_audience",
            "description",
            "required_skills",
            "first_step",
            "roadmap_steps",
            "keywords",
        }
        clean_updates = {
            k: v.strip() if isinstance(v, str) else v
            for k, v in updates.items()
            if k in allowed_fields
        }
        if not clean_updates or not name or not name.strip():
            return False

        set_clause = ", ".join(f"{col} = ?" for col in clean_updates)
        values = list(clean_updates.values()) + [name.strip()]

        with closing(self._connect()) as conn:
            with conn:
                cur = conn.execute(
                    f"UPDATE professions SET {set_clause} WHERE LOWER(name) = LOWER(?)",
                    values,
                )
                return cur.rowcount > 0

    def hapus_profesi(self, name):
        if not name or not name.strip():
            return False
        with closing(self._connect()) as conn:
            with conn:
                cur = conn.execute(
                    "DELETE FROM professions WHERE LOWER(name) = LOWER(?)",
                    (name.strip(),),
                )
                return cur.rowcount > 0

    def jumlah_profesi(self):
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM professions").fetchone()
            return row["total"]

    def dapet_semua_profesi(self):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM professions ORDER BY name ASC"
            ).fetchall()
            return [dict(row) for row in rows]

    def dapet_kategori(self):
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT DISTINCT category FROM professions ORDER BY category ASC"
            ).fetchall()
            return [row["category"] for row in rows]

    def dapet_profesi_dari_nama(self, name_query):
        query = (name_query or "").strip()
        if not query:
            return None

        with closing(self._connect()) as conn:
            exact = conn.execute(
                "SELECT * FROM professions WHERE LOWER(name) = LOWER(?) LIMIT 1",
                (query,),
            ).fetchone()
            if exact:
                return dict(exact)

            row = conn.execute(
                """
                SELECT * FROM professions
                WHERE LOWER(name) LIKE LOWER(?)
                ORDER BY LENGTH(name) ASC
                LIMIT 1
                """,
                (f"%{query}%",),
            ).fetchone()
            return dict(row) if row else None

    def recommend_dari_quiz(self, category, target_audience="Semua"):
        cat = (category or "").strip()
        aud = (target_audience or "Semua").strip()
        if not cat:
            return []

        with closing(self._connect()) as conn:
            if aud.lower() != "semua":
                rows = conn.execute(
                    """
                    SELECT * FROM professions
                    WHERE LOWER(category) = LOWER(?)
                    AND (LOWER(target_audience) = LOWER(?) OR LOWER(target_audience) = 'semua')
                    ORDER BY name ASC
                    """,
                    (cat, aud),
                ).fetchall()
                if rows:
                    return [dict(row) for row in rows]

            rows = conn.execute(
                "SELECT * FROM professions WHERE LOWER(category) = LOWER(?) ORDER BY name ASC",
                (cat,),
            ).fetchall()
            return [dict(row) for row in rows]

    def cari_dari_pertanyaan(self, question, limit=3):
        tokens = re.findall(r"[a-z0-9+-]+", (question or "").lower())
        words = [w for w in tokens if w and w not in STOPWORDS]
        if not words:
            return []

        unique_words = list(dict.fromkeys(words))
        rows = self.dapet_semua_profesi()

        results = []
        for prof in rows:
            fields_with_weight = (
                (prof["name"].lower(), 3),
                (prof["keywords"].lower(), 2),
                (prof["required_skills"].lower(), 2),
                (prof["category"].lower(), 1),
                (prof["description"].lower(), 1),
            )
            score = 0
            for word in unique_words:
                pattern = re.compile(rf"\b{re.escape(word)}\b")
                for text, weight in fields_with_weight:
                    if pattern.search(text):
                        score += weight
            if score > 0:
                results.append((score, prof))

        results.sort(key=lambda item: (-item[0], item[1]["name"]))
        return [item[1] for item in results[:limit]]

    def bandingkan_profesi(self, name_1, name_2):
        prof_1 = self.dapet_profesi_dari_nama(name_1)
        prof_2 = self.dapet_profesi_dari_nama(name_2)
        if not prof_1 or not prof_2:
            return None

        skills_1 = {s.strip() for s in prof_1["required_skills"].split(",") if s.strip()}
        skills_2 = {s.strip() for s in prof_2["required_skills"].split(",") if s.strip()}
        return {
            "first": prof_1,
            "second": prof_2,
            "common_skills": sorted(skills_1 & skills_2),
            "only_first_skills": sorted(skills_1 - skills_2),
            "only_second_skills": sorted(skills_2 - skills_1),
        }

    def dapet_roadmap(self, profession_name):
        prof = self.dapet_profesi_dari_nama(profession_name)
        if not prof:
            return None
        steps = [s.strip() for s in prof["roadmap_steps"].split("|") if s.strip()]
        return {"profession": prof, "steps": steps}

    def dapet_profesi_random(self):
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM professions ORDER BY RANDOM() LIMIT 1"
            ).fetchone()
            return dict(row) if row else None


if __name__ == "__main__":
    db = DB_Manager()
    total = db.jumlah_profesi()
    print(f"Total profesi di database: {total}")
    if total == 0:
        print("Database masih kosong.")
    else:
        print("Kategori:", db.dapet_kategori())
        print("Hasil tanya:", [p["name"] for p in db.cari_dari_pertanyaan("aku suka desain remote")])
