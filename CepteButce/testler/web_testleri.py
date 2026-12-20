"""CepteBütçe WEB sürümü – tarayıcıda çalışan test senaryoları (Playwright + Chromium).

Her senaryo yeni bir tarayıcı oturumunda (boş localStorage) gerçek kullanıcı adımlarını uygular:
formu doldurur, düğmeye tıklar, ekrandaki metni/rengi okur, localStorage kaydını denetler.

Çalıştırma:  WEB_DIR=../v2 python web_testleri.py sonuc.json [test_no ...]
"""
import json, os, random, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

WEB = Path(os.environ.get("WEB_DIR", "../v2")).resolve()
URL = WEB.joinpath("index.html").as_uri()
DEMO = ("asli@ceptebutce.com", "12345678")


class Eksik(Exception):
    """Beklenen arayüz öğesi bulunamadı (özellik yok)."""


TESTLER = []
def tc(uc, ad, girdi, beklenen, tip="Arayüz"):
    def deco(fn):
        TESTLER.append(dict(uc=uc, ad=ad, girdi=girdi, beklenen=beklenen, tip=tip, fn=fn))
        return fn
    return deco


class Site:
    """Yeni bir tarayıcı oturumu + sık kullanılan kullanıcı adımları."""
    def __init__(self, br, genislik=1366, init_js=None):
        self.ctx = br.new_context(viewport={"width": genislik, "height": 800}, accept_downloads=True)
        if init_js:
            self.ctx.add_init_script(init_js)
        self.pg = self.ctx.new_page()
        self.hatalar = []
        self.pg.on("pageerror", lambda e: self.hatalar.append(str(e)))
        self.pg.goto(URL)
        self.pg.wait_for_selector("#auth-view")
        self.email = None

    def kapat(self):
        self.ctx.close()

    # --- kimlik ---
    def kayit(self, ad, email, sifre):
        pg = self.pg
        if not pg.is_visible("#register-form"):
            pg.click("[data-switch=register]")
        pg.fill("#reg-name", ad); pg.fill("#reg-email", email); pg.fill("#reg-pass", sifre)
        pg.click("#register-form button[type=submit]")
        hata = pg.inner_text("#register-error") if pg.is_visible("#register-error") else None
        if hata is None:
            self.email = email.strip().lower()
        return hata

    def giris(self, email, sifre):
        pg = self.pg
        if not pg.is_visible("#login-form"):
            pg.click("[data-switch=login]")
        pg.fill("#login-email", email); pg.fill("#login-pass", sifre)
        pg.click("#login-form button[type=submit]")
        hata = pg.inner_text("#login-error") if pg.is_visible("#login-error") else None
        if hata is None:
            self.email = email.strip().lower()
        return hata

    def yeni(self, ad="Test Kullanıcı", email="test@mail.com", sifre="123456"):
        assert self.kayit(ad, email, sifre) is None
        return self

    def demo(self):
        assert self.giris(*DEMO) is None
        return self

    # --- gezinme ---
    def git(self, gorunum):
        self.pg.evaluate(f"document.querySelector('[data-view={gorunum}]').click()")
        self.pg.wait_for_timeout(60)

    # --- işlemler ---
    def form_doldur(self, tur, tutar, kat=None, tarih="2026-11-20", acik=""):
        pg = self.pg
        self.git("dashboard")
        pg.click(f".seg-btn[data-type={tur}]")
        pg.fill("#tx-amount", tutar)
        if kat:
            pg.select_option("#tx-category", kat)
        pg.fill("#tx-date", tarih)
        pg.fill("#tx-desc", acik)

    def islem(self, tur, tutar, kat=None, tarih="2026-11-20", acik=""):
        """Formu doldurup gönderir; hata mesajı varsa döndürür."""
        self.form_doldur(tur, tutar, kat, tarih, acik)
        self.pg.click("#tx-form button[type=submit]")
        return self.pg.inner_text("#tx-error") if self.pg.is_visible("#tx-error") else None

    def veri(self):
        return self.pg.evaluate("(k) => JSON.parse(localStorage.getItem(k))", f"cb_data_{self.email}")

    def seed(self, islemler=None, hedefler=None, rozetler=None):
        """Kullanıcı verisini doğrudan yazıp sayfayı yeniler (oturum korunur)."""
        d = self.veri()
        for i, t in enumerate(islemler or []):
            d["transactions"].append({"id": f"s{i:05d}", "description": "", **t})
        for i, g in enumerate(hedefler or []):
            d["goals"].append({"id": f"g{i}", **g})
        if rozetler is not None:
            d["badges"] = rozetler
        self.pg.evaluate("([k, v]) => localStorage.setItem(k, JSON.stringify(v))", [f"cb_data_{self.email}", d])
        self.pg.reload()
        self.pg.wait_for_selector("#app-view:not([hidden])")

    def satirlar(self):
        return self.pg.eval_on_selector_all("#tx-body tr", "els => els.map(e => e.innerText.replace(/\\s+/g,' ').trim())")

    def uyari(self):
        """(görünür mü, metin, kırmızı mı)"""
        g = not self.pg.eval_on_selector("#budget-alert", "e => e.hidden")
        return g, (self.pg.inner_text("#budget-alert-text") if g else ""), self.pg.eval_on_selector("#budget-alert", "e => e.classList.contains('danger')")

    def toast(self):
        return self.pg.inner_text("#toast") if self.pg.is_visible("#toast") else ""

    def rapor(self, donem=None):
        self.git("reports")
        if donem:
            self.pg.select_option("#period-select", donem)
        pg = self.pg
        return {k: pg.inner_text(f"#{k}") for k in ("st-income", "st-expense", "st-balance", "donut-total")}

    def legend(self):
        return self.pg.eval_on_selector_all("#legend li", "els => els.map(e => e.innerText.replace(/\\s+/g,' ').trim())")

    # --- hedef ---
    def hedef_ekle(self, ad, tutar):
        self.git("goals")
        self.pg.fill("#goal-name", ad); self.pg.fill("#goal-target", tutar)
        self.pg.click("#goal-form button[type=submit]")
        return self.pg.inner_text("#goal-error") if self.pg.is_visible("#goal-error") else None

    def ayir(self, sira, tutar):
        """sira: 1 tabanlı hedef kartı; hata mesajı varsa döndürür."""
        pg = self.pg
        pg.click(f"#goal-grid article:nth-child({sira}) [data-deposit]")
        pg.fill("#modal-amount", tutar)
        pg.click("#modal-ok")
        return pg.inner_text("#modal-error") if pg.is_visible("#modal-error") else None

    def kart(self, sira):
        return self.pg.inner_text(f"#goal-grid article:nth-child({sira})").replace("\n", " ")

    def cubuk(self, sira):
        return int(self.pg.get_attribute(f"#goal-grid article:nth-child({sira}) [role=progressbar]", "aria-valuenow"))

    def rozetler(self):
        return self.veri().get("badges", {})

    # --- işlem düzenle / sil düğmeleri (v2) ---
    def dugme(self, sira, tur):
        el = self.pg.query_selector(f"#tx-body tr:nth-child({sira}) [data-{tur}]")
        if el is None:
            raise Eksik(f"İşlem listesinin {sira}. satırında {'düzenle' if tur == 'edit' else 'sil'} düğmesi bulunmuyor.")
        return el


def T(m):
    return m


# ================================================================================ UC-01 KAYIT OL
@tc("UC-01 Kayıt Ol", "Geçerli bilgilerle kayıt", "Ad: Ayşe Yılmaz, e-posta: ayse@mail.com, şifre: abcdef",
    "Hesap oluşur, uygulama açılır, ad üst çubukta görünür, hesap kayıtlıdır.")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ayşe Yılmaz", "ayse@mail.com", "abcdef")
        kayitli = s.pg.evaluate("'ayse@mail.com' in JSON.parse(localStorage.getItem('cb_users'))")
        ad = s.pg.inner_text("#side-name") if s.pg.is_visible("#app-view") else ""
        return h is None and kayitli and ad == "Ayşe Yılmaz", f"Hata: {h}; uygulama açıldı: {s.pg.is_visible('#app-view')}; üst çubukta ad: '{ad}'; hesap kayıtlı: {kayitli}"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Aynı e-posta ile ikinci kez kayıt", "Demo hesabın e-postası (asli@ceptebutce.com) ile kayıt",
    "Hata: 'Bu e-posta ile zaten bir hesap var.' İkinci hesap oluşmaz.")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Başka Biri", "asli@ceptebutce.com", "abcdef")
        return h == "Bu e-posta ile zaten bir hesap var.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Aynı e-posta büyük harfle ikinci kez kayıt", "ASLI@CEPTEBUTCE.COM",
    "E-posta büyük/küçük harf duyarsız; kayıt reddedilir.")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Başka Biri", "ASLI@CEPTEBUTCE.COM", "abcdef")
        return h == "Bu e-posta ile zaten bir hesap var.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Geçersiz e-posta biçimi", "E-posta: ali@mail (uzantı yok)", "Hata: 'Lütfen geçerli bir e-posta adresi girin.'")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ali Veli", "ali@mail", "abcdef")
        return h == "Lütfen geçerli bir e-posta adresi girin.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Boş e-posta", "E-posta: (boş)", "Hata: 'Lütfen geçerli bir e-posta adresi girin.'")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ali Veli", "", "abcdef")
        return h == "Lütfen geçerli bir e-posta adresi girin.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Şifre alt sınırın 1 eksiği (5 karakter) – sınır değer", "Şifre: abcde", "Hata: 'Şifre en az 6 karakter olmalı.'")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ali Veli", "ali@mail.com", "abcde")
        return h == "Şifre en az 6 karakter olmalı.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Şifre alt sınırda (6 karakter) – sınır değer", "Şifre: abcdef", "Kayıt başarılı olur.")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ali Veli", "ali@mail.com", "abcdef")
        return h is None, "Kayıt başarılı" if h is None else f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Ad çok kısa / yalnız boşluk (ad alt sınırı) – sınır değer", "Ad: 'A' ve '   '", "Hata: 'Lütfen adınızı ve soyadınızı girin.'")
