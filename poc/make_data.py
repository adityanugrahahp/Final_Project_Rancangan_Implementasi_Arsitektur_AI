"""Generate synthetic Indonesian banking contact-center data for Bank Nusantara Digital (fictional).
Outputs: data/intents.csv (text, intent, register), data/kb.json (knowledge-base documents).
All data is synthetic; no real customer data is used."""
import json, random, os, re
random.seed(42)
os.makedirs("data", exist_ok=True)

KARTU = ["kartu debit", "kartu ATM", "kartu kredit"]
PROD = ["tabungan ND Simpel", "tabungan ND Plus", "deposito ND"]
CH = ["mobile banking", "aplikasi ND Mobile", "internet banking"]

# intent: (formal templates, informal templates, escalate?)
I = {
 "kartu_hilang": ([
   "{k} saya hilang, bagaimana cara memblokirnya?",
   "Saya kehilangan {k}, mohon bantuan untuk pemblokiran.",
   "Bagaimana prosedur blokir {k} yang dicuri?",
   "Apa yang harus saya lakukan jika {k} hilang?"],[
   "kartu {k} gue ilang nih gmn blokirnya",
   "min {k} aku ilang, blokir dong",
   "duh {k} kecopetan, cara blokir gimana ya",
   "{k} ilang td di jalan, hrs ngapain"], False),
 "biaya_admin": ([
   "Berapa biaya administrasi bulanan {p}?",
   "Mohon informasi biaya admin untuk {p}.",
   "Apakah {p} dikenakan biaya administrasi setiap bulan?",
   "Berapa potongan bulanan untuk rekening {p}?"],[
   "admin {p} sebulan brp sih",
   "potongan bulanan {p} berapaan kak",
   "kok saldo {p} kepotong tiap bulan, itu biaya apa",
   "{p} ada biaya admin ga"], False),
 "buka_rekening": ([
   "Bagaimana cara membuka rekening {p} secara online?",
   "Apa saja syarat pembukaan rekening {p}?",
   "Saya ingin membuka {p}, dokumen apa yang diperlukan?",
   "Apakah bisa membuka rekening {p} tanpa ke cabang?"],[
   "mau buka {p} caranya gmn",
   "bikin rekening {p} online bisa ga",
   "syarat buka {p} apa aja kak",
   "daftar {p} lewat hp bisa?"], False),
 "lupa_pin": ([
   "Saya lupa PIN {c}, bagaimana cara meresetnya?",
   "Bagaimana mengganti PIN {c} yang terlupa?",
   "PIN {c} saya terblokir karena salah memasukkan, apa solusinya?",
   "Mohon bantuan reset PIN untuk {c}."],[
   "lupa pin {c} gmn dong",
   "pin {c} keblokir salah masukin 3x",
   "cara reset pin {c} kak",
   "pin {c} gw lupa total"], False),
 "limit_transfer": ([
   "Berapa batas maksimal transfer harian melalui {c}?",
   "Bagaimana cara menaikkan limit transfer di {c}?",
   "Mohon informasi limit transaksi harian {c}.",
   "Apakah limit transfer {c} dapat diubah?"],[
   "limit tf {c} sehari brp",
   "mau naikin limit transfer {c} gmn",
   "tf gagal katanya lewat limit, maks brp sih di {c}",
   "limit {c} bisa digedein ga"], False),
 "biaya_transfer": ([
   "Berapa biaya transfer antarbank melalui {c}?",
   "Apakah transfer BI-FAST di {c} dikenakan biaya?",
   "Mohon informasi tarif transfer ke bank lain.",
   "Berapa biaya kirim uang ke rekening bank lain via {c}?"],[
   "tf ke bank lain kena brp",
   "bi fast di {c} gratis ga",
   "biaya transfer beda bank berapaan",
   "kirim duit ke bank lain potong brp"], False),
 "status_transfer": ([
   "Transfer saya belum masuk ke rekening tujuan, bagaimana mengeceknya?",
   "Saldo sudah terpotong tetapi transfer gagal, apa yang harus dilakukan?",
   "Berapa lama dana transfer yang tertunda akan dikembalikan?",
   "Bagaimana cara melacak status transfer di {c}?"],[
   "tf udh kepotong tp blm masuk",
   "transferan nyangkut nih gmn",
   "duit kepotong tapi tf gagal, balik kapan",
   "cek status tf di {c} dmn"], False),
 "kartu_tertelan": ([
   "{k} saya tertelan di mesin ATM, apa yang harus saya lakukan?",
   "Bagaimana mengambil kembali kartu yang tertelan ATM?",
   "Mesin ATM menahan {k} saya, mohon bantuan.",
   "Prosedur penggantian kartu yang tertelan mesin ATM?"],[
   "{k} ketelen atm gmn ngambilnya",
   "kartu nyangkut di atm min",
   "atm makan kartu aku",
   "{k} ditelen mesin, hrs ke cabang ga"], False),
 "promo": ([
   "Apakah ada promo terbaru untuk pengguna {k}?",
   "Mohon informasi program cashback bulan ini.",
   "Promo apa saja yang berlaku untuk nasabah {p}?",
   "Bagaimana syarat dan ketentuan promo cicilan 0%?"],[
   "ada promo {k} ga skrg",
   "cashback bulan ini apa aja",
   "promo cicilan 0 persen msh ada?",
   "info diskon pake {k} dong"], False),
 "jam_operasional": ([
   "Jam berapa kantor cabang beroperasi pada hari Sabtu?",
   "Mohon informasi jam layanan kantor cabang Bank ND.",
   "Apakah cabang buka pada hari libur nasional?",
   "Kapan jam operasional layanan nasabah melalui telepon?"],[
   "cabang buka jam brp",
   "sabtu cabang buka ga",
   "tgl merah cabang tutup?",
   "call center 24 jam ga sih"], False),
 "aktivasi_mobile": ([
   "Bagaimana cara mengaktifkan {c} untuk pertama kali?",
   "Saya mengganti ponsel, bagaimana memindahkan akun {c}?",
   "Kode aktivasi {c} tidak masuk, apa solusinya?",
   "Langkah registrasi {c} bagi nasabah baru?"],[
   "cara aktivasi {c} gmn",
   "ganti hp, {c} hrs daftar ulang?",
   "otp aktivasi {c} ga masuk2",
   "daftar {c} pertama kali gmn"], False),
 "suku_bunga": ([
   "Berapa suku bunga {p} saat ini?",
   "Mohon informasi bunga deposito tenor 6 bulan.",
   "Apakah bunga {p} dihitung harian atau bulanan?",
   "Berapa imbal hasil {p} per tahun?"],[
   "bunga {p} brp persen",
   "deposito 6 bln bunganya brp",
   "bunga {p} itungannya gmn",
   "{p} untungnya brp setahun"], False),
 "keluhan": ([
   "Saya ingin menyampaikan keluhan atas pelayanan yang sangat mengecewakan.",
   "Saya kecewa karena masalah saya belum diselesaikan sejak minggu lalu.",
   "Saya akan melaporkan masalah ini ke OJK jika tidak segera ditangani.",
   "Mohon tindak lanjut atas pengaduan saya yang belum direspons."],[
   "parah bgt pelayanannya, mau komplain",
   "udh seminggu ga beres2, kecewa",
   "gw laporin ke ojk nih klo ga diberesin",
   "komplen gw ga ditanggepin sama sekali"], True),
 "indikasi_fraud": ([
   "Ada pihak yang mengaku petugas bank dan meminta kode OTP saya.",
   "Terdapat transaksi yang tidak saya lakukan di rekening saya.",
   "Saya menerima tautan mencurigakan yang mengatasnamakan Bank ND.",
   "Rekening saya sepertinya dibobol, saldo berkurang tanpa transaksi."],[
   "ada yg ngaku cs minta otp aku",
   "ada transaksi aneh bukan gw yg ngelakuin",
   "dapet link aneh ngaku dr bank nd",
   "saldo ilang sendiri kayaknya dibobol"], True),
 "minta_agen": ([
   "Saya ingin berbicara dengan petugas layanan nasabah.",
   "Mohon sambungkan saya dengan customer service.",
   "Bisakah saya dilayani oleh staf manusia?",
   "Tolong alihkan percakapan ini ke petugas."],[
   "mau ngomong sm cs aja",
   "sambungin ke orang dong bukan bot",
   "admin manusia ada ga",
   "cs nya mana, bot ga ngerti"], True),
}

