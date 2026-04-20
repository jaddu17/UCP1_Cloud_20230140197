import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
import random
import time
from datetime import datetime

# =========================
# MongoDB Connection
# =========================
client = MongoClient(
    'mongodb+srv://shafajaddu:Shafa2006@pertemuan2.bdxjxjs.mongodb.net/')
db = client['news_db']
collection = db['cnbc_news']


def crawl_cnbc():
    base_url = "https://www.cnbcindonesia.com/news"

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    # 🔥 keyword (tema sustainability)
    keywords = [
        "energi", "listrik", "bbm", "pln",
        "iklim", "cuaca", "panas",
        "karbon", "emisi", "hijau", "lingkungan"
    ]

    max_page = 3
    page = 1

    while page <= max_page:
        url = f"{base_url}?page={page}"
        print(f"\n📄 Crawling halaman {page}: {url}")

        res = requests.get(url, headers=headers)
        soup = BeautifulSoup(res.text, 'lxml')

        articles = soup.find_all("article")
        print(f"👉 Jumlah artikel: {len(articles)}")

        if not articles:
            print("❌ Tidak ada artikel, stop.")
            break

        for artikel in articles:
            try:
                # =====================
                # LINK & JUDUL
                # =====================
                link_tag = artikel.find("a")
                judul_tag = artikel.find("h2")

                if not link_tag or not judul_tag:
                    continue

                link = link_tag.get("href")
                judul = judul_tag.text.strip()

                if not link or not judul:
                    continue

                print(f"🔗 {judul[:60]}")

                # =====================
                # DETAIL PAGE
                # =====================
                detail_res = requests.get(link, headers=headers)
                detail_soup = BeautifulSoup(detail_res.text, 'lxml')

                # =====================
                # ISI BERITA
                # =====================
                isi_container = detail_soup.find("div", class_="detail-text")

                if isi_container:
                    isi_list = [
                        p.text.strip()
                        for p in isi_container.find_all("p")
                        if p.text.strip()
                    ]
                    isi = " ".join(isi_list)
                else:
                    isi = ""

                # =====================
                # 🔥 FILTER (JUDUL + ISI)
                # =====================
                full_text = (judul + " " + isi).lower()

                if not any(k in full_text for k in keywords):
                    continue

                # =====================
                # TANGGAL (SUPER FIX)
                # =====================
                tanggal = "tidak ditemukan"

                # 1. meta paling umum (WAJIB)
                meta = detail_soup.find("meta", property="article:published_time")
                if meta and meta.get("content"):
                    tanggal = meta["content"]

                # 2. meta alternatif CNBC
                if tanggal == "tidak ditemukan":
                    meta2 = detail_soup.find("meta", attrs={"name": "publishdate"})
                    if meta2 and meta2.get("content"):
                        tanggal = meta2["content"]

                # 3. ambil dari time tag
                if tanggal == "tidak ditemukan":
                    time_tag = detail_soup.find("time")
                    if time_tag:
                        tanggal = time_tag.text.strip()

                # 4. ambil dari div date (backup)
                if tanggal == "tidak ditemukan":
                    date_div = detail_soup.find("div", class_="date")
                    if date_div:
                        tanggal = date_div.text.strip()

                # 5. ambil dari JSON-LD (PALING AKURAT 🔥)
                if tanggal == "tidak ditemukan":
                    scripts = detail_soup.find_all("script", type="application/ld+json")
                    for script in scripts:
                        if script.string and "datePublished" in script.string:
                            import json
                            try:
                                data_json = json.loads(script.string)
                                if isinstance(data_json, dict) and "datePublished" in data_json:
                                    tanggal = data_json["datePublished"]
                                    break
                            except:
                                continue

                # =====================
                # AUTHOR
                # =====================
                author_meta = detail_soup.find("meta", attrs={"name": "author"})
                author = author_meta["content"] if author_meta else "tidak ditemukan"

                # =====================
                # KATEGORI
                # =====================
                kategori = "tidak ditemukan"

                meta_kat = detail_soup.find("meta", property="article:section")
                if meta_kat and meta_kat.get("content"):
                    kategori = meta_kat["content"]

                if kategori == "tidak ditemukan":
                    try:
                        kategori = link.split("/")[3].capitalize()
                    except:
                        pass

                # =====================
                # THUMBNAIL
                # =====================
                thumb = detail_soup.find("meta", property="og:image")
                thumbnail = thumb["content"] if thumb else "tidak ditemukan"

                # =====================
                # SIMPAN (TANPA DUPLIKAT BLOCK)
                # =====================
                data = {
                    "url": link,
                    "judul": judul,
                    "tanggal": tanggal,
                    "author": author,
                    "kategori": kategori,
                    "isi_berita": isi,
                    "thumbnail": thumbnail,
                    "created_at": datetime.now()   # 🔥 penting untuk scheduler
                }

                collection.insert_one(data)

                print("✅ disimpan")
                print("📊 total data:", collection.count_documents({}))

                time.sleep(random.uniform(1, 2))

            except Exception as e:
                print("❌ error:", e)

        page += 1


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    print("🚀 Mulai crawling CNBC (FIX FINAL)...")
    crawl_cnbc()
    print("🎉 Selesai!")