def _(br):
    s = Site(br)
    try:
        a, b = s.kayit("A", "ali@mail.com", "abcdef"), s.kayit("   ", "ali@mail.com", "abcdef")
        return a == b == "Lütfen adınızı ve soyadınızı girin.", f"'A' → '{a}'; boşluk → '{b}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Ad iki karakter (alt sınır) kabul edilir – sınır değer", "Ad: 'Ay'", "Kayıt başarılı olur.")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ay", "ay@mail.com", "abcdef")
        return h is None, "Kayıt başarılı" if h is None else f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "E-posta başında/sonunda boşluk", "E-posta: '  ali@mail.com  '", "Boşluklar kırpılır; hesap ali@mail.com olarak oluşur.")
def _(br):
    s = Site(br)
    try:
        h = s.kayit("Ali Veli", "  ali@mail.com  ", "abcdef")
        var = s.pg.evaluate("'ali@mail.com' in JSON.parse(localStorage.getItem('cb_users'))")
        return h is None and var, f"Hata: {h}; 'ali@mail.com' kayıtlı: {var}"
    finally:
        s.kapat()


@tc("UC-01 Kayıt Ol", "Şifre düz metin olarak saklanmaz (Güvenlik)", "Şifre: gizli123 ile kayıt", "localStorage içinde 'gizli123' metni geçmez.")
def _(br):
    s = Site(br)
    try:
        s.kayit("Ali Veli", "ali@mail.com", "gizli123")
        ham = s.pg.evaluate("localStorage.getItem('cb_users')")
        return "gizli123" not in ham, f"Kayıtta şifre geçiyor mu: {'gizli123' in ham}"
    finally:
        s.kapat()


# ================================================================================ UC-02 GİRİŞ YAP
@tc("UC-02 Giriş Yap", "Doğru e-posta ve şifre ile giriş; kullanıcı adı ekranda", "asli@ceptebutce.com / 12345678",
    "Uygulama açılır; 'Aslı Yılmaz' adı ekranda görünür.")
def _(br):
    s = Site(br)
    try:
        h = s.giris(*DEMO)
        ad = s.pg.inner_text("#side-name")
        return h is None and ad == "Aslı Yılmaz" and s.pg.is_visible("#app-view"), f"Hata: {h}; ekrandaki ad: '{ad}'; uygulama açık: {s.pg.is_visible('#app-view')}"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Yanlış şifre ile giriş", "asli@ceptebutce.com / yanlis99", "Giriş reddedilir: 'E-posta veya şifre hatalı.'")
def _(br):
    s = Site(br)
    try:
        h = s.giris(DEMO[0], "yanlis99")
        return h == "E-posta veya şifre hatalı." and not s.pg.is_visible("#app-view"), f"Hata mesajı: '{h}'; uygulama açıldı mı: {s.pg.is_visible('#app-view')}"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Kayıtlı olmayan e-posta ile giriş", "yok@mail.com / 123456", "Aynı hata: 'E-posta veya şifre hatalı.'")
def _(br):
    s = Site(br)
    try:
        h = s.giris("yok@mail.com", "123456")
        return h == "E-posta veya şifre hatalı.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Boş şifre ile giriş", "E-posta dolu, şifre boş", "Hata: 'Lütfen şifrenizi girin.'")
def _(br):
    s = Site(br)
    try:
        h = s.giris(DEMO[0], "")
        return h == "Lütfen şifrenizi girin.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Boş e-posta ile giriş", "E-posta boş", "Hata: 'Lütfen geçerli bir e-posta adresi girin.'")
def _(br):
    s = Site(br)
    try:
        h = s.giris("", "12345678")
        return h == "Lütfen geçerli bir e-posta adresi girin.", f"Hata mesajı: '{h}'"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "E-posta büyük/küçük harf duyarsız giriş", "ASLI@CepteButce.COM / 12345678", "Giriş başarılı olur.")
def _(br):
    s = Site(br)
    try:
        h = s.giris("ASLI@CepteButce.COM", "12345678")
        return h is None and s.pg.is_visible("#app-view"), f"Hata: {h}; uygulama açık: {s.pg.is_visible('#app-view')}"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Şifre büyük/küçük harfe duyarlıdır", "Kayıt şifresi abcdef; giriş şifresi ABCDEF", "Giriş reddedilir.")
def _(br):
    s = Site(br)
    try:
        s.kayit("Ali Veli", "ali@mail.com", "abcdef")
        s.pg.evaluate("document.querySelector('#logout-btn').click()")
        h = s.giris("ali@mail.com", "ABCDEF")
        return h == "E-posta veya şifre hatalı.", f"ABCDEF ile giriş sonucu: '{h}'"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Hesapların verisi birbirinden ayrıdır (Güvenlik)", "A hesabı gider ekler; B hesabıyla giriş yapılır", "B hesabı A'nın işlemlerini görmez.")
def _(br):
    s = Site(br)
    try:
        s.yeni("Ali Veli", "ali@mail.com", "abcdef")
        s.islem("gider", "777", "Market", "2026-11-10", "A'nın gizli işlemi")
        s.pg.evaluate("document.querySelector('#logout-btn').click()")
        s.kayit("Berk Kaya", "berk@mail.com", "abcdef")
        sat = s.satirlar()
        return all("777" not in x for x in sat) and len(s.veri()["transactions"]) == 0, f"B hesabında görünen satırlar: {sat}"
    finally:
        s.kapat()


@tc("UC-02 Giriş Yap", "Sayfa yenilenince oturum korunur", "Giriş yapıldıktan sonra sayfa yenilenir", "Kullanıcı yeniden giriş yapmadan uygulamada kalır.")
def _(br):
    s = Site(br)
    try:
        s.demo()
        s.pg.reload(); s.pg.wait_for_timeout(300)
        return s.pg.is_visible("#app-view") and s.pg.inner_text("#side-name") == "Aslı Yılmaz", f"Yenilemeden sonra uygulama açık: {s.pg.is_visible('#app-view')}"
    finally:
        s.kapat()


# ================================================================================ UC-03 ÇIKIŞ YAP
@tc("UC-03 Çıkış Yap", "Çıkış yapınca giriş ekranına dönülür", "Çıkış düğmesine tıklanır", "Oturum kapanır, giriş ekranı görünür.")
def _(br):
    s = Site(br)
    try:
        s.demo()
        s.pg.click("#logout-btn")
        oturum = s.pg.evaluate("localStorage.getItem('cb_session')")
        return s.pg.is_visible("#auth-view") and not s.pg.is_visible("#app-view") and oturum is None, f"Giriş ekranı görünüyor: {s.pg.is_visible('#auth-view')}; kayıtlı oturum: {oturum}"
    finally:
        s.kapat()


@tc("UC-03 Çıkış Yap", "Çıkıştan sonra sayfa yenilenince oturum açılmaz", "Çıkış → sayfayı yenile", "Giriş ekranı görünür, uygulama açılmaz.")
def _(br):
    s = Site(br)
    try:
        s.demo()
        s.pg.click("#logout-btn")
        s.pg.reload(); s.pg.wait_for_timeout(300)
        return s.pg.is_visible("#auth-view") and not s.pg.is_visible("#app-view"), f"Giriş ekranı: {s.pg.is_visible('#auth-view')}; uygulama: {s.pg.is_visible('#app-view')}"
    finally:
        s.kapat()


@tc("UC-03 Çıkış Yap", "Çıkıştan sonra başka hesapla girişte önceki hesabın verisi görünmez", "A hesabı çıkış yapar, B hesabı girer", "B'nin ekranında A'nın işlemi/adı görünmez.")
def _(br):
    s = Site(br)
    try:
        s.demo()
        s.pg.click("#logout-btn")
        s.kayit("Berk Kaya", "berk@mail.com", "abcdef")
        gorunen = s.pg.inner_text("body")
        return "Aslı" not in gorunen and "Haftalık alışveriş" not in gorunen, f"'Aslı' ekranda: {'Aslı' in gorunen}; A'nın işlem açıklaması ekranda: {'Haftalık alışveriş' in gorunen}"
    finally:
        s.kapat()


# ================================================================================ UC-04 İŞLEM EKLE
@tc("UC-04 İşlem Ekle", "Geçerli gider kaydı", "Gider, 450,00, Market, 20.11.2026, 'Haftalık alışveriş'", "İşlem listede görünür, kayıt oluşur, 'İşlem eklendi.' bildirimi çıkar.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "450", "Market", "2026-11-20", "Haftalık alışveriş")
        sat = s.satirlar(); t = s.toast()
        return h is None and len(sat) == 1 and "450,00" in sat[0] and t == "İşlem eklendi.", f"Hata: {h}; satır: {sat}; bildirim: '{t}'"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Geçerli gelir kaydı", "Gelir, 2.000, Maaş", "İşlem yeşil '+' ile listelenir; türü gelir olarak kaydedilir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "2000", "Maaş", "2026-11-05")
        sat = s.satirlar(); d = s.veri()["transactions"][0]
        return d["type"] == "gelir" and "+₺2.000,00" in sat[0], f"Satır: {sat}; kayıtlı tür: {d['type']}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Tutar sıfır – sınır değer", "Tutar: 0", "Hata: 'Lütfen geçerli bir tutar girin.' Kayıt oluşmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "0")
        return h == "Lütfen geçerli bir tutar girin." and not s.veri()["transactions"], f"Hata: '{h}'; kayıt sayısı: {len(s.veri()['transactions'])}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Negatif tutar", "Tutar: -50", "Hata: 'Lütfen geçerli bir tutar girin.'")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "-50")
        return h == "Lütfen geçerli bir tutar girin.", f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Sayı olmayan tutar", "Tutar: abc", "Hata: 'Lütfen geçerli bir tutar girin.'")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "abc")
        return h == "Lütfen geçerli bir tutar girin.", f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Boş tutar", "Tutar: (boş)", "Hata: 'Lütfen geçerli bir tutar girin.'")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "")
        return h == "Lütfen geçerli bir tutar girin.", f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "En küçük geçerli tutar (0,01) – sınır değer", "Tutar: 0,01", "İşlem 0,01 TL olarak kaydedilir.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "0,01")
        v = s.veri()["transactions"]
        return h is None and len(v) == 1 and v[0]["amount"] == 0.01, f"Hata: {h}; kayıtlı tutar: {v[0]['amount'] if v else None}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Kuruşun altında tutar (0,004) – sınır değer", "Tutar: 0,004", "İki ondalığa yuvarlanınca 0,00 olduğu için reddedilir; 0,00 TL'lik kayıt oluşmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "0,004")
        v = s.veri()["transactions"]
        return (h is not None) and not v, f"Hata: '{h}'; oluşan kayıtlar: {[x['amount'] for x in v]}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "İkiden fazla ondalık basamak", "Tutar: 450,556", "Tutar iki ondalığa yuvarlanır: 450,56 TL.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "450,556")
        a = s.veri()["transactions"][0]["amount"]
        return a == 450.56, f"Kayıtlı tutar: {a}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Binlik ayraçlı ve ₺ simgeli Türkçe tutar", "Tutar: ₺1.250,50", "1.250,50 TL olarak okunur.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "₺1.250,50")
        a = s.veri()["transactions"][0]["amount"] if not h else None
        return a == 1250.5, f"Hata: {h}; kayıtlı tutar: {a}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Üst sınır: 1.000.000.000 TL kabul, 1.000.000.001 TL red – sınır değer", "Tutar: 1.000.000.000 ve 1.000.000.001", "Üst sınır kabul edilir; 1 TL fazlası 'Tutar çok büyük.' hatası verir.")