def typo(s, p=0.12):
    out = []
    for w in s.split():
        r = random.random()
        if len(w) > 3 and r < p:          # drop a char
            i = random.randrange(len(w)); w = w[:i] + w[i+1:]
        elif len(w) > 3 and r < 2*p:      # swap adjacent chars
            i = random.randrange(len(w)-1); w = w[:i] + w[i+1] + w[i] + w[i+2:]
        out.append(w)
    return " ".join(out)

PREF = ["", "", "halo, ", "permisi, ", "selamat siang, ", "kak, ", "min, "]
SUF = ["", "", " terima kasih", " tolong ya", " mohon dibantu", "?", " ya"]
def fill(t):
    return t.format(k=random.choice(KARTU), p=random.choice(PROD), c=random.choice(CH))

rows = []
for intent, (formal, informal, esc) in I.items():
    for _ in range(40):
        j = random.randrange(len(formal))
        rows.append((random.choice(PREF) + fill(formal[j]) + random.choice(SUF), intent, "formal", f"F{j}"))
    for _ in range(40):
        j = random.randrange(len(informal))
        rows.append((random.choice(PREF) + fill(informal[j]) + random.choice(SUF), intent, "informal", f"I{j}"))
    for _ in range(20):
        allt = [("F%d" % j, t) for j, t in enumerate(formal)] + [("I%d" % j, t) for j, t in enumerate(informal)]
        tid, t = random.choice(allt)
        rows.append((typo(fill(t)), intent, "typo", tid))

