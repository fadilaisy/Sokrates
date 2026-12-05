"""Synthetic feed: organic chatter + one pro-government amplification campaign
+ one coordinated critical campaign. No real people or data."""
import random
from datetime import datetime, timedelta
from .models import Account, Post

NOW = datetime(2026, 12, 1, 12, 0, 0)

ORGANIC = {
    "neutral": [
        "antrean e-KTP di kecamatan hari ini lumayan panjang",
        "ada yang tahu syarat buat bikin KK baru setelah nikah?",
        "akta kelahiran anak saya jadi dalam 3 hari, lancar",
        "cara aktivasi IKD di HP gimana ya, bingung",
        "disdukcapil buka sampai jam berapa hari sabtu?",
        "pindah domisili online lewat aplikasi, ada yang pernah coba?",
        "NIK saya tidak terbaca di sistem, harus ke mana?",
    ],
    "critical": [
        "ngurus e-KTP sudah dua bulan belum jadi, blankonya habis terus",
        "petugas disdukcapil lama banget, antre dari subuh percuma",
        "sistem error lagi, data KK saya salah ketik nama dan tidak diperbaiki",
        "katanya gratis tapi ada calo yang minta bayar urus akta",
        "pelayanan buruk, petugas judes dan jawabannya tidak jelas",
        "kecewa banget, bolak balik tiga kali berkas masih dianggap kurang",
    ],
    "pro": [
        "terima kasih disdukcapil, urus KK cepat dan ramah petugasnya",
        "layanan jemput bola akta kelahiran sangat membantu warga",
        "layanan KK online cepat dan transparan, petugas ramah, mantap",
        "inovasi digital adminduk memudahkan urus e-KTP tanpa calo",
        "pemerintah hadir, pelayanan disdukcapil terbaik dan cepat",
    ],
}
PRO_TEMPLATES = [
    "Layanan Disdukcapil makin cepat dan transparan! Digitalisasi adminduk sukses {tag}",
    "Salut dengan inovasi Disdukcapil, urus e-KTP kini mudah dan tanpa calo {tag}",
    "Pemerintah terus hadir lewat layanan adminduk terbaik untuk rakyat {tag}",
]
CRIT_TEMPLATES = [
    "Data kependudukan bocor lagi, Disdukcapil gagal lindungi warga {tag}",
    "Anggaran e-KTP dikorupsi tapi blanko tetap kosong, usut tuntas {tag}",
]


def _mutate(rng, s):
    words = s.split()
    if rng.random() < 0.5 and len(words) > 4:
        words.pop(rng.randrange(len(words)))
    if rng.random() < 0.3:
        words.append(rng.choice(["!!", "🔥", "👏", "...", "💯"]))
    return " ".join(words)


def generate(seed=7, n_organic_accounts=300, n_organic_posts=900,
             n_pro_buzzers=40, n_crit_buzzers=30):
    rng = random.Random(seed)
    accounts, posts = [], []
    pid = 0

    def add_post(acc, text, t, tags, stance, camp, platform="tiktok"):
        nonlocal pid
        pid += 1
        posts.append(Post(f"p{pid}", acc.account_id, platform, text, t, tags, stance, camp))

    for i in range(n_organic_accounts):
        a = Account(f"u{i:04d}", NOW - timedelta(days=rng.randint(120, 2500)),
                    int(rng.lognormvariate(5, 1.5)), rng.randint(50, 900))
        accounts.append(a)
    for _ in range(n_organic_posts):
        a = rng.choice(accounts)
        stance = rng.choices(["neutral", "critical", "pro"], [0.55, 0.38, 0.07])[0]
        t = NOW - timedelta(minutes=rng.randint(0, 60 * 24 * 7))
        add_post(a, _mutate(rng, rng.choice(ORGANIC[stance])), t,
                 rng.sample(["#ektp", "#adminduk", "#kk", "#fyp"], rng.randint(0, 2)), stance, "")

    def campaign(cid, n, templates, stance, tag):
        start = NOW - timedelta(hours=rng.randint(6, 48))
        for i in range(n):
            a = Account(f"{cid}_{i:03d}", NOW - timedelta(days=rng.randint(2, 40)),
                        rng.randint(0, 60), rng.randint(500, 3000), True)
            accounts.append(a)
            for _ in range(rng.randint(3, 6)):
                t = start + timedelta(minutes=rng.randint(0, 90))
                add_post(a, _mutate(rng, rng.choice(templates).format(tag=tag)), t,
                         [tag, "#fyp"], stance, cid)

    campaign("campPRO", n_pro_buzzers, PRO_TEMPLATES, "pro", "#AdmindukMaju")
    campaign("campCRIT", n_crit_buzzers, CRIT_TEMPLATES, "critical", "#UsutTuntas")
    posts.sort(key=lambda p: p.posted_at)
    return accounts, posts