def _(br):
    s = Site(br).yeni()
    try:
        a = s.islem("gider", "1.000.000.000")
        b = s.islem("gider", "1000000001")
        return a is None and b == "Tutar çok büyük.", f"1.000.000.000 → hata: {a}; 1.000.000.001 → '{b}'"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Tarih boş bırakılırsa", "Tarih: (boş)", "Hata: 'Lütfen bir tarih seçin.'")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "10", tarih="")
        return h == "Lütfen bir tarih seçin.", f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Açıklama boş bırakılabilir (isteğe bağlı alan)", "Açıklama: (boş)", "İşlem kaydedilir, listede açıklama yerine '—' görünür.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.islem("gider", "10", "Market")
        sat = s.satirlar()
        return h is None and "—" in sat[0], f"Satır: {sat}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Açıklama en fazla 120 karakter", "Açıklama alanına 150 karakter yazılır", "Alan 120 karakterde durur.")
def _(br):
    s = Site(br).yeni()
    try:
        s.pg.click("#tx-desc"); s.pg.keyboard.type("x" * 150)
        n = s.pg.eval_on_selector("#tx-desc", "e => e.value.length")
        return n == 120, f"Alandaki karakter sayısı: {n}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "Tür değişince kategori listesi uyumlu olur", "Gider seçiliyken 'Gelir' seçilir", "Kategoriler Maaş, Ek Gelir, Diğer olur; Market listede olmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        s.pg.click(".seg-btn[data-type=gelir]")
        v = s.pg.eval_on_selector_all("#tx-category option", "o => o.map(x => x.textContent)")
        return v == ["Maaş", "Ek Gelir", "Diğer"], f"Kategori listesi: {v}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "HTML/script içeren açıklama çalıştırılmaz (XSS – Güvenlik)", "Açıklama: <img src=x onerror=window.__xss=1>", "Metin olduğu gibi gösterilir, script çalışmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "10", "Market", acik="<img src=x onerror=window.__xss=1>")
        calisti = s.pg.evaluate("!!window.__xss")
        sat = s.satirlar()
        return (not calisti) and "<img" in sat[0], f"Script çalıştı mı: {calisti}; listede görünen metin: {sat[0][:60]}"
    finally:
        s.kapat()


@tc("UC-04 İşlem Ekle", "İşlem eklenince rapordaki bakiye güncellenir", "18.11 gelir 1.000 TL, gider 400 TL", "Raporlar: Gelir ₺1.000, Gider ₺400, Kalan Bakiye ₺600.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "1000", "Maaş", "2026-11-05"); s.islem("gider", "400", "Market", "2026-11-06")
        r = s.rapor("2026-11")
        return (r["st-income"], r["st-expense"], r["st-balance"]) == ("₺1.000", "₺400", "₺600"), f"Gelir {r['st-income']}, Gider {r['st-expense']}, Kalan {r['st-balance']}"
    finally:
        s.kapat()


# ================================================================================ UC-05 İŞLEM DÜZENLE
def _hazir_islem(br, tutar="100", kat="Market"):
    s = Site(br).yeni()
    s.islem("gider", tutar, kat, "2026-11-10", "Test işlemi")
    return s


@tc("UC-05 İşlem Düzenle", "Düzenle düğmesi formu mevcut değerlerle doldurur", "Listede ✎ düğmesine tıklanır", "Form 'İşlemi Düzenle' başlığıyla açılır; tutar, kategori, tarih, açıklama dolu gelir.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        pg = s.pg
        v = (pg.input_value("#tx-amount"), pg.input_value("#tx-category"), pg.input_value("#tx-date"), pg.input_value("#tx-desc"), pg.inner_text("#tx-form-title"))
        return v == ("100", "Market", "2026-11-10", "Test işlemi", "İşlemi Düzenle"), f"Form değerleri: {v}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Tutar düzenleme listeye ve rapora yansır", "100 TL gider → 250 TL", "Listede 250,00 görünür, kayıt güncellenir, 'İşlem güncellendi.' bildirimi çıkar, yeni kayıt oluşmaz.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.pg.fill("#tx-amount", "250"); s.pg.click("#tx-form button[type=submit]")
        d = s.veri()["transactions"]; sat = s.satirlar(); r = s.rapor("2026-11")
        return len(d) == 1 and d[0]["amount"] == 250 and "250,00" in sat[0] and s.toast() == "İşlem güncellendi." and r["st-expense"] == "₺250", f"Kayıt sayısı: {len(d)}; tutar: {d[0]['amount']}; satır: {sat}; rapor gideri: {r['st-expense']}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Kategori düzenleme dağılıma yansır", "Market 100 TL → Ulaşım", "Dağılımda yalnızca Ulaşım görünür.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.pg.select_option("#tx-category", "Ulaşım"); s.pg.click("#tx-form button[type=submit]")
        s.rapor("2026-11"); l = s.legend()
        return len(l) == 1 and "Ulaşım" in l[0], f"Dağılım: {l}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Tarih düzenleme işlemi başka aya taşır", "10.11.2026 → 15.10.2026", "Kasım gideri ₺0, Ekim gideri ₺100 olur.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.pg.fill("#tx-date", "2026-10-15"); s.pg.click("#tx-form button[type=submit]")
        ekim = s.rapor("2026-10")["st-expense"]
        return ekim == "₺100", f"Ekim gideri: {ekim}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Tür değiştirme (gider → gelir)", "Düzenlemede 'Gelir' seçilir, kategori Maaş", "Kayıt gelir olarak güncellenir; kategori listesi gelire uyar.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.pg.click(".seg-btn[data-type=gelir]"); s.pg.select_option("#tx-category", "Maaş")
        s.pg.click("#tx-form button[type=submit]")
        d = s.veri()["transactions"][0]
        return d["type"] == "gelir" and d["category"] == "Maaş", f"Kayıtlı tür/kategori: {d['type']} / {d['category']}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Düzenlemede geçersiz tutar eski kaydı bozmaz", "Tutar 0 yapılmaya çalışılır", "Hata gösterilir; kayıt 100 TL kalır; düzenleme modu açık kalır.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.pg.fill("#tx-amount", "0"); s.pg.click("#tx-form button[type=submit]")
        h = s.pg.inner_text("#tx-error") if s.pg.is_visible("#tx-error") else None
        d = s.veri()["transactions"][0]
        return h == "Lütfen geçerli bir tutar girin." and d["amount"] == 100 and s.pg.inner_text("#tx-form-title") == "İşlemi Düzenle", f"Hata: '{h}'; kayıtlı tutar: {d['amount']}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Düzenlemeden vazgeçme", "Düzenleme açıkken 'Vazgeç'", "Form 'Yeni İşlem'e döner, alanlar temizlenir, kayıt değişmez.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.pg.fill("#tx-amount", "999")
        if s.pg.query_selector("#tx-cancel") is None:
            raise Eksik("Düzenleme modunda 'Vazgeç' düğmesi bulunmuyor.")
        s.pg.click("#tx-cancel")
        d = s.veri()["transactions"]
        return s.pg.inner_text("#tx-form-title") == "Yeni İşlem" and s.pg.input_value("#tx-amount") == "" and d[0]["amount"] == 100, f"Başlık: {s.pg.inner_text('#tx-form-title')}; tutar alanı: '{s.pg.input_value('#tx-amount')}'; kayıtlı tutar: {d[0]['amount']}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Düzenleme limit uyarısını günceller", "Eğlence 1.800 TL (limit aşımı) → 500 TL olarak düzenlenir", "Aşım uyarısı kalkar.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "1800", "Eğlence", "2026-11-10")
        once = s.uyari()[0]
        s.dugme(1, "edit").click()
        s.pg.fill("#tx-amount", "500"); s.pg.click("#tx-form button[type=submit]")
        sonra = s.uyari()[0]
        return once and not sonra, f"Düzenlemeden önce uyarı: {once}; sonra: {sonra}"
    finally:
        s.kapat()


@tc("UC-05 İşlem Düzenle", "Düzenleme yeni kayıt oluşturmaz, form sıfırlanır", "Bir işlem düzenlenip kaydedilir", "Kayıt sayısı değişmez; form 'Yeni İşlem' moduna döner.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.islem("gider", "20", "Market", "2026-11-11")
        s.dugme(1, "edit").click()
        s.pg.fill("#tx-amount", "30"); s.pg.click("#tx-form button[type=submit]")
        return len(s.veri()["transactions"]) == 2 and s.pg.inner_text("#tx-form-title") == "Yeni İşlem", f"Kayıt sayısı: {len(s.veri()['transactions'])}; başlık: {s.pg.inner_text('#tx-form-title')}"
    finally:
        s.kapat()


# ================================================================================ UC-06 İŞLEM SİL
@tc("UC-06 İşlem Sil", "Sil düğmesi onay penceresi açar", "Listede 🗑 düğmesine tıklanır", "Onay penceresi açılır, işlem henüz silinmez.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "del").click()
        if s.pg.query_selector("#confirm-modal") is None:
            raise Eksik("Silme onay penceresi (#confirm-modal) bulunmuyor.")
        return s.pg.is_visible("#confirm-modal") and len(s.veri()["transactions"]) == 1, f"Onay penceresi açık: {s.pg.is_visible('#confirm-modal')}; kayıt sayısı: {len(s.veri()['transactions'])}"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Onaylanınca işlem listeden kalkar, rapor güncellenir", "1.000 TL gelir + 400 TL gider; gider silinir", "Liste 1 kayıt, 'İşlem silindi.' bildirimi, Kalan Bakiye ₺1.000.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "1000", "Maaş", "2026-11-05"); s.islem("gider", "400", "Market", "2026-11-06")
        s.dugme(1, "del").click()
        s.pg.click("#confirm-ok")
        r = s.rapor("2026-11")
        return len(s.veri()["transactions"]) == 1 and r["st-balance"] == "₺1.000", f"Kayıt sayısı: {len(s.veri()['transactions'])}; Kalan Bakiye: {r['st-balance']}"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Silme bildirimi gösterilir", "Silme onaylanır", "'İşlem silindi.' bildirimi görünür.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "del").click(); s.pg.click("#confirm-ok")
        return s.toast() == "İşlem silindi.", f"Bildirim: '{s.toast()}'"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Onay penceresinde 'Vazgeç' denirse işlem silinmez", "Sil → Vazgeç", "İşlem listede kalır.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "del").click(); s.pg.click("#confirm-cancel")
        return len(s.veri()["transactions"]) == 1 and not s.pg.is_visible("#confirm-modal"), f"Kalan kayıt: {len(s.veri()['transactions'])}; pencere kapandı: {not s.pg.is_visible('#confirm-modal')}"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Esc tuşu onay penceresini kapatır, işlem silinmez", "Sil → Esc", "Pencere kapanır, işlem silinmez.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "del").click(); s.pg.keyboard.press("Escape")
        return len(s.veri()["transactions"]) == 1 and not s.pg.is_visible("#confirm-modal"), f"Kalan kayıt: {len(s.veri()['transactions'])}; pencere kapandı: {not s.pg.is_visible('#confirm-modal')}"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Silinen işlemin limit uyarısı kalkar", "Eğlence 1.800 TL (aşım) silinir", "Aşım uyarısı kaybolur.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "1800", "Eğlence", "2026-11-10")
        once = s.uyari()[0]
        s.dugme(1, "del").click(); s.pg.click("#confirm-ok")
        return once and not s.uyari()[0], f"Silmeden önce uyarı: {once}; sonra: {s.uyari()[0]}"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Düzenlenmekte olan işlem silinirse form sıfırlanır", "İşlem düzenleme açıkken aynı işlem silinir", "Form 'Yeni İşlem' moduna döner.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "edit").click()
        s.dugme(1, "del").click(); s.pg.click("#confirm-ok")
        return s.pg.inner_text("#tx-form-title") == "Yeni İşlem" and s.pg.input_value("#tx-amount") == "", f"Başlık: {s.pg.inner_text('#tx-form-title')}; tutar alanı: '{s.pg.input_value('#tx-amount')}'"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Tüm işlemler silinince boş liste mesajı çıkar", "Tek işlem silinir", "'Henüz işlem yok' mesajı görünür.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "del").click(); s.pg.click("#confirm-ok")
        sat = s.satirlar()
        return len(sat) == 1 and "Henüz işlem yok" in sat[0], f"Liste: {sat}"
    finally:
        s.kapat()


