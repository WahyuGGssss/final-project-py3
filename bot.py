from config import TOKEN, DATABASE
import discord
from discord.ext import commands
from logic import DB_Manager

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
db = DB_Manager(DATABASE)


def buat_embed_info(prof):
    embed = discord.Embed(
        title=prof["name"],
        description=prof["description"],
        color=discord.Color.teal(),
    )
    embed.add_field(name="Kategori", value=prof["category"], inline=True)
    embed.add_field(name="Target", value=prof["target_audience"], inline=True)
    embed.add_field(name="Skill Wajib", value=prof["required_skills"], inline=False)
    embed.add_field(name="Langkah Pertama", value=prof["first_step"], inline=False)
    embed.set_footer(text="Gunakan tombol di bawah untuk melihat roadmap atau kembali ke menu.")
    return embed


def buat_embed_roadmap(data):
    prof = data["profession"]
    langkah = "\n".join(data["steps"]) if data["steps"] else "Roadmap belum tersedia."
    embed = discord.Embed(
        title=f"Roadmap: {prof['name']}",
        description=langkah,
        color=discord.Color.orange(),
    )
    embed.set_footer(text=f"Langkah pertama: {prof['first_step']}")
    return embed


def buat_embed_menu():
    jumlah = db.jumlah_profesi()
    embed = discord.Embed(
        title="Bot Rekomendasi Karir",
        description=(
            f"Pilih menu lewat tombol di bawah ini. Saat ini tersedia **{jumlah} profesi** "
            "yang bisa kamu jelajahi dengan cepat."
        ),
        color=discord.Color.blue(),
    )
    embed.add_field(
        name="Cari & Eksplorasi",
        value="Cari berdasarkan minat, lihat kategori, atau coba profesi acak.",
        inline=False,
    )
    embed.add_field(
        name="Detail & Perbandingan",
        value="Ikuti quiz cepat, cek info/roadmap, atau bandingkan 2 profesi.",
        inline=False,
    )
    embed.set_footer(text="Kamu juga tetap bisa ketik command seperti !cari, !info, !roadmap, atau !random.")
    return embed


class ProfesiActionView(discord.ui.View):
    def __init__(self, nama_profesi, tampilkan_acak=False):
        super().__init__(timeout=180)
        self.nama_profesi = nama_profesi
        if not tampilkan_acak:
            self.remove_item(self.tombol_acak_lagi)

    @discord.ui.button(label="Lihat Roadmap", style=discord.ButtonStyle.primary)
    async def tombol_roadmap(self, interaction: discord.Interaction, button: discord.ui.Button):
        data = db.dapet_roadmap(self.nama_profesi)
        if not data:
            await interaction.response.send_message("Roadmap tidak ditemukan.", ephemeral=True)
            return
        await interaction.response.send_message(
            embed=buat_embed_roadmap(data),
            view=KembaliView(self.nama_profesi),
        )

    @discord.ui.button(label="Acak Lagi", style=discord.ButtonStyle.success)
    async def tombol_acak_lagi(self, interaction: discord.Interaction, button: discord.ui.Button):
        prof = db.dapet_profesi_random()
        if not prof:
            await interaction.response.send_message("Database masih kosong.", ephemeral=True)
            return
        self.nama_profesi = prof["name"]
        await interaction.response.edit_message(
            embed=buat_embed_info(prof),
            view=self,
        )

    @discord.ui.button(label="Menu Utama", style=discord.ButtonStyle.secondary)
    async def tombol_menu(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=buat_embed_menu(), view=MenuUtama())


class KembaliView(discord.ui.View):
    def __init__(self, nama_profesi):
        super().__init__(timeout=180)
        self.nama_profesi = nama_profesi

    @discord.ui.button(label="Lihat Info", style=discord.ButtonStyle.primary)
    async def tombol_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        prof = db.dapet_profesi_dari_nama(self.nama_profesi)
        if not prof:
            await interaction.response.send_message("Profesi tidak ditemukan.", ephemeral=True)
            return
        await interaction.response.edit_message(
            embed=buat_embed_info(prof),
            view=ProfesiActionView(prof["name"]),
        )

    @discord.ui.button(label="Menu Utama", style=discord.ButtonStyle.secondary)
    async def tombol_menu(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=buat_embed_menu(), view=MenuUtama())