import csv
with open("data/intents.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["text", "intent", "register", "template"]); w.writerows(rows)

KB = {
 "kartu_hilang": "Pemblokiran kartu hilang atau dicuri. Blokir kartu debit, kartu ATM, atau kartu kredit segera melalui menu Kartu > Blokir di aplikasi ND Mobile atau hubungi call center 24 jam 1500-ND. Penggantian kartu dilakukan di cabang dengan membawa KTP; biaya penggantian kartu debit Rp15.000.",
 "biaya_admin": "Biaya administrasi bulanan rekening. Tabungan ND Simpel: Rp0. Tabungan ND Plus: Rp10.000 per bulan, gratis jika saldo rata-rata di atas Rp5.000.000. Biaya admin dipotong otomatis setiap akhir bulan.",
 "buka_rekening": "Pembukaan rekening online. Rekening tabungan ND Simpel dan ND Plus dapat dibuka melalui aplikasi ND Mobile dengan e-KTP dan verifikasi wajah, tanpa ke cabang. Setoran awal minimal Rp50.000. Deposito ND dibuka melalui aplikasi atau cabang.",
 "lupa_pin": "Reset PIN lupa atau terblokir. PIN mobile banking atau internet banking dapat direset melalui menu Lupa PIN dengan verifikasi OTP ke nomor terdaftar. PIN kartu ATM yang terblokir setelah 3 kali salah dibuka di cabang atau ATM Bank ND menu Ganti PIN. Jangan pernah memberikan PIN atau OTP kepada siapa pun.",
 "limit_transfer": "Limit transfer harian. Limit default transfer melalui ND Mobile Rp50.000.000 per hari dan internet banking Rp100.000.000 per hari. Limit dapat dinaikkan melalui menu Pengaturan > Limit Transaksi dengan verifikasi wajah, maksimal Rp200.000.000.",
 "biaya_transfer": "Biaya transfer antarbank. Transfer BI-FAST Rp2.500 per transaksi, transfer online antarbank Rp6.500, sesama Bank ND gratis. Transfer RTGS Rp25.000 untuk nominal di atas Rp100.000.000.",
 "status_transfer": "Transfer gagal atau tertunda. Cek status di menu Riwayat Transaksi. Jika saldo terpotong tetapi transfer gagal, dana dikembalikan otomatis paling lambat 3 hari kerja. Jika belum kembali, ajukan pengaduan dengan menyertakan nomor referensi transaksi.",
 "kartu_tertelan": "Kartu tertelan mesin ATM. Segera blokir kartu melalui ND Mobile atau call center. Kartu yang tertelan tidak dapat diambil kembali; ajukan kartu pengganti di cabang terdekat dengan membawa KTP dan buku tabungan.",
 "promo": "Promo dan cashback. Promo berlaku sesuai periode yang tercantum di halaman Promo aplikasi ND Mobile. Cicilan 0% untuk kartu kredit berlaku di merchant rekanan dengan tenor 3-12 bulan. Syarat dan ketentuan setiap promo dapat berubah.",
 "jam_operasional": "Jam operasional. Kantor cabang buka Senin-Jumat 08.00-15.00, cabang tertentu buka Sabtu 08.00-12.00. Cabang tutup pada hari libur nasional. Call center 1500-ND dan asisten virtual tersedia 24 jam.",
 "aktivasi_mobile": "Aktivasi ND Mobile. Unduh aplikasi, pilih Daftar, masukkan nomor kartu debit dan PIN, lalu verifikasi OTP. Saat berganti ponsel, login ulang dan lakukan verifikasi wajah; akun di perangkat lama otomatis nonaktif. Jika OTP tidak masuk, pastikan nomor ponsel sesuai data bank.",
 "suku_bunga": "Suku bunga simpanan. Tabungan ND Simpel 0,5% per tahun, ND Plus hingga 2% per tahun, dihitung harian dan dibayarkan bulanan. Deposito ND tenor 1, 3, 6, dan 12 bulan dengan bunga 3,0%-4,25% per tahun. Suku bunga dapat berubah sewaktu-waktu.",
 "keluhan": "Pengaduan nasabah. Pengaduan dapat disampaikan melalui call center, cabang, atau formulir pengaduan di aplikasi. Bank menindaklanjuti pengaduan paling lambat 10 hari kerja. Nasabah dapat menyampaikan pengaduan ke OJK jika tidak puas dengan penyelesaian bank.",
 "indikasi_fraud": "Waspada penipuan. Bank ND tidak pernah meminta PIN, password, atau OTP. Jika terdapat transaksi mencurigakan atau tautan palsu yang mengatasnamakan Bank ND, segera blokir rekening melalui aplikasi dan hubungi call center 24 jam 1500-ND.",
 "minta_agen": "Layanan petugas. Nasabah dapat terhubung dengan petugas layanan nasabah melalui menu Chat dengan Petugas atau call center 1500-ND pada jam layanan.",
}
DISTRACT = {
 "kpr": "Kredit Pemilikan Rumah. KPR ND tersedia dengan tenor hingga 20 tahun. Pengajuan dilakukan melalui cabang dengan dokumen penghasilan.",
 "valas": "Rekening valuta asing. Tabungan valas tersedia dalam USD, SGD, dan JPY dengan setoran awal setara USD 100.",
 "asuransi": "Produk bancassurance. Bank ND bekerja sama dengan perusahaan asuransi rekanan untuk produk perlindungan jiwa dan kesehatan.",
}
docs = [{"doc_id": k, "text": v} for k, v in {**KB, **DISTRACT}.items()]
json.dump(docs, open("data/kb.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({k: v[2] for k, v in I.items()}, open("data/escalate_intents.json", "w"), indent=1)
print(len(rows), "utterances,", len(I), "intents,", len(docs), "KB docs")
