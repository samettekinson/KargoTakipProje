import os
import sqlite3
import random
import base64
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns

st.set_page_config(
    page_title="Kargo Lojistik Performans Paneli",
    page_icon="📦",
    layout="wide"
)

st.title("Abdülsamet Kısacık - Kargo Takip Uygulaması")

sns.set_theme(style="whitegrid")

PROJE_KLASORU = Path(__file__).parent
VERITABANI_YOLU = PROJE_KLASORU / "kargo.db"
BANNER_YOLU = PROJE_KLASORU / "images" / "banner.png"


if BANNER_YOLU.exists():
    with open(BANNER_YOLU, "rb") as dosya:
        resim_verisi = base64.b64encode(dosya.read()).decode()

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image:
                linear-gradient(
                    rgba(255, 255, 255, 0.82),
                    rgba(255, 255, 255, 0.82)
                ),
                url("data:image/png;base64,{resim_verisi}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}
        [data-testid="stSidebar"] {{
            background-color: rgba(245, 247, 250, 0.94);
        }}
        .block-container {{
            background-color: rgba(255, 255, 255, 0.86);
            border-radius: 15px;
            padding: 2rem;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )


def veritabani_baglantisi():
    return sqlite3.connect(VERITABANI_YOLU)


def tablo_olustur():
    conn = veritabani_baglantisi()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS kargolar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            takip_no TEXT UNIQUE,
            gonderici TEXT,
            alici TEXT,
            cikis_sehri TEXT,
            varis_sehri TEXT,
            kurye TEXT,
            hizmet_turu TEXT,
            durum TEXT,
            cikis_tarihi TEXT,
            teslim_tarihi TEXT,
            ucret REAL
        )
        """
    )
    conn.commit()
    conn.close()


def ornek_veri_ekle():
    conn = veritabani_baglantisi()
    mevcut_kayit = pd.read_sql("SELECT COUNT(*) AS toplam FROM kargolar", conn)

    if mevcut_kayit.iloc[0]["toplam"] == 0:
        random.seed(42)

        kuryeler = [
            "Ahmet Yılmaz",
            "Mehmet Kaya",
            "Ayşe Demir",
            "Zeynep Çelik",
            "Ali Şahin"
        ]
        sehirler = [
            "Zonguldak",
            "İstanbul",
            "Ankara",
            "İzmir",
            "Bursa",
            "Samsun",
            "Antalya"
        ]
        durumlar = [
            "Teslim Edildi",
            "Dağıtımda",
            "Transfer Merkezinde",
            "Hazırlanıyor"
        ]
        hizmetler = ["Standart", "Ekspres", "Aynı Gün"]

        for i in range(30):
            takip_no = f"KRG{10000 + i}"
            cikis = random.choice(sehirler)
            varis = random.choice(sehirler)
            while varis == cikis:
                varis = random.choice(sehirler)

            cikis_tarihi = datetime.now() - timedelta(days=random.randint(0, 20))
            durum = random.choice(durumlar)

            if durum == "Teslim Edildi":
                teslim_tarihi = (
                    cikis_tarihi + timedelta(days=random.randint(1, 5))
                ).strftime("%Y-%m-%d")
            else:
                teslim_tarihi = None

            veri = (
                takip_no,
                f"Gönderici {i + 1}",
                f"Alıcı {i + 1}",
                cikis,
                varis,
                random.choice(kuryeler),
                random.choice(hizmetler),
                durum,
                cikis_tarihi.strftime("%Y-%m-%d"),
                teslim_tarihi,
                round(random.uniform(75, 450), 2)
            )

            conn.execute(
                """
                INSERT INTO kargolar (
                    takip_no, gonderici, alici, cikis_sehri, varis_sehri,
                    kurye, hizmet_turu, durum, cikis_tarihi, teslim_tarihi, ucret
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                veri
            )

        conn.commit()

    conn.close()


GUMRUK_NEDENLERI = {
    "Eksik fatura / belge": "Faturayı ve istenen belgeleri gümrüğe iletin.",
    "Gümrük vergisi ödenmedi": "Gümrük vergisini ödeyin.",
    "İzne tabi ürün": "İlgili kurumdan izin belgesi alın.",
    "Fiziki muayene bekliyor": "Muayene sonucunu bekleyin."
}


def gumruk_hazirla():
    conn = veritabani_baglantisi()
    sutunlar = [s[1] for s in conn.execute("PRAGMA table_info(kargolar)")]
    if "gumruk_nedeni" not in sutunlar:
        conn.execute("ALTER TABLE kargolar ADD COLUMN gumruk_nedeni TEXT")

    ulkeler = ["Almanya", "Çin", "ABD", "İtalya"]
    varislar = ["Zonguldak", "İstanbul", "Ankara", "İzmir"]
    for i, neden in enumerate(GUMRUK_NEDENLERI):
        tarih = datetime.now() - timedelta(days=3 + i * 2)
        conn.execute(
            """
            INSERT OR IGNORE INTO kargolar (
                takip_no, gonderici, alici, cikis_sehri, varis_sehri, kurye,
                hizmet_turu, durum, cikis_tarihi, teslim_tarihi, ucret, gumruk_nedeni
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (f"KRG{20000 + i}", f"Yurt Dışı Gönderici {i + 1}", f"Alıcı {31 + i}",
             ulkeler[i], varislar[i], "Atanmadı", "Standart", "Gümrükte",
             tarih.strftime("%Y-%m-%d"), None, 350.0 + i * 40, neden)
        )
    conn.commit()
    conn.close()


def gumrukten_gecir(takip_no):
    conn = veritabani_baglantisi()
    conn.execute(
        "UPDATE kargolar SET durum = 'Transfer Merkezinde', gumruk_nedeni = NULL "
        "WHERE takip_no = ?",
        (takip_no,)
    )
    conn.commit()
    conn.close()


def personel_girisi():
    sifre = os.environ.get("PERSONEL_SIFRE")
    if not sifre:
        st.error("PERSONEL_SIFRE tanımlanmadığı için personel işlemleri kapalı.")
        return False
    if st.session_state.get("personel"):
        return True
    girilen = st.text_input("Personel şifresi", type="password")
    if girilen == sifre:
        st.session_state["personel"] = True
        st.rerun()
    elif girilen:
        st.error("Şifre yanlış.")
    return False


def maskele(ad):
    return " ".join(k[:2] + "***" for k in str(ad).split())


def tahmini_teslim(kargo):
    if kargo["durum"] == "Teslim Edildi":
        if pd.isna(kargo["teslim_tarihi"]):
            return "Teslim edildi"
        return f"Teslim edildi: {kargo['teslim_tarihi'].date()}"
    if kargo["durum"] == "Gümrükte":
        return "Gümrük işlemi bitince belli olacak"
    gun = {"Standart": 4, "Ekspres": 2, "Aynı Gün": 0}.get(kargo["hizmet_turu"], 4)
    tarih = (kargo["cikis_tarihi"] + timedelta(days=gun)).date()
    if tarih < datetime.now().date():
        return f"Gecikmede (beklenen: {tarih})"
    return str(tarih)


def durum_guncelle(takip_no, durum, neden):
    teslim = datetime.now().strftime("%Y-%m-%d") if durum == "Teslim Edildi" else None
    conn = veritabani_baglantisi()
    conn.execute(
        "UPDATE kargolar SET durum = ?, teslim_tarihi = ?, gumruk_nedeni = ? "
        "WHERE takip_no = ?",
        (durum, teslim, neden, takip_no)
    )
    conn.commit()
    conn.close()


def verileri_getir():
    conn = veritabani_baglantisi()
    df = pd.read_sql("SELECT * FROM kargolar ORDER BY id DESC", conn)
    conn.close()

    df["cikis_tarihi"] = pd.to_datetime(df["cikis_tarihi"], errors="coerce")
    df["teslim_tarihi"] = pd.to_datetime(df["teslim_tarihi"], errors="coerce")
    df["teslimat_suresi"] = (df["teslim_tarihi"] - df["cikis_tarihi"]).dt.days
    return df


def kargo_ekle(veriler):
    conn = veritabani_baglantisi()
    try:
        conn.execute(
            """
            INSERT INTO kargolar (
                takip_no, gonderici, alici, cikis_sehri, varis_sehri,
                kurye, hizmet_turu, durum, cikis_tarihi, teslim_tarihi, ucret, gumruk_nedeni
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            veriler
        )
        conn.commit()
        st.success("Yeni kargo başarıyla eklendi.")
    except sqlite3.IntegrityError:
        st.error("Bu takip numarası zaten kullanılıyor.")
    finally:
        conn.close()


def grafik_goster(fig):
    st.pyplot(fig)
    plt.close(fig)


tablo_olustur()
ornek_veri_ekle()
gumruk_hazirla()
df = verileri_getir()

subeler = pd.DataFrame({
    "sube": [
        "Zonguldak Merkez Şubesi",
        "İstanbul Kadıköy Şubesi",
        "Ankara Çankaya Şubesi",
        "İzmir Konak Şubesi",
        "Bursa Osmangazi Şubesi",
        "Antalya Muratpaşa Şubesi",
        "Samsun İlkadım Şubesi",
        "Kocaeli İzmit Şubesi",
        "Adana Seyhan Şubesi",
        "Trabzon Ortahisar Şubesi"
    ],
    "sehir": [
        "Zonguldak",
        "İstanbul",
        "Ankara",
        "İzmir",
        "Bursa",
        "Antalya",
        "Samsun",
        "Kocaeli",
        "Adana",
        "Trabzon"
    ],
    "latitude": [
        41.4564, 40.9907, 39.9208, 38.4237, 40.1950,
        36.8969, 41.2867, 40.7654, 37.0000, 41.0015
    ],
    "longitude": [
        31.7987, 29.0300, 32.8541, 27.1428, 29.0600,
        30.7133, 36.3300, 29.9408, 35.3213, 39.7178
    ],
    "kargo_kapasitesi": [250, 1200, 1500, 1100, 900, 750, 600, 850, 700, 500]
})

st.sidebar.title("📦 Kargo Paneli")
sayfa = st.sidebar.radio(
    "Sayfa seçiniz:",
    [
        "Genel Dashboard",
        "Kargo Takip",
        "Gümrükteki Kargolar",
        "Şube Haritası",
        "Yeni Kargo Ekle",
        "Durum Güncelle",
        "Tüm Kargolar"
    ]
)


if sayfa in ["Yeni Kargo Ekle", "Durum Güncelle", "Tüm Kargolar"]:
    if not personel_girisi():
        st.stop()


if sayfa == "Genel Dashboard":
    st.title("📊 Kargo ve Lojistik Performans Paneli")
    st.write("Bu panelde kargo operasyonlarına ait veriler analiz edilmektedir.")

    toplam_kargo = len(df)
    teslim_edilen = len(df[df["durum"] == "Teslim Edildi"])
    bekleyen = toplam_kargo - teslim_edilen
    toplam_gelir = float(df["ucret"].sum()) if toplam_kargo > 0 else 0.0
    teslimat_orani = (teslim_edilen / toplam_kargo * 100) if toplam_kargo > 0 else 0

    kolon1, kolon2, kolon3, kolon4 = st.columns(4)
    kolon1.metric("Toplam Kargo", toplam_kargo)
    kolon2.metric("Teslim Edilen", teslim_edilen)
    kolon3.metric("Bekleyen Kargo", bekleyen)
    kolon4.metric("Toplam Gelir", f"{toplam_gelir:,.2f} TL")
    st.info(f"Genel teslimat oranı: %{teslimat_orani:.1f}")
    st.divider()

    grafik1, grafik2 = st.columns(2)

    with grafik1:
        st.subheader("Kargo Durumları")
        durum_sayilari = df["durum"].value_counts()
        fig, ax = plt.subplots(figsize=(7, 4))
        sns.barplot(
            x=durum_sayilari.index,
            y=durum_sayilari.values,
            hue=durum_sayilari.index,
            palette="viridis",
            legend=False,
            ax=ax
        )
        ax.set_xlabel("Kargo Durumu")
        ax.set_ylabel("Kargo Sayısı")
        ax.tick_params(axis="x", rotation=25)
        grafik_goster(fig)

    with grafik2:
        st.subheader("Hizmet Türlerine Göre Dağılım")
        hizmet_sayilari = df["hizmet_turu"].value_counts()
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.pie(
            hizmet_sayilari.values,
            labels=hizmet_sayilari.index,
            autopct="%1.1f%%",
            startangle=90
        )
        ax.set_title("Hizmet Türleri")
        grafik_goster(fig)

    st.subheader("Kuryelerin Teslim Edilen Kargo Sayıları")
    kurye_performansi = (
        df[df["durum"] == "Teslim Edildi"]
        .groupby("kurye")
        .size()
        .sort_values(ascending=False)
    )

    if kurye_performansi.empty:
        st.info("Henüz teslim edilen kargo bulunmamaktadır.")
    else:
        fig, ax = plt.subplots(figsize=(10, 4))
        sns.barplot(
            x=kurye_performansi.index,
            y=kurye_performansi.values,
            hue=kurye_performansi.index,
            palette="magma",
            legend=False,
            ax=ax
        )
        ax.set_xlabel("Kurye")
        ax.set_ylabel("Teslim Edilen Kargo Sayısı")
        ax.tick_params(axis="x", rotation=25)
        grafik_goster(fig)


elif sayfa == "Kargo Takip":
    st.title("🔎 Kargo Takip")
    st.write(
        "Takip numaranızı girerek kargonuzun mevcut durumunu "
        "ve bulunduğu aşamayı öğrenebilirsiniz."
    )

    takip_no = st.text_input(
        "Kargo takip numarası:"
    ).strip().upper()

    sorgula = st.button("🔍 Kargoyu Sorgula", type="primary")

    if sorgula:
        if takip_no == "":
            st.warning("Lütfen bir kargo takip numarası giriniz.")
        else:
            sonuc = df[df["takip_no"].str.upper() == takip_no]

            if sonuc.empty:
                st.error("Bu takip numarasına ait kargo bulunamadı.")
            else:
                kargo = sonuc.iloc[0]
                durum = kargo["durum"]

                durum_bilgileri = {
                    "Hazırlanıyor": {
                        "konum": f"{kargo['cikis_sehri']} şubesi",
                        "ilerleme": 0.20,
                        "mesaj": "Kargonuz hazırlanıyor."
                    },
                    "Gümrükte": {
                        "konum": "Gümrük müdürlüğünde",
                        "ilerleme": 0.35,
                        "mesaj": "Kargonuz gümrükte bekliyor."
                    },
                    "Transfer Merkezinde": {
                        "konum": "Transfer merkezinde",
                        "ilerleme": 0.50,
                        "mesaj": "Kargonuz transfer merkezine ulaştı."
                    },
                    "Dağıtımda": {
                        "konum": f"{kargo['varis_sehri']} dağıtım şubesi",
                        "ilerleme": 0.80,
                        "mesaj": "Kargonuz dağıtıma çıkarıldı."
                    },
                    "Teslim Edildi": {
                        "konum": kargo["varis_sehri"],
                        "ilerleme": 1.00,
                        "mesaj": "Kargonuz alıcıya teslim edildi."
                    }
                }

                bilgi = durum_bilgileri.get(
                    durum,
                    {
                        "konum": "Bilinmiyor",
                        "ilerleme": 0.0,
                        "mesaj": "Kargo durumu bilinmiyor."
                    }
                )

                if durum == "Gümrükte":
                    neden = kargo["gumruk_nedeni"]
                    st.warning(
                        f"⚠️ {bilgi['mesaj']} Neden: {neden}. "
                        f"Yapmanız gereken: {GUMRUK_NEDENLERI.get(neden, 'Şubeyle iletişime geçin.')}"
                    )
                else:
                    st.success(f"✅ {bilgi['mesaj']}")
                st.subheader(f"📦 Kargo Durumu: {durum}")
                st.write(f"**Mevcut konum:** {bilgi['konum']}")
                st.progress(
                    bilgi["ilerleme"],
                    text=f"Teslimat ilerlemesi: %{bilgi['ilerleme'] * 100:.0f}"
                )
                st.divider()

                bilgi1, bilgi2, bilgi3 = st.columns(3)

                with bilgi1:
                    st.metric("Takip Numarası", kargo["takip_no"])
                    st.write(f"**Gönderici:** {maskele(kargo['gonderici'])}")
                    st.write(f"**Çıkış Şehri:** {kargo['cikis_sehri']}")

                with bilgi2:
                    st.write(f"**Alıcı:** {maskele(kargo['alici'])}")
                    st.write(f"**Varış Şehri:** {kargo['varis_sehri']}")
                    st.write(f"**Kurye:** {kargo['kurye']}")

                with bilgi3:
                    st.write(f"**Hizmet Türü:** {kargo['hizmet_turu']}")
                    st.write(f"**Çıkış Tarihi:** {kargo['cikis_tarihi'].date()}")
                    st.write(f"**Tahmini Teslim:** {tahmini_teslim(kargo)}")
                    st.write(f"**Kargo Ücreti:** {kargo['ucret']:.2f} TL")

                st.divider()
                st.subheader("🚚 Kargo Hareketleri")

                hareketler = [
                    ("Hazırlanıyor", "Kargo hazırlanıyor"),
                    ("Transfer Merkezinde", "Transfer merkezine ulaştı"),
                    ("Dağıtımda", "Dağıtıma çıkarıldı"),
                    ("Teslim Edildi", "Alıcıya teslim edildi")
                ]
                durum_siralari = {
                    "Hazırlanıyor": 0,
                    "Transfer Merkezinde": 1,
                    "Dağıtımda": 2,
                    "Teslim Edildi": 3
                }
                mevcut_sira = durum_siralari.get(durum, 0)

                if durum == "Gümrükte":
                    hareketler.insert(1, ("Gümrükte", "Gümrükte bekliyor"))
                    mevcut_sira = 1

                for sira, (durum_adi, aciklama) in enumerate(hareketler):
                    if sira <= mevcut_sira:
                        st.success(f"✅ {aciklama}")
                    else:
                        st.write(f"⚪ {aciklama}")


elif sayfa == "Gümrükteki Kargolar":
    st.title("🛃 Gümrükte Takılan Kargolar")
    gumruk = df[df["durum"] == "Gümrükte"].copy()

    if gumruk.empty:
        st.success("Gümrükte bekleyen kargo yok.")
    else:
        gumruk["bekleme_gunu"] = (
            pd.Timestamp.today().normalize() - gumruk["cikis_tarihi"]
        ).dt.days
        gumruk["yapilacak_islem"] = gumruk["gumruk_nedeni"].map(GUMRUK_NEDENLERI)
        st.metric("Bekleyen Kargo", len(gumruk))
        st.dataframe(
            gumruk[["takip_no", "cikis_sehri", "varis_sehri", "gumruk_nedeni",
                    "yapilacak_islem", "bekleme_gunu"]].rename(columns={
                        "takip_no": "Takip No", "cikis_sehri": "Geldiği Yer",
                        "varis_sehri": "Varış", "gumruk_nedeni": "Takılma Nedeni",
                        "yapilacak_islem": "Yapılacak İşlem",
                        "bekleme_gunu": "Çıkıştan Beri (gün)"
                    }),
            use_container_width=True,
            hide_index=True
        )
        if personel_girisi():
            secilen = st.selectbox("İşlemi tamamlanan kargo:", gumruk["takip_no"])
            if st.button("✅ Gümrükten Geçir"):
                gumrukten_gecir(secilen)
                st.rerun()


elif sayfa == "Şube Haritası":
    st.title("🗺️ Türkiye Kargo Şubeleri")
    st.write(
        "Türkiye genelindeki kargo şubelerinin konumlarını "
        "harita üzerinden inceleyebilirsiniz."
    )

    st.subheader("📍 Şubelerin Harita Üzerindeki Konumları")
    harita_verisi = subeler.rename(
        columns={"latitude": "lat", "longitude": "lon"}
    )
    st.map(harita_verisi)

    st.subheader("🏢 Şube Bilgileri")
    secilen_sehir = st.selectbox(
        "Şehre göre filtrele:",
        ["Tüm Şehirler"] + sorted(subeler["sehir"].unique())
    )

    if secilen_sehir == "Tüm Şehirler":
        filtrelenmis_subeler = subeler
    else:
        filtrelenmis_subeler = subeler[subeler["sehir"] == secilen_sehir]

    st.dataframe(
        filtrelenmis_subeler,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("📊 Şubelere Göre Kargo Kapasitesi")
    fig, eksen = plt.subplots(figsize=(10, 5))
    sns.barplot(
        data=filtrelenmis_subeler,
        x="sube",
        y="kargo_kapasitesi",
        hue="sube",
        palette="Blues_d",
        legend=False,
        ax=eksen
    )
    eksen.set_xlabel("Şube")
    eksen.set_ylabel("Günlük Kargo Kapasitesi")
    eksen.tick_params(axis="x", rotation=45)
    grafik_goster(fig)


elif sayfa == "Yeni Kargo Ekle":
    st.title("➕ Yeni Kargo Kaydı Ekle")

    with st.container():
        takip_no_yeni = st.text_input("Takip numarası")
        gonderici = st.text_input("Gönderici adı")
        alici = st.text_input("Alıcı adı")

        kolon1, kolon2 = st.columns(2)

        with kolon1:
            cikis_sehri = st.text_input("Çıkış şehri")
            varis_sehri = st.text_input("Varış şehri")
            kurye = st.text_input("Kurye")

        with kolon2:
            hizmet_turu = st.selectbox(
                "Hizmet türü",
                ["Standart", "Ekspres", "Aynı Gün"]
            )
            durum = st.selectbox(
                "Kargo durumu",
                [
                    "Hazırlanıyor",
                    "Gümrükte",
                    "Transfer Merkezinde",
                    "Dağıtımda",
                    "Teslim Edildi"
                ]
            )
            gumruk_nedeni = None
            if durum == "Gümrükte":
                gumruk_nedeni = st.selectbox("Gümrük nedeni", list(GUMRUK_NEDENLERI))
            cikis_tarihi = st.date_input("Çıkış tarihi")
            agirlik = st.number_input(
                "Kargo ağırlığı (kg)",
                min_value=0.1,
                max_value=100.0,
                value=1.0,
                step=0.5
            )

            ek_ucretler = {
                "Standart": 0,
                "Ekspres": 50,
                "Aynı Gün": 100
            }
            ucret = 80 + agirlik * 20 + ek_ucretler[hizmet_turu]
            st.info(f"Hesaplanan kargo ücreti: **{ucret:.2f} TL**")

        gonder = st.button("Kargo Kaydını Oluştur")

        if gonder:
            if (
                takip_no_yeni == ""
                or gonderici == ""
                or alici == ""
                or cikis_sehri == ""
                or varis_sehri == ""
                or kurye == ""
            ):
                st.warning("Lütfen bütün alanları doldurunuz.")
            else:
                teslim_tarihi = (
                    str(cikis_tarihi) if durum == "Teslim Edildi" else None
                )
                yeni_veri = (
                    takip_no_yeni.upper(),
                    gonderici,
                    alici,
                    cikis_sehri,
                    varis_sehri,
                    kurye,
                    hizmet_turu,
                    durum,
                    str(cikis_tarihi),
                    teslim_tarihi,
                    ucret,
                    gumruk_nedeni
                )
                kargo_ekle(yeni_veri)


elif sayfa == "Durum Güncelle":
    st.title("✏️ Kargo Durumu Güncelle")
    secilen_no = st.selectbox("Takip numarası:", df["takip_no"])
    mevcut = df[df["takip_no"] == secilen_no].iloc[0]["durum"]
    st.write(f"**Şu anki durum:** {mevcut}")
    yeni_durum = st.selectbox(
        "Yeni durum:",
        ["Hazırlanıyor", "Gümrükte", "Transfer Merkezinde",
         "Dağıtımda", "Teslim Edildi"]
    )
    neden = None
    if yeni_durum == "Gümrükte":
        neden = st.selectbox("Gümrük nedeni", list(GUMRUK_NEDENLERI))
    if st.button("Güncelle", type="primary"):
        durum_guncelle(secilen_no, yeni_durum, neden)
        st.success(f"{secilen_no} güncellendi: {yeni_durum}")


elif sayfa == "Tüm Kargolar":
    st.title("📋 Tüm Kargo Kayıtları")

    durum_filtresi = st.multiselect(
        "Duruma göre filtrele:",
        options=list(df["durum"].unique()),
        default=list(df["durum"].unique())
    )

    filtrelenmis_df = df[df["durum"].isin(durum_filtresi)]

    st.dataframe(filtrelenmis_df, use_container_width=True)

    csv_verisi = filtrelenmis_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Kargo Kayıtlarını CSV Olarak İndir",
        data=csv_verisi,
        file_name="kargo_kayitlari.csv",
        mime="text/csv"
    )

    st.subheader("Sayısal Özet")
    st.write(filtrelenmis_df[["ucret", "teslimat_suresi"]].describe())