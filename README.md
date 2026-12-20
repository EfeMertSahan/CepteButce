# CepteButce

# CepteBütçe – Web Sürümü

Kurulum gerekmez: `index.html` dosyasını tarayıcıda açın.
Demo hesap: **asli@ceptebutce.com / 12345678** (veya "Kayıt Ol" ile kendi hesabınızı oluşturun).

Veriler tarayıcının localStorage alanında tutulur (sunucu ve veritabanı yoktur).

## Özellikler
Kayıt / giriş / çıkış · işlem ekleme, **düzenleme ve silme** · bütçe limiti uyarısı (%80 / aşım) · aylık raporlar, kategori dağılımı, CSV indirme ·
tasarruf hedefleri ve ilerleme çubuğu · 6 rozet · profil ve şifre değiştirme.

## Testler
`testler/web_testleri.py` tarayıcıda (Playwright + Chromium) çalışan 128 senaryodur.
```
pip install playwright && playwright install chromium
cd testler
WEB_DIR=.. python web_testleri.py sonuc.json
```
Test turlarının ham sonuçları `testler/sonuclar/` klasöründedir (tur1: 92 geçti / 36 kaldı, tur2: 36 yeniden test, tur3: 128 / 128 geçti).