@tc("UC-06 İşlem Sil", "Silme kalıcıdır (sayfa yenilenince geri gelmez)", "Sil, sayfayı yenile", "İşlem listede görünmez.")
def _(br):
    s = _hazir_islem(br)
    try:
        s.dugme(1, "del").click(); s.pg.click("#confirm-ok")
        s.pg.reload(); s.pg.wait_for_selector("#app-view:not([hidden])")
        return len(s.veri()["transactions"]) == 0, f"Yenilemeden sonra kayıt sayısı: {len(s.veri()['transactions'])}"
    finally:
        s.kapat()


# ================================================================================ UC-07 İŞLEM LİSTELE
@tc("UC-07 İşlem Listele", "Liste tarihe göre yeniden eskiye sıralanır", "03.11, 20.11, 10.11 tarihli işlemler", "En üstte 20 Kas 2026, sonra 10 Kas, 3 Kas.")
def _(br):
    s = Site(br).yeni()
    try:
        for t in ("2026-11-03", "2026-11-20", "2026-11-10"):
            s.islem("gider", "10", "Market", t)
        sat = [x.split(" Market")[0] for x in s.satirlar()]
        return sat == ["20 Kas 2026", "10 Kas 2026", "3 Kas 2026"], f"Sıra: {sat}"
    finally:
        s.kapat()


@tc("UC-07 İşlem Listele", "Aynı tarihte sonradan eklenen işlem üstte", "Aynı güne önce 10 TL, sonra 20 TL", "20 TL'lik işlem üstte.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "10", "Market", "2026-11-10"); s.pg.wait_for_timeout(5)
        s.islem("gider", "20", "Market", "2026-11-10")
        sat = s.satirlar()
        return "20,00" in sat[0], f"Sıra: {[x[-14:] for x in sat]}"
    finally:
        s.kapat()


@tc("UC-07 İşlem Listele", "Varsayılan olarak son 4 işlem gösterilir, 'Tümünü Gör' hepsini açar", "6 işlem eklenir", "Başta 4 satır; 'Tümünü Gör' ile 6; 'Daha Az Göster' ile tekrar 4.")
def _(br):
    s = Site(br).yeni()
    try:
        for i in range(6):
            s.islem("gider", str(10 + i), "Market", f"2026-11-{10+i:02d}")
        a = len(s.satirlar()); s.pg.click("#see-all"); b = len(s.satirlar()); etiket = s.pg.inner_text("#see-all"); s.pg.click("#see-all"); c = len(s.satirlar())
        return (a, b, c, etiket) == (4, 6, 4, "Daha Az Göster"), f"Satır sayıları: {a} → {b} → {c}; düğme: '{etiket}'"
    finally:
        s.kapat()


@tc("UC-07 İşlem Listele", "4 veya daha az işlemde 'Tümünü Gör' gizlenir – sınır değer", "4 işlem, sonra 5. işlem", "4 işlemde düğme gizli, 5. işlemde görünür.")
def _(br):
    s = Site(br).yeni()
    try:
        for i in range(4):
            s.islem("gider", "10", "Market", f"2026-11-{10+i:02d}")
        a = s.pg.is_visible("#see-all")
        s.islem("gider", "10", "Market", "2026-11-20")
        b = s.pg.is_visible("#see-all")
        return (not a) and b, f"4 işlemde düğme görünür: {a}; 5 işlemde: {b}"
    finally:
        s.kapat()


@tc("UC-07 İşlem Listele", "Hiç işlem yokken boş liste mesajı", "Yeni hesapta Genel Bakış açılır", "'Henüz işlem yok...' mesajı görünür.")
def _(br):
    s = Site(br).yeni()
    try:
        sat = s.satirlar()
        return len(sat) == 1 and "Henüz işlem yok" in sat[0], f"Liste: {sat}"
    finally:
        s.kapat()


# ================================================================================ UC-09 LİMİT UYARISI
def _limit(br, kat, tutar, tur="gider", tarih="2026-11-10"):
    s = Site(br).yeni()
    s.islem(tur, tutar, kat, tarih)
    return s, s.uyari()


@tc("UC-09 Limit Uyarısı", "Limitin %80'inin hemen altı – sınır değer", "Eğlence limiti 1.700 TL; harcama 1.359 TL (%79,94)", "Uyarı çıkmaz.")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1359")
    try:
        return not g, f"Uyarı görünür: {g}; metin: '{m}'"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limitin tam %80'i – sınır değer", "Eğlence 1.360 TL (tam %80)", "Sarı uyarı: '%80'ine ulaştı'.")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1360")
    try:
        return g and "%80" in m and "limitinizi aştı" not in m and not k, f"Uyarı: {g}; metin: '{m}'; kırmızı: {k}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limitin %99'u – sınır değer", "Eğlence 1.699 TL (%99,94)", "Sarı uyarı, '%99' yazar; 'aştı' denmez.")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1699")
    try:
        return g and "%99" in m and "limitinizi aştı" not in m and not k, f"Uyarı: {g}; metin: '{m}'; kırmızı: {k}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limitin %99,97'si – yuvarlama sınırı", "Eğlence 1.699,50 TL (%99,97)", "Limit AŞILMADIĞI için 'aştı' denmez; kırmızı uyarı yok.")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1699,50")
    try:
        return g and "limitinizi aştı" not in m and not k, f"Uyarı: {g}; metin: '{m}'; kırmızı: {k}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Harcama tam limite eşit – sınır değer", "Eğlence 1.700 TL (tam limit)", "Limit aşılmadı: kırmızı uyarı yok ('aştı' denmez).")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1700")
    try:
        return g and "limitinizi aştı" not in m and not k, f"Uyarı: {g}; metin: '{m}'; kırmızı: {k}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limit 1 kuruş aşıldı – sınır değer", "Eğlence 1.700,01 TL", "Kırmızı uyarı: 'limitinizi aştı'.")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1700,01")
    try:
        return g and "limitinizi aştı" in m and k, f"Uyarı: {g}; metin: '{m}'; kırmızı: {k}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limit aşımı kırmızı uyarı gösterir", "Market limiti 5.000 TL; harcama 5.200 TL", "Kırmızı uyarı: 'Market kategorisi bütçe limitinizi aştı.'")