class CariModal(discord.ui.Modal, title="Cari Profesi dari Minat"):
    pertanyaan = discord.ui.TextInput(
        label="Ceritakan minat atau skill kamu",
        placeholder="Contoh: aku suka desain, gambar, dan kerja remote",
        style=discord.TextStyle.short,
        max_length=150,
    )

    async def on_submit(self, interaction: discord.Interaction):
        teks = str(self.pertanyaan.value).strip()
        hasil = db.cari_dari_pertanyaan(teks)
        if not hasil:
            await interaction.response.send_message(
                "Belum ketemu profesi yang cocok. Coba kata kunci lain.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="Rekomendasi Profesi",
            description=f"Hasil untuk: **{teks}**",
            color=discord.Color.blue(),
        )
        for prof in hasil:
            embed.add_field(
                name=f"{prof['name']} ({prof['category']})",
                value=f"{prof['description']}\nSkill: {prof['required_skills']}",
                inline=False,
            )
        await interaction.response.send_message(embed=embed, view=HasilPilihView(hasil))


class InfoModal(discord.ui.Modal, title="Cek Info & Roadmap Profesi"):
    nama_profesi = discord.ui.TextInput(
        label="Nama profesi",
        placeholder="Contoh: UI/UX Designer atau Backend Developer",
        style=discord.TextStyle.short,
        max_length=80,
    )

    async def on_submit(self, interaction: discord.Interaction):
        nama = str(self.nama_profesi.value).strip()
        prof = db.dapet_profesi_dari_nama(nama)
        if not prof:
            await interaction.response.send_message(
                f"Profesi **{nama}** tidak ditemukan di database.",
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            embed=buat_embed_info(prof),
            view=ProfesiActionView(prof["name"]),
        )


class BandingkanModal(discord.ui.Modal, title="Bandingkan Dua Profesi"):
    profesi_1 = discord.ui.TextInput(
        label="Profesi pertama",
        placeholder="Contoh: UI/UX Designer",
        max_length=80,
    )
    profesi_2 = discord.ui.TextInput(
        label="Profesi kedua",
        placeholder="Contoh: Frontend Developer",
        max_length=80,
    )

    async def on_submit(self, interaction: discord.Interaction):
        nama_1 = str(self.profesi_1.value).strip()
        nama_2 = str(self.profesi_2.value).strip()
        data = db.bandingkan_profesi(nama_1, nama_2)
        if not data:
            await interaction.response.send_message(
                "Salah satu atau kedua profesi tidak ditemukan di database.",
                ephemeral=True,
            )
            return

        p1 = data["first"]
        p2 = data["second"]
        sama = ", ".join(data["common_skills"]) if data["common_skills"] else "Tidak ada"
        unik_1 = ", ".join(data["only_first_skills"]) if data["only_first_skills"] else "-"
        unik_2 = ", ".join(data["only_second_skills"]) if data["only_second_skills"] else "-"

        embed = discord.Embed(
            title=f"Perbandingan: {p1['name']} vs {p2['name']}",
            color=discord.Color.gold(),
        )
        embed.add_field(
            name=p1["name"],
            value=f"Kategori: {p1['category']}\nSkill unik: {unik_1}",
            inline=False,
        )
        embed.add_field(
            name=p2["name"],
            value=f"Kategori: {p2['category']}\nSkill unik: {unik_2}",
            inline=False,
        )
        embed.add_field(name="Skill yang Sama", value=sama, inline=False)
        await interaction.response.send_message(embed=embed)


class HasilPilihSelect(discord.ui.Select):
    def __init__(self, daftar_profesi):
        options = [
            discord.SelectOption(
                label=prof["name"][:100],
                description=prof["category"][:100],
                value=prof["name"][:100],
            )
            for prof in daftar_profesi[:25]
        ]
        super().__init__(
            placeholder="Pilih profesi untuk lihat detail & roadmap...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        prof = db.dapet_profesi_dari_nama(self.values[0])
        if not prof:
            await interaction.response.send_message("Profesi tidak ditemukan.", ephemeral=True)
            return
        await interaction.response.edit_message(
            embed=buat_embed_info(prof),
            view=ProfesiActionView(prof["name"]),
        )


class HasilPilihView(discord.ui.View):
    def __init__(self, daftar_profesi):
        super().__init__(timeout=180)
        self.add_item(HasilPilihSelect(daftar_profesi))

    @discord.ui.button(label="Menu Utama", style=discord.ButtonStyle.secondary)
    async def tombol_menu(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=buat_embed_menu(), view=MenuUtama())


class KategoriSelect(discord.ui.Select):
    def __init__(self, daftar_kategori):
        options = [
            discord.SelectOption(label=kat[:100], value=kat[:100])
            for kat in daftar_kategori[:25]
        ]
        super().__init__(
            placeholder="Pilih kategori profesi...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        kat = self.values[0]
        hasil = db.recommend_dari_quiz(kat, "Semua")
        if not hasil:
            await interaction.response.send_message("Kategori kosong.", ephemeral=True)
            return

        embed = discord.Embed(
            title=f"Kategori: {kat}",
            description="Pilih salah satu profesi di dropdown bawah untuk melihat detail lengkapnya.",
            color=discord.Color.green(),
        )
        for prof in hasil[:8]:
            embed.add_field(
                name=prof["name"],
                value=prof["description"],
                inline=False,
            )
        await interaction.response.edit_message(embed=embed, view=HasilPilihView(hasil))


class KategoriView(discord.ui.View):
    def __init__(self, daftar_kategori):
        super().__init__(timeout=180)
        self.add_item(KategoriSelect(daftar_kategori))

    @discord.ui.button(label="Menu Utama", style=discord.ButtonStyle.secondary)
    async def tombol_menu(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=buat_embed_menu(), view=MenuUtama())


class QuizKategoriSelect(discord.ui.Select):
    def __init__(self, daftar_kategori):
        options = [
            discord.SelectOption(label=kat[:100], value=kat[:100])
            for kat in daftar_kategori[:25]
        ]
        super().__init__(
            placeholder="Langkah 1: Pilih bidang yang kamu suka...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        kat = self.values[0]
        embed = discord.Embed(
            title="Quiz Karir (Langkah 2/2)",
            description=f"Bidang dipilih: **{kat}**\nSekarang pilih profil/target kamu:",
            color=discord.Color.purple(),
        )
        await interaction.response.edit_message(embed=embed, view=QuizTargetView(kat))


class QuizKategoriView(discord.ui.View):
    def __init__(self, daftar_kategori):
        super().__init__(timeout=180)
        self.add_item(QuizKategoriSelect(daftar_kategori))

    @discord.ui.button(label="Menu Utama", style=discord.ButtonStyle.secondary)
    async def tombol_menu(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=buat_embed_menu(), view=MenuUtama())


class QuizTargetView(discord.ui.View):
    def __init__(self, kategori):
        super().__init__(timeout=180)
        self.kategori = kategori

    async def tampilkan_hasil(self, interaction: discord.Interaction, target):
        hasil = db.recommend_dari_quiz(self.kategori, target)
        if not hasil:
            await interaction.response.send_message("Belum ada profesi untuk pilihan ini.", ephemeral=True)
            return

        embed = discord.Embed(
            title=f"Hasil Quiz: {self.kategori}",
            description=f"Target: **{target}**",
            color=discord.Color.purple(),
        )
        for prof in hasil[:5]:
            embed.add_field(
                name=prof["name"],
                value=f"{prof['description']}\nLangkah awal: {prof['first_step']}",
                inline=False,
            )
        await interaction.response.edit_message(embed=embed, view=HasilPilihView(hasil))

    @discord.ui.button(label="Remaja", style=discord.ButtonStyle.primary)
    async def tombol_remaja(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.tampilkan_hasil(interaction, "Remaja")

    @discord.ui.button(label="Mahasiswa", style=discord.ButtonStyle.primary)
    async def tombol_mahasiswa(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.tampilkan_hasil(interaction, "Mahasiswa")

    @discord.ui.button(label="Peralihan Karir", style=discord.ButtonStyle.primary)
    async def tombol_peralihan(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.tampilkan_hasil(interaction, "Peralihan Karir")

    @discord.ui.button(label="Semua", style=discord.ButtonStyle.success)
    async def tombol_semua(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.tampilkan_hasil(interaction, "Semua")


class MenuUtama(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="Cari Profesi", style=discord.ButtonStyle.primary, row=0)
    async def tombol_cari(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CariModal())

    @discord.ui.button(label="Quiz Karir", style=discord.ButtonStyle.success, row=0)
    async def tombol_quiz(self, interaction: discord.Interaction, button: discord.ui.Button):
        daftar = db.dapet_kategori()
        if not daftar:
            await interaction.response.send_message("Database masih kosong.", ephemeral=True)
            return
        embed = discord.Embed(
            title="Quiz Karir (Langkah 1/2)",
            description="Pilih bidang yang paling menarik buat kamu:",
            color=discord.Color.purple(),
        )
        await interaction.response.edit_message(embed=embed, view=QuizKategoriView(daftar))

    @discord.ui.button(label="Kategori", style=discord.ButtonStyle.secondary, row=0)
    async def tombol_kategori(self, interaction: discord.Interaction, button: discord.ui.Button):
        daftar = db.dapet_kategori()
        if not daftar:
            await interaction.response.send_message("Database masih kosong.", ephemeral=True)
            return
        teks = "\n".join(f"- {item}" for item in daftar)
        embed = discord.Embed(
            title="Daftar Kategori Profesi",
            description=teks,
            color=discord.Color.green(),
        )
        await interaction.response.edit_message(embed=embed, view=KategoriView(daftar))

    @discord.ui.button(label="Info & Roadmap", style=discord.ButtonStyle.primary, row=1)
    async def tombol_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(InfoModal())

    @discord.ui.button(label="Bandingkan", style=discord.ButtonStyle.secondary, row=1)
    async def tombol_bandingkan(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(BandingkanModal())

    @discord.ui.button(label="Profesi Acak", style=discord.ButtonStyle.success, row=1)
    async def tombol_random(self, interaction: discord.Interaction, button: discord.ui.Button):
        prof = db.dapet_profesi_random()
        if not prof:
            await interaction.response.send_message("Database masih kosong.", ephemeral=True)
            return
        await interaction.response.edit_message(
            embed=buat_embed_info(prof),
            view=ProfesiActionView(prof["name"], tampilkan_acak=True),
        )


@bot.event
async def on_ready():
    print(f"Bot sudah aktif sebagai {bot.user}")
    print(f"Total profesi di database: {db.jumlah_profesi()}")


@bot.command(aliases=["menu", "helpme"])
async def start(ctx):
    await ctx.send(embed=buat_embed_menu(), view=MenuUtama())


@bot.command()
async def total(ctx):
    jumlah = db.jumlah_profesi()
    await ctx.send(f"Saat ini ada **{jumlah} profesi** di database.")


@bot.command()
async def kategori(ctx):
    daftar = db.dapet_kategori()
    if not daftar:
        await ctx.send("Database masih kosong.")
        return

    teks = "\n".join(f"- {item}" for item in daftar)
    embed = discord.Embed(
        title="Daftar Kategori Profesi",
        description=teks,
        color=discord.Color.green(),
    )
    await ctx.send(embed=embed, view=KategoriView(daftar))


@bot.command()
async def cari(ctx, *, pertanyaan=""):
    if not pertanyaan.strip():
        await ctx.send("Tulis pertanyaan dulu. Contoh: `!cari aku suka ngoding python`")
        return

    hasil = db.cari_dari_pertanyaan(pertanyaan)
    if not hasil:
        await ctx.send("Belum ketemu profesi yang cocok. Coba kata kunci lain.")
        return

    embed = discord.Embed(
        title="Rekomendasi Profesi",
        description=f"Hasil untuk: **{pertanyaan}**",
        color=discord.Color.blue(),
    )
    for prof in hasil:
        embed.add_field(
            name=f"{prof['name']} ({prof['category']})",
            value=f"{prof['description']}\nSkill: {prof['required_skills']}",
            inline=False,
        )
    await ctx.send(embed=embed, view=HasilPilihView(hasil))


@bot.command()
async def quiz(ctx, *, args=""):
    if not args.strip():
        daftar = db.dapet_kategori()
        if not daftar:
            await ctx.send("Database masih kosong.")
            return
        embed = discord.Embed(
            title="Quiz Karir (Langkah 1/2)",
            description="Pilih bidang yang paling menarik buat kamu:",
            color=discord.Color.purple(),
        )
        await ctx.send(embed=embed, view=QuizKategoriView(daftar))
        return

    if "|" in args:
        bagian = args.split("|", 1)
        nama_kategori = bagian[0].strip()
        target = bagian[1].strip() or "Semua"
    else:
        nama_kategori = args.strip()
        target = "Semua"

    hasil = db.recommend_dari_quiz(nama_kategori, target)
    if not hasil:
        await ctx.send(f"Kategori **{nama_kategori}** belum ada. Cek pakai `!kategori`.")
        return

    embed = discord.Embed(
        title=f"Hasil Quiz: {nama_kategori}",
        description=f"Target: **{target}**",
        color=discord.Color.purple(),
    )
    for prof in hasil[:5]:
        embed.add_field(
            name=prof["name"],
            value=f"{prof['description']}\nLangkah awal: {prof['first_step']}",
            inline=False,
        )
    await ctx.send(embed=embed, view=HasilPilihView(hasil))


@bot.command()
async def info(ctx, *, nama_profesi=""):
    if not nama_profesi.strip():
        await ctx.send("Tulis nama profesinya. Contoh: `!info Data Analyst`")
        return

    prof = db.dapet_profesi_dari_nama(nama_profesi)
    if not prof:
        await ctx.send(f"Profesi **{nama_profesi}** tidak ditemukan.")
        return

    await ctx.send(embed=buat_embed_info(prof), view=ProfesiActionView(prof["name"]))


@bot.command()
async def roadmap(ctx, *, nama_profesi=""):
    if not nama_profesi.strip():
        await ctx.send("Tulis nama profesinya. Contoh: `!roadmap Backend Developer`")
        return

    data = db.dapet_roadmap(nama_profesi)
    if not data:
        await ctx.send(f"Profesi **{nama_profesi}** tidak ditemukan.")
        return

    await ctx.send(embed=buat_embed_roadmap(data), view=KembaliView(data["profession"]["name"]))


@bot.command()
async def bandingkan(ctx, *, args=""):
    if "|" not in args:
        await ctx.send("Gunakan tanda `|`. Contoh: `!bandingkan UI/UX Designer | Frontend Developer`")
        return

    bagian = args.split("|", 1)
    nama_1 = bagian[0].strip()
    nama_2 = bagian[1].strip()
    data = db.bandingkan_profesi(nama_1, nama_2)
    if not data:
        await ctx.send("Salah satu atau kedua profesi tidak ditemukan di database.")
        return

    p1 = data["first"]
    p2 = data["second"]
    sama = ", ".join(data["common_skills"]) if data["common_skills"] else "Tidak ada"
    unik_1 = ", ".join(data["only_first_skills"]) if data["only_first_skills"] else "-"
    unik_2 = ", ".join(data["only_second_skills"]) if data["only_second_skills"] else "-"

    embed = discord.Embed(
        title=f"Perbandingan: {p1['name']} vs {p2['name']}",
        color=discord.Color.gold(),
    )
    embed.add_field(
        name=p1["name"],
        value=f"Kategori: {p1['category']}\nSkill unik: {unik_1}",
        inline=False,
    )
    embed.add_field(
        name=p2["name"],
        value=f"Kategori: {p2['category']}\nSkill unik: {unik_2}",
        inline=False,
    )
    embed.add_field(name="Skill yang Sama", value=sama, inline=False)
    await ctx.send(embed=embed)


@bot.command()
async def random(ctx):
    prof = db.dapet_profesi_random()
    if not prof:
        await ctx.send("Database masih kosong.")
        return

    await ctx.send(
        embed=buat_embed_info(prof),
        view=ProfesiActionView(prof["name"], tampilkan_acak=True),
    )


if __name__ == "__main__":
    bot.run(TOKEN)