def _(br):
    s, (g, m, k) = _limit(br, "Market", "5200")
    try:
        return g and "Market" in m and "limitinizi aştı" in m and k, f"Uyarı: {g}; metin: '{m}'; kırmızı: {k}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limiti olmayan kategoride (Birikim) uyarı üretilmez", "Birikim kategorisinde 10.000 TL gider", "Uyarı çıkmaz.")
def _(br):
    s, (g, m, k) = _limit(br, "Birikim", "10000")
    try:
        return not g, f"Uyarı görünür: {g}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Gelir kaydı limit uyarısını etkilemez", "Eğlence limitinin çok üstünde tutarda Maaş geliri", "Uyarı çıkmaz.")
def _(br):
    s, (g, m, k) = _limit(br, "Diğer", "50000", tur="gelir")
    try:
        return not g, f"Uyarı görünür: {g}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Limit yalnızca ilgili ayın harcamasını sayar", "Ekim'de Eğlence 1.500 TL, Kasım'da 100 TL", "Kasım için uyarı çıkmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "1500", "Eğlence", "2026-10-10"); s.islem("gider", "100", "Eğlence", "2026-11-10")
        return not s.uyari()[0], f"Uyarı görünür: {s.uyari()[0]}"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Zil simgesinde uyarı bildirimi görünür", "Eğlence limitinin %90'ı", "Zil üzerinde nokta görünür; açılan listede uyarı metni bulunur.")
def _(br):
    s, (g, m, k) = _limit(br, "Eğlence", "1530")
    try:
        nokta = not s.pg.eval_on_selector("#bell-dot", "e => e.hidden")
        s.pg.click("#bell-btn")
        pop = s.pg.inner_text("#bell-pop")
        return nokta and "Eğlence" in pop, f"Zil noktası görünür: {nokta}; bildirim metni: '{pop[:80]}'"
    finally:
        s.kapat()


@tc("UC-09 Limit Uyarısı", "Uyarı metninde kategori ve yüzde doğru gösterilir", "Fatura limiti 3.000 TL; harcama 2.700 TL (%90)", "Metin: 'Fatura kategorisi bütçe limitinizin %90'ına ulaştı.'")
def _(br):
    s, (g, m, k) = _limit(br, "Fatura", "2700")
    try:
        return g and "Fatura" in m and "%90" in m, f"Uyarı metni: '{m}'"
    finally:
        s.kapat()


# ================================================================================ UC-10 AYLIK ÖZET
@tc("UC-10 Aylık Özet", "Gelir − Gider = Kalan Bakiye (örnek hesap)", "Demo hesap, Kasım 2026", "Gelir ₺15.000, Gider ₺8.500, Kalan Bakiye ₺6.500.")
def _(br):
    s = Site(br).demo()
    try:
        r = s.rapor("2026-11")
        return (r["st-income"], r["st-expense"], r["st-balance"]) == ("₺15.000", "₺8.500", "₺6.500"), f"Gelir {r['st-income']} − Gider {r['st-expense']} = Kalan {r['st-balance']}"
    finally:
        s.kapat()


@tc("UC-10 Aylık Özet", "İşlem olmayan dönem", "Yeni hesap, Raporlar", "Tüm değerler ₺0; hata oluşmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        r = s.rapor()
        return (r["st-income"], r["st-expense"], r["st-balance"]) == ("₺0", "₺0", "₺0") and not s.hatalar, f"Gelir {r['st-income']}, Gider {r['st-expense']}, Kalan {r['st-balance']}; JS hatası: {s.hatalar}"
    finally:
        s.kapat()


@tc("UC-10 Aylık Özet", "Gider gelirden fazlaysa kalan bakiye negatif", "Gelir 100 TL, gider 600 TL", "Kalan Bakiye -₺500.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "100", "Maaş", "2026-11-02"); s.islem("gider", "600", "Market", "2026-11-03")
        r = s.rapor("2026-11")
        return r["st-balance"] == "-₺500", f"Kalan Bakiye: {r['st-balance']}"
    finally:
        s.kapat()


@tc("UC-10 Aylık Özet", "Özet yalnızca seçilen dönemi kapsar", "Ekim'de 300 TL, Kasım'da 500 TL gelir", "Kasım ₺500, Ekim ₺300.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "300", "Maaş", "2026-10-10"); s.islem("gelir", "500", "Maaş", "2026-11-10")
        a, b = s.rapor("2026-11")["st-income"], s.rapor("2026-10")["st-income"]
        return (a, b) == ("₺500", "₺300"), f"Kasım: {a}; Ekim: {b}"
    finally:
        s.kapat()


@tc("UC-10 Aylık Özet", "Dönem listesinde kayıt girilmiş eski ay bulunur", "36 ay önceki bir tarihe (2023-11) işlem eklenir", "Dönem seçicide 'Kasım 2023' listelenir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "10", "Market", "2023-11-10")
        s.git("reports")
        v = s.pg.eval_on_selector_all("#period-select option", "o => o.map(x => x.textContent)")
        return "Kasım 2023" in v, f"Dönemler: {v}"
    finally:
        s.kapat()


@tc("UC-10 Aylık Özet", "Raporu CSV olarak indirme", "Raporlar → Raporu İndir (Kasım 2026, demo hesap)", "rapor-2026-11.csv iner; içinde Toplam Gelir 15000,00 / Gider 8500,00 / Kalan 6500,00 bulunur.")
def _(br):
    s = Site(br).demo()
    try:
        s.rapor("2026-11")
        with s.pg.expect_download() as d:
            s.pg.click("#download-btn")
        yol = d.value.path(); ad = d.value.suggested_filename
        metin = open(yol, encoding="utf-8-sig").read()
        return ad == "rapor-2026-11.csv" and "Toplam Gelir;15000,00" in metin and "Toplam Gider;8500,00" in metin and "Kalan Bakiye;6500,00" in metin, f"Dosya adı: {ad}; içerik: {metin.splitlines()[-3:]}"
    finally:
        s.kapat()


@tc("UC-10 Aylık Özet", "Önceki ay verisi yoksa karşılaştırma yerine bilgi metni", "Yeni hesap, tek ay verisi", "'Önceki ay verisi yok' görünür.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "100", "Maaş", "2026-11-02")
        s.rapor("2026-11")
        m = s.pg.inner_text("#tr-income")
        return "Önceki ay verisi yok" in m, f"Gelir kartı alt metni: '{m}'"
    finally:
        s.kapat()


# ================================================================================ UC-11 KATEGORİ DAĞILIMI
def _yuzde_toplam(legend):
    import re
    return sum(int(re.search(r"%(\d+)", x).group(1)) for x in legend)


@tc("UC-11 Kategori Dağılımı", "Yüzdelerin toplamı %100 (3 eşit kategori)", "Market, Ulaşım, Fatura: üçü de 100 TL", "Yüzdeler 34 + 33 + 33 = %100.")
def _(br):
    s = Site(br).yeni()
    try:
        for k in ("Market", "Ulaşım", "Fatura"):
            s.islem("gider", "100", k, "2026-11-10")
        s.rapor("2026-11"); l = s.legend()
        return _yuzde_toplam(l) == 100, f"Dağılım: {l}; toplam: %{_yuzde_toplam(l)}"
    finally:
        s.kapat()


@tc("UC-11 Kategori Dağılımı", "Tek kategori %100 olur", "Yalnızca Market gideri", "Market %100.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "250", "Market", "2026-11-10")
        s.rapor("2026-11"); l = s.legend()
        return len(l) == 1 and "%100" in l[0], f"Dağılım: {l}"
    finally:
        s.kapat()


@tc("UC-11 Kategori Dağılımı", "Gider yokken dağılım boş", "Yalnızca gelir kaydı", "'Bu dönem için harcama kaydı yok.' görünür.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "1000", "Maaş", "2026-11-10")
        s.rapor("2026-11"); l = s.legend()
        return l == ["Bu dönem için harcama kaydı yok."], f"Dağılım alanı: {l}"
    finally:
        s.kapat()


@tc("UC-11 Kategori Dağılımı", "Gelirler dağılıma dahil edilmez", "1.000 TL gelir + 100 TL Market gideri", "Dağılımda yalnızca Market (%100).")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gelir", "1000", "Maaş", "2026-11-10"); s.islem("gider", "100", "Market", "2026-11-11")
        s.rapor("2026-11"); l = s.legend()
        return len(l) == 1 and "Market" in l[0], f"Dağılım: {l}"
    finally:
        s.kapat()


@tc("UC-11 Kategori Dağılımı", "Halka grafiğin ortasındaki toplam gider doğru", "Market 1.900 + Fatura 1.100 + Ulaşım 750", "Halka ortasında ₺3.750.")
def _(br):
    s = Site(br).yeni()
    try:
        for k, t in (("Market", "1900"), ("Fatura", "1100"), ("Ulaşım", "750")):
            s.islem("gider", t, k, "2026-11-10")
        r = s.rapor("2026-11")
        return r["donut-total"] == "₺3.750", f"Halka ortası: {r['donut-total']}"
    finally:
        s.kapat()


@tc("UC-11 Kategori Dağılımı", "Rastgele 40 veri kümesinde yüzde toplamı her zaman %100 (rastgele test)", "40 farklı rastgele gider kümesi (2-6 kategori, 1-9.999 TL)", "Her kümede yüzdelerin toplamı tam %100.")
def _(br):
    rnd = random.Random(42)
    kats = ["Market", "Ulaşım", "Fatura", "Eğlence", "Sağlık", "Diğer"]
    s = Site(br).yeni()
    hatali = 0; ornek = None
    try:
        for tur in range(40):
            d = s.veri(); d["transactions"] = []
            for k in rnd.sample(kats, rnd.randint(2, 6)):
                for _i in range(rnd.randint(1, 3)):
                    d["transactions"].append({"id": f"r{len(d['transactions'])}", "date": "2026-11-10", "type": "gider", "category": k, "description": "", "amount": rnd.randint(1, 9999)})
            s.pg.evaluate("([k, v]) => localStorage.setItem(k, JSON.stringify(v))", [f"cb_data_{s.email}", d])
            s.pg.reload(); s.pg.wait_for_selector("#app-view:not([hidden])")
            s.rapor("2026-11"); l = s.legend()
            if _yuzde_toplam(l) != 100:
                hatali += 1; ornek = ornek or (l, _yuzde_toplam(l))
        return hatali == 0, f"40 kümeden toplamı %100 olmayan: {hatali}" + (f"; örnek toplam: %{ornek[1]}" if ornek else "")
    finally:
        s.kapat()


@tc("UC-11 Kategori Dağılımı", "CSV raporundaki oranların toplamı %100", "3 eşit kategori, rapor indirilir", "CSV'deki Oran (%) sütunu toplamı 100.")
def _(br):
    s = Site(br).yeni()
    try:
        for k in ("Market", "Ulaşım", "Fatura"):
            s.islem("gider", "100", k, "2026-11-10")
        s.rapor("2026-11")
        with s.pg.expect_download() as d:
            s.pg.click("#download-btn")
        satirlar = open(d.value.path(), encoding="utf-8-sig").read().splitlines()[1:4]
        toplam = sum(int(x.split(";")[2]) for x in satirlar)
        return toplam == 100, f"CSV oranları: {[x.split(';')[2] for x in satirlar]}; toplam: %{toplam}"
    finally:
        s.kapat()


# ================================================================================ UC-12/13/14 HEDEFLER
@tc("UC-12 Tasarruf Hedefi Oluştur", "Geçerli hedef oluşturma", "Ad: Yeni laptop, hedef tutar: 25.000", "Hedef kartı %0 ilerlemeyle oluşur; '1 aktif hedef' yazar.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.hedef_ekle("Yeni laptop", "25000")
        return h is None and s.cubuk(1) == 0 and "Yeni laptop" in s.kart(1) and s.pg.inner_text("#goal-count") == "1 aktif hedef", f"Hata: {h}; kart: {s.kart(1)}; sayaç: {s.pg.inner_text('#goal-count')}"
    finally:
        s.kapat()


@tc("UC-12 Tasarruf Hedefi Oluştur", "Boş hedef adı", "Ad: (boş)", "Hata: 'Lütfen hedefinize bir ad verin.'")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.hedef_ekle("   ", "100")
        return h == "Lütfen hedefinize bir ad verin.", f"Hata: '{h}'"
    finally:
        s.kapat()


@tc("UC-12 Tasarruf Hedefi Oluştur", "Sıfır, negatif ve harf içeren hedef tutarı – sınır değer", "Hedef tutar: 0, -5, abc", "Hata: 'Lütfen geçerli bir hedef tutarı girin.'")
def _(br):
    s = Site(br).yeni()
    try:
        r = [s.hedef_ekle("X", t) for t in ("0", "-5", "abc")]
        return all(x == "Lütfen geçerli bir hedef tutarı girin." for x in r), f"Sonuçlar: {r}"
    finally:
        s.kapat()


@tc("UC-12 Tasarruf Hedefi Oluştur", "1 TL'nin altında hedef tutarı (0,40) – sınır değer", "Hedef tutar: 0,40", "Geçersiz sayılır (hedefler tam liradır); yüzde NaN/bozuk görünmez.")
def _(br):
    s = Site(br).yeni()
    try:
        h = s.hedef_ekle("Küçük", "0,40")
        kayit = s.veri()["goals"]
        kart = s.kart(1) if kayit else ""
        return (h is not None) and not kayit, f"Hata: '{h}'; oluşan hedef: {kayit}; kart: {kart}"
    finally:
        s.kapat()


@tc("UC-13 Hedefe Para Ayır", "Hedefe para ayırma", "25.000 TL hedefe 15.000 TL", "Biriken 15.000 TL; çubuk %60; 'Tutar hedefe eklendi.' bildirimi.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("Yeni laptop", "25000"); h = s.ayir(1, "15000")
        return h is None and s.cubuk(1) == 60 and s.toast() == "Tutar hedefe eklendi.", f"Hata: {h}; çubuk: %{s.cubuk(1)}; bildirim: '{s.toast()}'; kart: {s.kart(1)}"
    finally:
        s.kapat()


@tc("UC-13 Hedefe Para Ayır", "Sıfır, negatif ve boş tutar ayrılamaz", "Ayrılacak tutar: 0, -10, (boş)", "Hata: 'Lütfen geçerli bir tutar girin.'")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "1000")
        r = []
        for t in ("0", "-10", ""):
            r.append(s.ayir(1, t))
            s.pg.click("#modal-cancel")
        return all(x == "Lütfen geçerli bir tutar girin." for x in r), f"Sonuçlar: {r}"
    finally:
        s.kapat()


@tc("UC-13 Hedefe Para Ayır", "Kalan tutardan fazla ayrılırsa birikim hedefte sınırlanır", "Hedef 100 TL; 150 TL ayrılır", "Biriken 100 TL'yi geçmez, çubuk %100.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "100"); s.ayir(1, "150")
        g = s.veri()["goals"][0]
        return g["saved"] == 100 and s.cubuk(1) == 100, f"Biriken: {g['saved']}; çubuk: %{s.cubuk(1)}"
    finally:
        s.kapat()


@tc("UC-13 Hedefe Para Ayır", "Hedefe son 1 TL ayrılınca hedef tamamlanır – sınır değer", "Hedef 100 TL; 99 TL, sonra 1 TL", "99 TL'de %99; 100 TL'de %100 ve 'Tebrikler' bildirimi.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "100"); s.ayir(1, "99"); a = s.cubuk(1)
        s.ayir(1, "1"); b = s.cubuk(1); t = s.toast()
        return (a, b) == (99, 100) and t == "Tebrikler, hedefinize ulaştınız!", f"Çubuk: %{a} → %{b}; bildirim: '{t}'"
    finally:
        s.kapat()


@tc("UC-13 Hedefe Para Ayır", "1 TL'nin altında tutar ayrılırken yanıltıcı başarı mesajı verilmez – sınır değer", "Ayrılacak tutar: 0,40", "Hata gösterilir ya da tutar eklenir; 'eklendi' denip hiçbir şey eklenmemesi olmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "1000"); h = s.ayir(1, "0,40")
        t = s.toast() if h is None else ""
        saved = s.veri()["goals"][0]["saved"]
        yaniltici = (h is None) and saved == 0 and "eklendi" in t
        return not yaniltici, f"Hata: '{h}'; bildirim: '{t}'; kayıtlı birikim: {saved}"
    finally:
        s.kapat()


@tc("UC-14 İlerleme Çubuğu", "İlerleme çubuğu oranı doğru (erişilebilir değer dahil)", "15.000 / 25.000 TL", "Çubuk %60; aria-valuenow=60; kartta '%60' yazar.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("L", "25000"); s.ayir(1, "15000")
        w = s.pg.eval_on_selector("#goal-grid article [role=progressbar] span", "e => e.style.width")
        return s.cubuk(1) == 60 and w == "60%" and "%60" in s.kart(1), f"aria-valuenow: {s.cubuk(1)}; genişlik: {w}; kart: {s.kart(1)}"
    finally:
        s.kapat()


@tc("UC-14 İlerleme Çubuğu", "Para ayrılınca çubuk oransal güncellenir", "%60'lık hedefe 2.000 TL daha", "Çubuk %68'e yükselir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("L", "25000"); s.ayir(1, "15000"); s.ayir(1, "2000")
        return s.cubuk(1) == 68, f"Çubuk: %{s.cubuk(1)}"
    finally:
        s.kapat()


@tc("UC-14 İlerleme Çubuğu", "Tamamlanan hedef 'Tamamlandı' olarak işaretlenir", "100 TL hedefe 100 TL ayrılır", "Kartta 'Tamamlandı' etiketi görünür; hedef aktif sayılmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "100"); s.ayir(1, "100")
        k = s.kart(1)
        return "Tamamlandı" in k, f"Hedef kartı: {k}; sayaç: {s.pg.inner_text('#goal-count')}"
    finally:
        s.kapat()


@tc("UC-14 İlerleme Çubuğu", "Tamamlanan hedefe tekrar para ayrılamaz", "Tamamlanmış hedefin 'Para Ayır' düğmesi", "Düğme pasiftir ya da yoktur.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "100"); s.ayir(1, "100")
        el = s.pg.query_selector("#goal-grid article:nth-child(1) [data-deposit]")
        pasif = el is None or el.is_disabled()
        return pasif, "Para Ayır düğmesi yok/pasif" if pasif else "Tamamlanan hedefte 'Para Ayır' düğmesi hâlâ tıklanabilir"
    finally:
        s.kapat()


@tc("UC-14 İlerleme Çubuğu", "Aktif hedef sayacı doğru", "2 hedef, biri tamamlanır", "'1 aktif hedef' yazar.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("A", "100"); s.hedef_ekle("B", "200"); s.ayir(1, "100")
        return s.pg.inner_text("#goal-count") == "1 aktif hedef", f"Sayaç: {s.pg.inner_text('#goal-count')}"
    finally:
        s.kapat()


# ================================================================================ UC-15 ROZETLER
@tc("UC-15 Rozetler", "Hedef tamamlanınca 'Hedef Avcısı' verilir", "Hedef 1.000 TL; 999 TL, sonra 1 TL", "999 TL'de rozet yok; 1.000 TL'de rozet verilir ve bildirim çıkar.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "1000"); s.ayir(1, "999"); once = "hedef-avcisi" in s.rozetler()
        s.ayir(1, "1"); s.pg.wait_for_timeout(2500)
        sonra = "hedef-avcisi" in s.rozetler(); t = s.toast()
        return (not once) and sonra and "Hedef Avcısı" in t, f"%99'da rozet: {once}; tamamlanınca rozet: {sonra}; bildirim: '{t}'"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "20. işlemde 'Düzenli Takipçi' verilir – sınır değer", "19 işlem, sonra 20. işlem", "19 işlemde rozet yok; 20. işlemde verilir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.seed(islemler=[{"date": f"2026-11-{1+i%28:02d}", "type": "gider", "category": "Market", "amount": 1} for i in range(18)])
        s.islem("gider", "1", "Market", "2026-11-20")      # 19
        a = "duzenli-takipci" in s.rozetler()
        s.islem("gider", "1", "Market", "2026-11-21")      # 20
        b = "duzenli-takipci" in s.rozetler()
        return (not a) and b, f"19 işlemde: {a}; 20 işlemde: {b}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "'Tasarruf Ustası' ₺10.000 birikimde verilir – sınır değer", "Toplam birikim 9.999 TL, sonra 10.000 TL", "9.999 TL'de yok, 10.000 TL'de verilir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("B", "20000"); s.ayir(1, "9999"); a = "tasarruf-ustasi" in s.rozetler()
        s.ayir(1, "1"); b = "tasarruf-ustasi" in s.rozetler()
        return (not a) and b, f"9.999 TL'de: {a}; 10.000 TL'de: {b}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "'Büyük Hayalci' ₺50.000 hedefte verilir – sınır değer", "Hedef 49.999 TL, sonra 50.000 TL", "49.999 TL'de yok, 50.000 TL'de verilir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("A", "49999"); a = "buyuk-hayalci" in s.rozetler()
        s.hedef_ekle("B", "50000"); b = "buyuk-hayalci" in s.rozetler()
        return (not a) and b, f"49.999 TL hedefte: {a}; 50.000 TL hedefte: {b}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "'Rapor Meraklısı' ilk rapor indirilince verilir", "Raporu İndir", "Rozet verilir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "10", "Market", "2026-11-10"); s.rapor("2026-11")
        a = "rapor-meraklisi" in s.rozetler()
        with s.pg.expect_download():
            s.pg.click("#download-btn")
        b = "rapor-meraklisi" in s.rozetler()
        return (not a) and b, f"İndirmeden önce: {a}; sonra: {b}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "'Disiplinli Bütçeci' 3 limit-altı ay sonunda verilir – sınır değer", "2 ay, sonra 3 ay limiti aşmadan", "2 ayda yok, 3 ayda verilir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "100", "Market", "2026-08-10"); s.islem("gider", "100", "Market", "2026-09-10")
        a = "disiplinli-butceci" in s.rozetler()
        s.islem("gider", "100", "Market", "2026-10-10")
        b = "disiplinli-butceci" in s.rozetler()
        return (not a) and b, f"2 ayda: {a}; 3 ayda: {b}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "Limit aşılan ay 'Disiplinli Bütçeci' sayısına girmez", "3 ay, biri Market limitini aşıyor", "Rozet verilmez.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "100", "Market", "2026-08-10"); s.islem("gider", "6000", "Market", "2026-09-10"); s.islem("gider", "100", "Market", "2026-10-10")
        return "disiplinli-butceci" not in s.rozetler(), f"Rozet verildi mi: {'disiplinli-butceci' in s.rozetler()}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "Rozet yalnızca bir kez verilir, tarihi değişmez", "Hedef tamamlanır; sonra yeni işlemler girilir", "Rozet tarihi ilk kazanılan günde kalır.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "100"); s.ayir(1, "100")
        ilk = dict(s.rozetler()); s.islem("gider", "5", "Market", "2026-11-10")
        return s.rozetler() == ilk, f"Rozetler: {s.rozetler()}"
    finally:
        s.kapat()


@tc("UC-15 Rozetler", "Profilde kazanılan ve kilitli rozetler listelenir", "Hedef Avcısı kazanılmış hesapta Profil açılır", "Kazanılan rozet 'Kazanıldı', diğerleri 'Kilitli' görünür; sayaç '1/6'.")
def _(br):
    s = Site(br).yeni()
    try:
        s.hedef_ekle("T", "100"); s.ayir(1, "100"); s.git("profile")
        k = s.pg.eval_on_selector_all("#pf-badges .pf-badge.earned", "e => e.length"); l = s.pg.eval_on_selector_all("#pf-badges .pf-badge.locked", "e => e.length")
        sayac = s.pg.inner_text("#pf-bdg")
        return (k, l, sayac) == (1, 5, "1/6"), f"Kazanılan: {k}; kilitli: {l}; sayaç: {sayac}"
    finally:
        s.kapat()


# ================================================================================ PROFİL
@tc("Profil", "Ad güncelleme", "Ad: 'Ayşe Demir'", "Ad güncellenir; üst çubuk ve kayıt yenilenir.")
def _(br):
    s = Site(br).yeni()
    try:
        s.git("profile"); s.pg.fill("#pf-name-input", "Ayşe Demir"); s.pg.click("#profile-form button[type=submit]")
        ad = s.pg.inner_text("#side-name")
        kayit = s.pg.evaluate("JSON.parse(localStorage.getItem('cb_users'))['test@mail.com'].name")
        return ad == "Ayşe Demir" and kayit == "Ayşe Demir", f"Üst çubuk: {ad}; kayıtlı ad: {kayit}"
    finally:
        s.kapat()


@tc("Profil", "Kısa ad reddedilir – sınır değer", "Ad: 'A'", "Hata: 'Lütfen adınızı ve soyadınızı girin.'")
def _(br):
    s = Site(br).yeni()
    try:
        s.git("profile"); s.pg.fill("#pf-name-input", "A"); s.pg.click("#profile-form button[type=submit]")
        h = s.pg.inner_text("#profile-error") if s.pg.is_visible("#profile-error") else None
        return h == "Lütfen adınızı ve soyadınızı girin.", f"Hata: '{h}'"
    finally:
        s.kapat()


def _sifre(s, cur, n1, n2):
    s.git("profile")
    s.pg.fill("#pw-current", cur); s.pg.fill("#pw-new", n1); s.pg.fill("#pw-new2", n2)
    s.pg.click("#password-form button[type=submit]")
    return s.pg.inner_text("#password-error") if s.pg.is_visible("#password-error") else None


@tc("Profil", "Şifre değiştirme doğrulamaları", "Yanlış mevcut şifre; 5 karakterli yeni şifre; eşleşmeyen şifreler; eskisiyle aynı şifre", "Sırasıyla: 'Mevcut şifre hatalı.', 'Yeni şifre en az 6 karakter olmalı.', 'Yeni şifreler eşleşmiyor.', 'Yeni şifre mevcut şifreden farklı olmalı.'")
def _(br):
    s = Site(br).yeni()
    try:
        r = [_sifre(s, "yanlis", "yeni123", "yeni123"), _sifre(s, "123456", "abcde", "abcde"), _sifre(s, "123456", "yeni123", "yeni124"), _sifre(s, "123456", "123456", "123456")]
        bek = ["Mevcut şifre hatalı.", "Yeni şifre en az 6 karakter olmalı.", "Yeni şifreler eşleşmiyor.", "Yeni şifre mevcut şifreden farklı olmalı."]
        return r == bek, f"Mesajlar: {r}"
    finally:
        s.kapat()


@tc("Profil", "Şifre başarıyla değişir; yeni şifreyle giriş yapılır", "123456 → yeni123", "'Şifreniz güncellendi.' bildirimi; çıkış sonrası eski şifre reddedilir, yeni şifre kabul edilir.")
def _(br):
    s = Site(br).yeni()
    try:
        h = _sifre(s, "123456", "yeni123", "yeni123"); t = s.toast()
        s.pg.click("#logout-btn")
        eski = s.giris("test@mail.com", "123456"); yeni = s.giris("test@mail.com", "yeni123")
        return h is None and t == "Şifreniz güncellendi." and eski == "E-posta veya şifre hatalı." and yeni is None, f"Bildirim: '{t}'; eski şifre: '{eski}'; yeni şifre hata: {yeni}"
    finally:
        s.kapat()


# ================================================================================ FONKSİYONEL OLMAYAN
@tc("FO Veri Saklama", "Sayfa yenilenince tüm veri korunur", "İşlem, hedef ve rozet oluşturulur; sayfa yenilenir", "Hepsi yenilemeden sonra da görünür.")
def _(br):
    s = Site(br).yeni()
    try:
        s.islem("gider", "40", "Market", "2026-11-10"); s.hedef_ekle("T", "100"); s.ayir(1, "100")
        s.pg.reload(); s.pg.wait_for_selector("#app-view:not([hidden])")
        d = s.veri()
        return len(d["transactions"]) == 1 and d["goals"][0]["saved"] == 100 and "hedef-avcisi" in d["badges"] and "40,00" in s.satirlar()[0], f"Kayıtlar: {len(d['transactions'])} işlem, birikim {d['goals'][0]['saved']}, rozetler {list(d['badges'])}"
    finally:
        s.kapat()


@tc("FO Performans", "5.000 kayıtlı hesapta açılış, işlem ekleme ve rapor geçişi kısa sürede tamamlanır", "5.000 işlem yüklü hesap", "Her işlem 1 saniyenin altında tamamlanır.")
def _(br):
    s = Site(br).yeni()
    try:
        s.seed(islemler=[{"date": f"2026-{1+i%12:02d}-{1+i%27:02d}", "type": "gider" if i % 5 else "gelir", "category": ["Market", "Ulaşım", "Fatura", "Eğlence"][i % 4] if i % 5 else "Maaş", "amount": 10 + i % 90} for i in range(5000)])
        t0 = time.time(); s.pg.reload(); s.pg.wait_for_selector("#app-view:not([hidden])"); acilis = (time.time() - t0) * 1000
        s.pg.fill("#tx-amount", "99")
        ekleme = s.pg.evaluate("() => { const t = performance.now(); document.querySelector('#tx-form button[type=submit]').click(); return performance.now() - t; }")
        rapor = s.pg.evaluate("() => { const t = performance.now(); document.querySelector('[data-view=reports]').click(); return performance.now() - t; }")
        return max(acilis, ekleme, rapor) < 1000, f"Açılış: {acilis:.0f} ms; işlem ekleme: {ekleme:.0f} ms; rapor ekranı: {rapor:.0f} ms"
    finally:
        s.kapat()


@tc("FO Duyarlı Tasarım", "Dört ekran genişliğinde yatay taşma olmaz", "1366, 1024, 820 ve 390 px genişlikte 4 sayfa gezilir", "Hiçbir durumda yatay kaydırma çıkmaz.")
def _(br):
    s = Site(br).demo()
    try:
        tasma = []
        for w in (1366, 1024, 820, 390):
            s.pg.set_viewport_size({"width": w, "height": 800}); s.pg.wait_for_timeout(120)
            for v in ("dashboard", "reports", "goals", "profile"):
                s.git(v); s.pg.wait_for_timeout(40)
                if not s.pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"):
                    tasma.append(f"{w}/{v}")
        return not tasma, f"16 durumdan taşma olanlar: {tasma if tasma else 'yok'}"
    finally:
        s.kapat()


@tc("FO Duyarlı Tasarım", "Dar ekranda (390 px) işlem satırı düğmeleri erişilebilir kalır", "390 px genişlikte işlem listesi", "Satır işlem düğmeleri ekran içinde ve tıklanabilir.")
def _(br):
    s = Site(br, genislik=390)
    try:
        s.yeni(); s.islem("gider", "10", "Market", "2026-11-10")
        el = s.dugme(1, "edit")
        kutu = el.bounding_box(); gorunur = el.is_visible()
        return gorunur and kutu is not None, f"Düğme görünür: {gorunur}; konum: {kutu}"
    finally:
        s.kapat()


@tc("FO Güvenlik", "Kullanıcı girdileri her yerde kaçışlanır (XSS)", "Kullanıcı adı, hedef adı ve açıklamada <img onerror> metni", "Hiçbir yerde script çalışmaz.")
def _(br):
    s = Site(br)
    try:
        s.kayit("<img src=x onerror=window.__x1=1>", "xss@mail.com", "abcdef")
        s.islem("gider", "10", "Market", acik="<img src=x onerror=window.__x2=1>")
        s.hedef_ekle("<img src=x onerror=window.__x3=1>", "100"); s.git("profile"); s.git("dashboard")
        c = s.pg.evaluate("[window.__x1, window.__x2, window.__x3].filter(Boolean).length")
        return c == 0, f"Çalışan script sayısı: {c}"
    finally:
        s.kapat()


@tc("FO Hata Toleransı", "Bozuk kayıtlı hesap verisiyle açılışta uygulama çökmez", "cb_users alanı bozuk JSON ('{bozuk')", "Giriş ekranı açılır, JavaScript hatası olmaz.")
def _(br):
    s = Site(br, init_js="if(!localStorage.getItem('x')){localStorage.setItem('x','1');localStorage.setItem('cb_users','{bozuk');}")
    try:
        return s.pg.is_visible("#auth-view") and not s.hatalar, f"Giriş ekranı: {s.pg.is_visible('#auth-view')}; JS hataları: {s.hatalar}"
    finally:
        s.kapat()


@tc("FO Hata Toleransı", "Bozuk kullanıcı verisi (cb_data) ile giriş uygulamayı çökertmez", "Hesabın veri alanı bozuk JSON yapılır, giriş yapılır", "Uygulama açılır (boş veriyle), JavaScript hatası olmaz.")
def _(br):
    s = Site(br).yeni()
    try:
        s.pg.evaluate("([k]) => localStorage.setItem(k, '{bozuk')", [f"cb_data_{s.email}"])
        s.pg.reload(); s.pg.wait_for_timeout(400)
        return s.pg.is_visible("#app-view") and not s.hatalar, f"Uygulama açık: {s.pg.is_visible('#app-view')}; JS hataları: {s.hatalar}"
    finally:
        s.kapat()


@tc("FO Hata Toleransı", "Tarayıcı depolaması yazılamayınca (kota dolu) uygulama çökmez", "localStorage.setItem hata verecek şekilde engellenir", "Kayıt ve işlem ekleme çalışır, JavaScript hatası olmaz.")
def _(br):
    s = Site(br, init_js="Storage.prototype.setItem = function(){ throw new Error('QuotaExceededError'); };")
    try:
        h = s.kayit("Ali Veli", "ali@mail.com", "abcdef")
        e = s.islem("gider", "10", "Market", "2026-11-10") if s.pg.is_visible("#app-view") else "uygulama açılmadı"
        return s.pg.is_visible("#app-view") and e is None and not s.hatalar, f"Kayıt hatası: {h}; işlem hatası: {e}; JS hataları: {s.hatalar}"
    finally:
        s.kapat()


@tc("FO Kullanılabilirlik", "Tüm hata mesajları Türkçedir", "Kayıt, giriş, işlem, hedef ve şifre formlarında 15 geçersiz girdi", "Hiçbir mesaj İngilizce/teknik değildir; hepsi anlaşılır Türkçe cümledir.")
def _(br):
    s = Site(br)
    try:
        m = [s.kayit("A", "a@b.co", "123456"), s.kayit("Ali", "ali@mail", "123456"), s.kayit("Ali", "ali@mail.com", "123"), s.kayit("Ali", "asli@ceptebutce.com", "123456")]
        s.pg.click("[data-switch=login]")
        m += [s.giris("yok@mail.com", "x"), s.giris("", "x"), s.giris("asli@ceptebutce.com", "")]
        s.giris(*DEMO)
        m += [s.islem("gider", t) for t in ("0", "-1", "abc", "1000000001")]
        m += [s.hedef_ekle("", "5"), s.hedef_ekle("X", "abc")]
        teknik = [x for x in m if not x or any(k in x for k in ("Error", "undefined", "NaN", "null", "Exception"))]
        return len(m) == 13 and not teknik, f"{len(m)} hata mesajı denendi; teknik/boş mesajlar: {teknik if teknik else 'yok'}"
    finally:
        s.kapat()


@tc("FO Kullanılabilirlik", "Her sayfada sayfaya özel yardım penceresi açılır", "Genel Bakış, Raporlar, Hedefler, Profil sayfalarında ? düğmesi", "Dört sayfada da farklı başlıklı yardım penceresi görünür.")
def _(br):
    s = Site(br).demo()
    try:
        basliklar = []
        for v in ("dashboard", "reports", "goals", "profile"):
            s.git(v); s.pg.click("#help-btn")
            basliklar.append(s.pg.inner_text("#help-pop strong"))
            s.pg.keyboard.press("Escape")
        return len(set(basliklar)) == 4, f"Başlıklar: {basliklar}"
    finally:
        s.kapat()


@tc("FO Kullanılabilirlik", "Hata alanları ekran okuyucuya duyurulur (role=alert)", "Form hata alanlarının işaretlenmesi", "Kayıt, giriş, işlem ve hedef formu hata alanları role=alert içerir.")
def _(br):
    s = Site(br)
    try:
        sayi = s.pg.evaluate("['login-error','register-error','tx-error','goal-error'].filter(i => document.getElementById(i) && document.getElementById(i).getAttribute('role') === 'alert').length")
        return sayi == 4, f"role=alert olan hata alanı: {sayi} / 4"
    finally:
        s.kapat()


@tc("FO Hesap Tutarlılığı", "Rastgele 30 işlem kümesinde Gelir − Gider = Kalan Bakiye her zaman sağlanır (rastgele test)", "30 rastgele tam sayılı işlem kümesi", "Raporlarda Gelir − Gider = Kalan Bakiye eşitliği her kümede tam tutar.")
def _(br):
    rnd = random.Random(7)
    s = Site(br).yeni()
    hatali = 0
    try:
        for _t in range(30):
            d = s.veri(); d["transactions"] = [{"id": f"r{i}", "date": "2026-11-10", "type": rnd.choice(["gelir", "gider"]), "category": "Diğer", "description": "", "amount": rnd.randint(1, 50000)} for i in range(rnd.randint(0, 15))]
            s.pg.evaluate("([k, v]) => localStorage.setItem(k, JSON.stringify(v))", [f"cb_data_{s.email}", d])
            s.pg.reload(); s.pg.wait_for_selector("#app-view:not([hidden])")
            r = s.rapor("2026-11")
            sayi = lambda x: int(x.replace("₺", "").replace(".", "").replace("-", "-") or 0) if x not in ("₺0",) else 0
            g, gi = sayi(r["st-income"]), sayi(r["st-expense"])
            b = int(r["st-balance"].replace("₺", "").replace(".", ""))
            if g - gi != b:
                hatali += 1
        return hatali == 0, f"30 kümeden eşitliği bozulan: {hatali}"
    finally:
        s.kapat()


# ================================================================================ ÇALIŞTIRICI
def calistir(secim=None):
    sonuclar = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for no, t in enumerate(TESTLER, 1):
            if secim and no not in secim:
                continue
            ilk = time.time()
            try:
                ok, gercek = t["fn"](br)
            except Eksik as e:
                ok, gercek = False, str(e)
            except Exception as e:
                ok, gercek = False, f"Beklenmeyen hata: {type(e).__name__}: {str(e)[:160]}"
            sonuclar.append({"no": no, "uc": t["uc"], "ad": t["ad"], "girdi": t["girdi"], "beklenen": t["beklenen"], "tip": t["tip"],
                             "gercek": gercek, "gecti": bool(ok), "sure_ms": round((time.time() - ilk) * 1000)})
            print(f"{no:3d} {'GEÇTİ ' if ok else 'KALDI '} {t['uc'][:30]:30s} {t['ad'][:72]}", flush=True)
        br.close()
    return sonuclar


if __name__ == "__main__":
    cikis = sys.argv[1] if len(sys.argv) > 1 else "sonuc.json"
    secim = {int(x) for x in sys.argv[2:]} or None
    sonuc = calistir(secim)
    Path(cikis).write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    g = sum(1 for r in sonuc if r["gecti"])
    print(f"\nToplam {len(sonuc)} senaryo: {g} geçti, {len(sonuc) - g} kaldı.")
