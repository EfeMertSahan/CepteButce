(() => {
  'use strict';

  /* =====================================================
     AYARLAR
     ===================================================== */
  const REF_MONTH = '2026-11';        // Varsayılan dönem (Kasım 2026)
  const DEFAULT_DATE = '2026-11-26';  // "Tarih" alanının varsayılan değeri
  const SEED_FOR_NEW_USERS = false;   // false: yeni hesaplar boş başlar (true yaparsanız örnek veri yüklenir)

  const DEMO_USER = { name: 'Aslı Yılmaz', email: 'asli@ceptebutce.com', pass: '12345678' };

  const MONTHS_SHORT = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'];
  const MONTHS_LONG = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];

  const CATEGORIES = {
    gider: ['Market', 'Ulaşım', 'Fatura', 'Eğlence', 'Sağlık', 'Birikim', 'Diğer'],
    gelir: ['Maaş', 'Ek Gelir', 'Diğer']
  };
  // Aylık bütçe limitleri (uyarılar için)
  const LIMITS = { 'Market': 5000, 'Ulaşım': 3000, 'Fatura': 3000, 'Eğlence': 1700, 'Sağlık': 2000, 'Diğer': 2000 };
  // Bütçe limiti uyarılarına ve "Disiplinli Bütçeci" hesabına dahil edilmeyen kategoriler
  const NO_LIMIT = ['Birikim'];
  const COLORS = {
    'Market': '#346acd', 'Ulaşım': '#21b67f', 'Fatura': '#f2b13f',
    'Eğlence': '#ef6a64', 'Sağlık': '#8b5cf6', 'Birikim': '#0ea5e9', 'Diğer': '#94a3b8'
  };
  const SLUG = {
    'Market': 'market', 'Ulaşım': 'ulasim', 'Fatura': 'fatura', 'Eğlence': 'eglence',
    'Sağlık': 'saglik', 'Birikim': 'birikim', 'Diğer': 'diger', 'Maaş': 'maas', 'Ek Gelir': 'ekgelir'
  };

  /* =====================================================
     İKONLAR (Lucide tarzı, 24x24)
     ===================================================== */
  const ICONS = {
    'wallet': '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    'home': '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    'chart': '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    'target': '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    'bell': '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    'plus': '<path d="M5 12h14"/><path d="M12 5v14"/>',
    'alert': '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    'log-out': '<path d="m16 17 5-5-5-5"/><path d="M21 12H9"/><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>',
    'arrow-up': '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
    'arrow-down': '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
    'shield': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
    'medal': '<path d="M7.21 15 2.66 7.14a2 2 0 0 1 .13-2.2L4.4 2.8A2 2 0 0 1 6 2h12a2 2 0 0 1 1.6.8l1.6 2.14a2 2 0 0 1 .14 2.2L16.79 15"/><path d="M11 12 5.12 2.2"/><path d="m13 12 5.88-9.8"/><path d="M8 7h8"/><circle cx="12" cy="17" r="5"/><path d="M12 18v-2h-.5"/>',
    'lock': '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    'check': '<path d="M20 6 9 17l-5-5"/>',
    'pencil': '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
    'trash': '<path d="M10 11v6"/><path d="M14 11v6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    'sparkles': '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/>'
  };
  const icon = (name, cls = '') =>
    `<svg ${cls ? `class="${cls}" ` : ''}data-icon="${name}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;

  function hydrateIcons(root = document) {
    root.querySelectorAll('svg[data-icon]').forEach((svg) => {
      if (svg.dataset.ready) return;
      svg.setAttribute('viewBox', '0 0 24 24');
      svg.setAttribute('aria-hidden', 'true');
      svg.innerHTML = ICONS[svg.dataset.icon] || '';
      svg.dataset.ready = '1';
    });
  }

  /* =====================================================
     YARDIMCILAR
     ===================================================== */
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const groupInt = (str) => str.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const fmtInt = (n) => groupInt(String(Math.round(n)));
  const fmtMoney = (n) => {
    const [i, d] = Math.abs(n).toFixed(2).split('.');
    return `${groupInt(i)},${d}`;
  };
  const fmtDate = (iso) => {
    const [y, m, d] = iso.split('-').map(Number);
    return `${d} ${MONTHS_SHORT[m - 1]} ${y}`;
  };
  const monthKey = (iso) => iso.slice(0, 7);
  const monthLabel = (key) => {
    const [y, m] = key.split('-').map(Number);
    return `${MONTHS_LONG[m - 1]} ${y}`;
  };
  const monthName = (key) => MONTHS_LONG[Number(key.split('-')[1]) - 1];
  const prevMonth = (key) => {
    let [y, m] = key.split('-').map(Number);
    m -= 1; if (m === 0) { m = 12; y -= 1; }
    return `${y}-${String(m).padStart(2, '0')}`;
  };
  const initials = (name) =>
    name.trim().split(/\s+/).filter(Boolean).map((p) => p[0]).slice(0, 2).join('').toLocaleUpperCase('tr-TR') || '?';
  const parseAmount = (str) => {
    let s = String(str).trim().replace(/[₺\s]/g, '');
    if (!s) return NaN;
    if (s.includes(',')) s = s.replace(/\./g, '').replace(',', '.');
    else if ((s.match(/\./g) || []).length > 1 || /\.\d{3}$/.test(s)) s = s.replace(/\./g, '');
    const n = Number(s);
    return Number.isFinite(n) ? n : NaN;
  };
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

  // Türkçe ek: "%80'ine", "%90'ına" ...
  function dativeSuffix(n) {
    const unit = { 1: 'ine', 2: 'sine', 3: 'üne', 4: 'üne', 5: 'ine', 6: 'sına', 7: 'sine', 8: 'ine', 9: 'una' };
    const tens = { 10: 'una', 20: 'sine', 30: 'una', 40: 'ına', 50: 'sine', 60: 'ına', 70: 'ine', 80: 'ine', 90: 'ına', 100: 'üne' };
    return n % 10 !== 0 ? unit[n % 10] : (tens[n] || 'ine');
  }

  // Not: Demo amaçlı basit karma. Gerçek bir sistemde şifre sunucuda güvenli saklanmalıdır.
  const hash = (s) => { let h = 5381; for (const c of s) h = ((h << 5) + h + c.charCodeAt(0)) | 0; return String(h); };

  /* =====================================================
     ROZETLER
     ===================================================== */
  const todayISO = () => {
    const n = new Date();
    return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, '0')}-${String(n.getDate()).padStart(2, '0')}`;
  };
  // Örnek veriyle gelen rozetler (görsellerdeki gibi)
  const SEED_BADGES = { 'hedef-avcisi': '2026-09-14', 'disiplinli-butceci': '2026-10-31', 'tasarruf-ustasi': '2026-11-10' };

  // Hiçbir kategoride limiti aşmadan geçen ay sayısı
  function disciplinedMonths(d) {
    const months = {};
    d.transactions.forEach((t) => {
      if (t.type !== 'gider') return;
      const m = (months[monthKey(t.date)] = months[monthKey(t.date)] || {});
      m[t.category] = (m[t.category] || 0) + t.amount;
    });
    return Object.values(months)
      .filter((byCat) => Object.entries(byCat).every(([c, v]) => NO_LIMIT.includes(c) || v <= (LIMITS[c] || 2000))).length;
  }
  const totalSaved = (d) => d.goals.reduce((sum, g) => sum + g.saved, 0);

  // Rozetler: kural (test) sağlanınca otomatik kazanılır ve tarihiyle saklanır
  const BADGES = [
    { id: 'hedef-avcisi', icon: 'target', name: 'Hedef Avcısı', desc: 'İlk hedefine ulaştın',
      hint: 'Bir tasarruf hedefini %100 doldur.', test: (d) => d.goals.some((g) => g.saved >= g.target) },
    { id: 'disiplinli-butceci', icon: 'shield', name: 'Disiplinli Bütçeci', desc: '3 ay bütçene sadık kaldın',
      hint: '3 farklı ayda hiçbir kategoride limiti aşma.', test: (d) => disciplinedMonths(d) >= 3 },
    { id: 'tasarruf-ustasi', icon: 'medal', name: 'Tasarruf Ustası', desc: '₺10.000 birikim yaptın',
      hint: 'Hedeflerine toplam ₺10.000 ayır.', test: (d) => totalSaved(d) >= 10000 },
    { id: 'rapor-meraklisi', icon: 'chart', name: 'Rapor Meraklısı', desc: 'İlk raporunu indirdin',
      hint: 'Raporlar sayfasından bir rapor indir.', test: (d) => !!(d.flags && d.flags.reportDownloaded) },
    { id: 'buyuk-hayalci', icon: 'sparkles', name: 'Büyük Hayalci', desc: '₺50.000 üzeri hedef koydun',
      hint: '₺50.000 veya üzeri bir hedef oluştur.', test: (d) => d.goals.some((g) => g.target >= 50000) },
    { id: 'duzenli-takipci', icon: 'wallet', name: 'Düzenli Takipçi', desc: '20 işlem kaydettin',
      hint: 'Toplam 20 gelir/gider işlemi ekle.', test: (d) => d.transactions.length >= 20 }
  ];

  // Yeni kazanılan rozetleri işler ve döndürür
  function checkBadges() {
    const d = state.data;
    d.badges = d.badges || {};
    d.flags = d.flags || {};
    const fresh = [];
    BADGES.forEach((b) => {
      if (!d.badges[b.id] && b.test(d)) { d.badges[b.id] = todayISO(); fresh.push(b); }
    });
    return fresh;
  }

  /* =====================================================
     SAYFAYA ÖZEL YARDIM METİNLERİ
     ===================================================== */
  const HELP = {
    dashboard: {
      title: 'Genel Bakış nasıl kullanılır?',
      intro: 'Gelir ve giderlerinizi buradan kaydeder, son hareketlerinizi takip edersiniz.',
      steps: [
        'Soldaki formda Gelir veya Gider sekmesini seçin.',
        'Tutarı, kategoriyi ve tarihi girin. İsterseniz kısa bir not ekleyin.',
        'İşlemi Ekle düğmesine basın. İşlem sağdaki listede en üstte görünür.'
      ],
      tips: [
        'Bir kategori aylık limitinizin %80\u2019ine ulaşırsa üstte sarı bir uyarı çıkar. Zil simgesinde de görebilirsiniz.',
        'Tümünü Gör ile tüm işlemlerinizi listeleyin, Daha Az Göster ile geri dönün.',
        'Listedeki kalem simgesiyle bir işlemi düzenleyebilir, çöp kutusu simgesiyle silebilirsiniz.',
        'Tutarı 1.250,50 gibi virgüllü yazabilirsiniz.'
      ]
    },
    reports: {
      title: 'Raporlar nasıl okunur?',
      intro: 'Seçtiğiniz aydaki gelir, gider ve harcama dağılımınızı görürsünüz.',
      steps: [
        'Dönem Seçin listesinden incelemek istediğiniz ayı seçin.',
        'Üstteki kartlar toplam gelir, gider ve kalan bakiyeyi gösterir. Yüzdeler önceki aya göre değişimdir.',
        'Halka grafik ve sağdaki liste, harcamalarınızın kategorilere göre dağılımını gösterir.',
        'Raporu İndir düğmesi bu dönemin özetini Excel\u2019de açılabilen bir dosya olarak kaydeder.'
      ],
      tips: [
        'Grafiğin ortasındaki oran, giderinizin gelirinizin yüzde kaçı olduğunu gösterir.',
        'Verisi olmayan aylarda grafik boş görünür.'
      ]
    },
    goals: {
      title: 'Hedefler nasıl çalışır?',
      intro: 'Bir şey için birikim yapmak istediğinizde hedef oluşturup ilerlemenizi izlersiniz.',
      steps: [
        'Hedef Adı ve Hedef Tutarı yazıp Hedef Oluştur düğmesine basın.',
        'Hedef kartındaki Para Ayır düğmesiyle birikim ekleyin. İlerleme çubuğu ve yüzde güncellenir.',
        'Hedefinizi tamamlayınca ya da birikiminiz arttıkça Kazanılan Rozetler bölümüne yeni rozetler eklenir.'
      ],
      tips: [
        'Tüm rozetleri ve nasıl kazanılacaklarını Profil sayfasında görebilirsiniz.',
        'Biriken tutar hedef tutarı geçmez, hedef dolunca %100\u2019de kalır.'
      ]
    },
    profile: {
      title: 'Profil sayfası',
      intro: 'Hesap bilgilerinizi, istatistiklerinizi ve rozetlerinizi buradan yönetirsiniz.',
      steps: [
        'Hesap Bilgileri bölümünden adınızı güncelleyip Bilgileri Kaydet\u2019e basın.',
        'Şifre Değiştir bölümünde mevcut şifrenizi girin, sonra yeni şifrenizi iki kez yazın.',
        'Rozetlerim bölümünde kazandıklarınızı ve kilitli rozetlerin nasıl alınacağını görün.',
        'Özellik kartlarına tıklayarak ilgili sayfaya geçin.'
      ],
      tips: [
        'E-posta adresi hesabınızın kimliği olduğu için değiştirilemez.',
        'Sol alttaki hesap kartına ya da sağ üstteki adınıza tıklayarak buraya gelebilirsiniz.'
      ]
    }
  };

  /* =====================================================
     DEPOLAMA (localStorage)
     ===================================================== */
  const store = {
    get(key, fallback) {
      try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
      catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* sessizce geç */ }
    }
  };
  const dataKey = (email) => 'cb_data_' + email.toLowerCase();

  function seedData() {
    const tx = (date, category, description, amount, type = 'gider') =>
      ({ id: uid(), date, category, description, amount, type });
    return {
      transactions: [
        tx('2026-11-24', 'Market', 'Haftalık alışveriş', 1240),
        tx('2026-11-22', 'Maaş', 'Kasım ayı maaşı', 15000, 'gelir'),
        tx('2026-11-18', 'Fatura', 'Elektrik faturası', 680),
        tx('2026-11-15', 'Ulaşım', 'İstanbulkart yükleme', 350),
        tx('2026-11-12', 'Ulaşım', 'Taksi ve şehir içi ulaşım', 1000),
        tx('2026-11-10', 'Market', 'Manav ve kasap', 1200),
        tx('2026-11-09', 'Eğlence', 'Sinema ve yemek', 760),
        tx('2026-11-08', 'Fatura', 'Doğalgaz faturası', 1190),
        tx('2026-11-05', 'Ulaşım', 'Akaryakıt', 690),
        tx('2026-11-03', 'Market', 'Temizlik ürünleri', 790),
        tx('2026-11-02', 'Eğlence', 'Konser bileti', 600)
      ],
      goals: [
        { id: uid(), name: 'Yeni Laptop', target: 25000, saved: 15000 },
        { id: uid(), name: 'Yaz Tatili', target: 15000, saved: 9000 }
      ],
      // Önceki aya göre değişim (örnek veri)
      trends: { '2026-11': { gelir: 12.4, gider: -3.2, kalan: 18.7 } },
      badges: { ...SEED_BADGES },
      flags: {}
    };
  }

  /* =====================================================
     DURUM
     ===================================================== */
  // Örnek verisi olan hesaplar Kasım 2026'da açılır; boş (yeni) hesaplar bugünün ayında
  const refMonth = () => (state.data && state.data.transactions.length ? REF_MONTH : todayISO().slice(0, 7));

  const state = {
    user: null,        // { name, email }
    data: null,        // { transactions, goals, trends }
    view: 'dashboard',
    txType: 'gider',
    showAll: false,
    period: REF_MONTH,
    depositGoalId: null,
    editId: null,
    deleteId: null
  };

  // Kaydeder; bu arada kazanılan yeni rozet varsa haber verir
  function saveData() {
    const fresh = checkBadges();
    store.set(dataKey(state.user.email), state.data);
    if (fresh.length) {
      renderGoalBadges();
      if (state.view === 'profile') renderProfile();
      setTimeout(() => toast(`Yeni rozet kazandınız: ${fresh.map((b) => b.name).join(', ')}`), 2300);
    }
  }

  /* =====================================================
     KULLANICI İŞLEMLERİ
     ===================================================== */
  function ensureDemoUser() {
    const users = store.get('cb_users', {});
    if (!users[DEMO_USER.email]) {
      users[DEMO_USER.email] = { name: DEMO_USER.name, pass: hash(DEMO_USER.pass), created: todayISO() };
      store.set('cb_users', users);
    }
    if (!store.get(dataKey(DEMO_USER.email), null)) store.set(dataKey(DEMO_USER.email), seedData());
  }

  const validEmail = (v) => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);

  function showError(id, msg) {
    const el = $('#' + id);
    el.textContent = msg;
    el.hidden = !msg;
  }

  function login(email, record) {
    const users = store.get('cb_users', {});
    const u = record || users[email] || { name: email, created: null };   // depolama yazılamasa bile bellekteki kayıt kullanılır
    state.user = { name: u.name, email, created: u.created || null };
    state.data = store.get(dataKey(email), null) || { transactions: [], goals: [], trends: {}, badges: {}, flags: {} };
    state.data.trends = state.data.trends || {};
    state.data.flags = state.data.flags || {};
    // Rozet alanı olmayan eski kayıtlar: örnek rozetleri koru
    if (!state.data.badges) {
      state.data.badges = (state.data.transactions.length || state.data.goals.length) ? { ...SEED_BADGES } : {};
    }
    checkBadges();
    store.set(dataKey(email), state.data);
    store.set('cb_session', email);
    state.view = 'dashboard';
    state.showAll = false;
    state.txType = 'gider';
    state.period = refMonth();
    showApp();
  }

  function logout() {
    localStorage.removeItem('cb_session');
    state.user = null; state.data = null;
    showAuth('login');
  }

  /* =====================================================
     GÖRÜNÜM GEÇİŞLERİ
     ===================================================== */
  function showAuth(mode) {
    $('#app-view').hidden = true;
    $('#auth-view').hidden = false;
    $('#login-form').hidden = mode !== 'login';
    $('#register-form').hidden = mode !== 'register';
    $('#auth-sub').textContent = mode === 'login'
      ? 'Finansal kontrolünüz tek bir yerde.'
      : 'Bütçenizi yönetmeye bugün başlayın.';
    ['login-error', 'register-error'].forEach((id) => showError(id, ''));
    document.title = 'CepteBütçe';
  }

  function applyUser() {
    const ini = initials(state.user.name);
    $('#side-initials').textContent = ini;
    $('#top-initials').textContent = ini;
    $('#side-name').textContent = state.user.name;
    $('#top-name').textContent = state.user.name;
    $('#side-email').textContent = state.user.email;
  }

  function showApp() {
    $('#auth-view').hidden = true;
    $('#app-view').hidden = false;
    applyUser();
    resetTxForm();
    renderAll();
    switchView(state.view);
  }

  const TITLES = { dashboard: 'Genel Bakış', reports: 'Raporlar ve Analiz', goals: 'Tasarruf Hedefleri', profile: 'Profilim' };

  function switchView(view) {
    state.view = view;
    $$('.view').forEach((v) => { v.hidden = v.id !== 'view-' + view; });
    $$('[data-view]').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
    $('#page-title').textContent = TITLES[view];
    document.title = TITLES[view] + ' · CepteBütçe';
    closePopovers();
    window.scrollTo(0, 0);
    if (view === 'reports') renderReports();
    if (view === 'goals') renderGoals();
    if (view === 'profile') renderProfile();
  }

  function renderAll() {
    renderTransactions();
    renderBudgetAlert();
    renderBell();
    renderPeriodOptions();
    renderReports();
    renderGoals();
  }

  /* =====================================================
     GENEL BAKIŞ
     ===================================================== */
  const sortedTx = () =>
    [...state.data.transactions].sort((a, b) => (b.date.localeCompare(a.date)) || (b.id.localeCompare(a.id)));

  function currentMonth() {
    const list = sortedTx();
    return list.length ? monthKey(list[0].date) : refMonth();
  }

  function renderTransactions() {
    const list = sortedTx();
    const rows = state.showAll ? list : list.slice(0, 4);
    const body = $('#tx-body');
    if (!rows.length) {
      body.innerHTML = '<tr><td class="empty" colspan="5">Henüz işlem yok. Soldaki formdan ilk işleminizi ekleyin.</td></tr>';
    } else {
      body.innerHTML = rows.map((t) => {
        const neg = t.type === 'gider';
        return `<tr class="${state.editId === t.id ? 'editing' : ''}">
          <td>${fmtDate(t.date)}</td>
          <td><span class="pill pill-${SLUG[t.category] || 'diger'}">${esc(t.category)}</span></td>
          <td>${esc(t.description || '—')}</td>
          <td class="r ${neg ? 'neg' : 'pos'}">${neg ? '-' : '+'}₺${fmtMoney(t.amount)}</td>
          <td class="act"><div class="row-actions">
            <button class="act-btn" type="button" data-edit="${t.id}" aria-label="İşlemi düzenle" title="Düzenle">${icon('pencil')}</button>
            <button class="act-btn danger" type="button" data-del="${t.id}" aria-label="İşlemi sil" title="Sil">${icon('trash')}</button>
          </div></td>
        </tr>`;
      }).join('');
    }
    $('#tx-subtitle').textContent = state.showAll
      ? 'Tüm finansal hareketleriniz.'
      : `${monthName(currentMonth())} ayındaki finansal hareketleriniz.`;
    $('#see-all').textContent = state.showAll ? 'Daha Az Göster' : 'Tümünü Gör';
    $('#see-all').hidden = list.length <= 4;
  }

  function monthTotals(key) {
    const out = { income: 0, expense: 0, byCat: {} };
    state.data.transactions.forEach((t) => {
      if (monthKey(t.date) !== key) return;
      if (t.type === 'gelir') out.income += t.amount;
      else { out.expense += t.amount; out.byCat[t.category] = (out.byCat[t.category] || 0) + t.amount; }
    });
    return out;
  }

  // Kategori yüzdelerini en büyük kalan yöntemiyle tam sayıya dağıtır; toplam her zaman 100 olur.
  function sharePercents(entries, total) {
    const raw = entries.map(([, a]) => (a / total) * 100);
    const base = raw.map((r) => Math.floor(r + 1e-9));
    const left = 100 - base.reduce((s, x) => s + x, 0);
    raw.map((r, i) => [r - base[i], i]).sort((a, b) => b[0] - a[0]).slice(0, Math.max(0, left)).forEach(([, i]) => { base[i] += 1; });
    return base;
  }

  function getWarnings() {
    const { byCat } = monthTotals(currentMonth());
    return Object.entries(byCat)
      .filter(([cat]) => !NO_LIMIT.includes(cat))
      .map(([cat, spent]) => {
        const limit = LIMITS[cat] || 2000;
        // Yüzde aşağı yuvarlanır (%79,94 → %79); 'aştı' yalnızca harcama limitten büyükse söylenir.
        return { cat, over: spent > limit, pct: Math.floor((spent * 100) / limit + 1e-9), spent, limit };
      })
      .filter((w) => w.over || w.spent * 100 >= w.limit * 80)
      .sort((a, b) => (b.over - a.over) || (b.pct - a.pct));
  }

  function warningText(w) {
    return w.over
      ? `<strong>Uyarı:</strong> ${esc(w.cat)} kategorisi bütçe limitinizi aştı.`
      : `<strong>Uyarı:</strong> ${esc(w.cat)} kategorisi bütçe limitinizin %${w.pct}'${dativeSuffix(w.pct)} ulaştı.`;
  }

  function renderBudgetAlert() {
    const warns = getWarnings();
    const box = $('#budget-alert');
    box.hidden = !warns.length;
    if (warns.length) {
      box.classList.toggle('danger', warns[0].over);
      $('#budget-alert-text').innerHTML = warningText(warns[0]);
    }
  }

  function renderBell() {
    const warns = getWarnings();
    $('#bell-dot').hidden = !warns.length;
    $('#bell-pop').innerHTML = '<strong>Bildirimler</strong>' + (warns.length
      ? `<ul>${warns.map((w) => `<li>${warningText(w)}</li>`).join('')}</ul>`
      : '<p>Şu an yeni bildiriminiz yok.</p>');
  }

  /* ---- İşlem formu ---- */
  function fillCategories() {
    const sel = $('#tx-category');
    sel.innerHTML = CATEGORIES[state.txType].map((c) => `<option>${esc(c)}</option>`).join('');
  }

  // Formu 'Yeni İşlem' (tx = null) veya 'İşlemi Düzenle' (tx = işlem) kipine alır.
  function setEditMode(tx) {
    state.editId = tx ? tx.id : null;
    $('#tx-form-title').textContent = tx ? 'İşlemi Düzenle' : 'Yeni İşlem';
    $('#tx-form-sub').textContent = tx ? 'Değişiklikleri yapıp kaydedin.' : 'Gelir veya giderinizi ekleyin.';
    $('#tx-submit-text').textContent = tx ? 'Değişiklikleri Kaydet' : 'İşlemi Ekle';
    $('#tx-cancel').hidden = !tx;
  }

  function resetTxForm() {
    setEditMode(null);
    state.txType = 'gider';
    $$('.seg-btn').forEach((b) => b.classList.toggle('active', b.dataset.type === 'gider'));
    fillCategories();
    $('#tx-amount').value = '';
    $('#tx-desc').value = '';
    $('#tx-date').value = state.data.transactions.length ? DEFAULT_DATE : todayISO();
    showError('tx-error', '');
  }

  // Listedeki bir işlemi forma yükleyip düzenleme kipine geçer.
  function startEdit(id) {
    const t = state.data.transactions.find((x) => x.id === id);
    if (!t) return;
    setEditMode(t);
    state.txType = t.type;
    $$('.seg-btn').forEach((b) => b.classList.toggle('active', b.dataset.type === t.type));
    fillCategories();
    $('#tx-category').value = t.category;
    $('#tx-amount').value = String(t.amount).replace('.', ',');
    $('#tx-date').value = t.date;
    $('#tx-desc').value = t.description || '';
    showError('tx-error', '');
    renderTransactions();
    $('#tx-amount').focus();
  }

  function cancelEdit() { resetTxForm(); renderTransactions(); }

  function openConfirm(id) {
    const t = state.data.transactions.find((x) => x.id === id);
    if (!t) return;
    state.deleteId = id;
    $('#confirm-sub').textContent = `${fmtDate(t.date)} · ${t.category} · ₺${fmtMoney(t.amount)} tutarındaki işlem silinsin mi?`;
    $('#confirm-modal').hidden = false;
    setTimeout(() => $('#confirm-cancel').focus(), 30);
  }
  const closeConfirm = () => { $('#confirm-modal').hidden = true; state.deleteId = null; };

  function confirmDelete() {
    const id = state.deleteId;
    state.data.transactions = state.data.transactions.filter((x) => x.id !== id);
    if (state.editId === id) resetTxForm();
    saveData();
    closeConfirm();
    renderTransactions(); renderBudgetAlert(); renderBell(); renderPeriodOptions(); renderReports();
    toast('İşlem silindi.');
  }

  function addTransaction(e) {
    e.preventDefault();
    const amount = parseAmount($('#tx-amount').value);
    const date = $('#tx-date').value;
    if (!(amount > 0)) return showError('tx-error', 'Lütfen geçerli bir tutar girin.');
    if (amount > 1e9) return showError('tx-error', 'Tutar çok büyük.');
    const rounded = Math.round(amount * 100) / 100;          // iki ondalığa yuvarlanmış tutar
    if (!(rounded > 0)) return showError('tx-error', 'Lütfen geçerli bir tutar girin.');   // ör. 0,004 → 0,00
    if (!date) return showError('tx-error', 'Lütfen bir tarih seçin.');
    showError('tx-error', '');

    const fields = { date, type: state.txType, category: $('#tx-category').value, description: $('#tx-desc').value.trim(), amount: rounded };
    const editing = state.editId && state.data.transactions.find((x) => x.id === state.editId);
    if (editing) Object.assign(editing, fields);
    else state.data.transactions.push({ id: uid(), ...fields });
    saveData();
    if (editing) resetTxForm();
    else { $('#tx-amount').value = ''; $('#tx-desc').value = ''; }
    renderTransactions(); renderBudgetAlert(); renderBell(); renderPeriodOptions(); renderReports();
    toast(editing ? 'İşlem güncellendi.' : 'İşlem eklendi.');
  }

  /* =====================================================
     RAPORLAR
     ===================================================== */
  function periodKeys() {
    const set = new Set(state.data.transactions.map((t) => monthKey(t.date)));
    let k = refMonth();
    for (let i = 0; i < 6; i++) { set.add(k); k = prevMonth(k); }
    return [...set].sort().reverse();
  }

  function renderPeriodOptions() {
    const keys = periodKeys();
    if (!keys.includes(state.period)) state.period = keys[0];
    $('#period-select').innerHTML = keys
      .map((k) => `<option value="${k}" ${k === state.period ? 'selected' : ''}>${monthLabel(k)}</option>`).join('');
  }

  function trendHtml(kind, key, cur) {
    const manual = state.data.trends && state.data.trends[key];
    let pct = null;
    if (manual && manual[kind] != null) pct = manual[kind];
    else {
      const p = monthTotals(prevMonth(key));
      const prev = { gelir: p.income, gider: p.expense, kalan: p.income - p.expense }[kind];
      if (prev > 0) pct = ((cur - prev) / prev) * 100;
    }
    if (pct === null) return '<span>Önceki ay verisi yok</span>';
    const txt = Math.abs(pct).toFixed(1).replace('.', ',');
    const cls = kind === 'gider' ? 'down' : (pct >= 0 ? 'up' : 'down');
    return `<span class="${cls}">${pct >= 0 ? '+' : '-'}%${txt}</span> geçen aya göre`;
  }

  function renderReports() {
    const key = state.period;
    const { income, expense, byCat } = monthTotals(key);
    const balance = income - expense;

    $('#st-income').textContent = '₺' + fmtInt(income);
    $('#st-expense').textContent = '₺' + fmtInt(expense);
    $('#st-balance').textContent = (balance < 0 ? '-' : '') + '₺' + fmtInt(Math.abs(balance));
    $('#tr-income').innerHTML = trendHtml('gelir', key, income);
    $('#tr-expense').innerHTML = trendHtml('gider', key, expense);
    $('#tr-balance').innerHTML = trendHtml('kalan', key, balance);

    $('#chart-sub').textContent = `${monthLabel(key)} harcama dağılımınız.`;
    $('#donut-total').textContent = '₺' + fmtInt(expense);
    if (income > 0 && expense > 0) {
      const p = Math.round((expense / income) * 100);
      $('#donut-note').textContent = `Bütçenin %${p}'${possessive(p)}`;
    } else {
      $('#donut-note').textContent = '';
    }

    const cats = Object.entries(byCat).sort((a, b) => b[1] - a[1]);
    const donut = $('#donut');
    const legend = $('#legend');

    if (!cats.length) {
      donut.style.background = '#e9edf3';
      legend.innerHTML = '<li class="none">Bu dönem için harcama kaydı yok.</li>';
      return;
    }

    let acc = 0;
    const stops = cats.map(([cat, amt]) => {
      const start = acc; acc += (amt / expense) * 100;
      return `${COLORS[cat] || '#94a3b8'} ${start}% ${acc}%`;
    });
    donut.style.background = `conic-gradient(${stops.join(', ')})`;

    const shares = sharePercents(cats, expense);
    legend.innerHTML = cats.map(([cat, amt], i) => `
      <li>
        <span class="l"><i class="dot" style="background:${COLORS[cat] || '#94a3b8'}"></i>${esc(cat)}</span>
        <span class="r"><b>%${shares[i]}</b><span>₺${fmtInt(amt)}</span></span>
      </li>`).join('');
  }

  // "%57'si" için iyelik eki (ör. 57 → 'si, 60 → 'ı)
  function possessive(n) {
    const unit = { 1: 'i', 2: 'si', 3: 'ü', 4: 'ü', 5: 'i', 6: 'sı', 7: 'si', 8: 'i', 9: 'u' };
    const tens = { 10: 'u', 20: 'si', 30: 'u', 40: 'ı', 50: 'si', 60: 'ı', 70: 'i', 80: 'i', 90: 'ı', 100: 'ü' };
    return n % 10 !== 0 ? unit[n % 10] : (tens[n] || 'i');
  }

  function downloadReport() {
    const key = state.period;
    const { income, expense, byCat } = monthTotals(key);
    const rows = [['Kategori', 'Tutar (TL)', 'Oran (%)']];
    const sorted = Object.entries(byCat).sort((a, b) => b[1] - a[1]);
    const shares = sorted.length ? sharePercents(sorted, expense) : [];
    sorted.forEach(([c, a], i) => rows.push([c, a.toFixed(2).replace('.', ','), shares[i]]));
    rows.push([]);
    rows.push(['Toplam Gelir', income.toFixed(2).replace('.', ',')]);
    rows.push(['Toplam Gider', expense.toFixed(2).replace('.', ',')]);
    rows.push(['Kalan Bakiye', (income - expense).toFixed(2).replace('.', ',')]);
    const csv = '\uFEFF' + rows.map((r) => r.join(';')).join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url; a.download = `rapor-${key}.csv`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast('Rapor indirildi.');
    state.data.flags = state.data.flags || {};
    state.data.flags.reportDownloaded = true;
    saveData();
  }

  /* =====================================================
     HEDEFLER
     ===================================================== */
  function renderGoalBadges() {
    const got = state.data.badges || {};
    const earned = BADGES.filter((b) => got[b.id]);
    $('#badge-grid').innerHTML = earned.length
      ? earned.map((b) => `<div class="badge-tile">
          <span class="medal">${icon(b.icon)}${icon('sparkles', 'spark')}</span>
          <div><strong>${esc(b.name)}</strong><small>${esc(b.desc)}</small></div>
        </div>`).join('')
      : '<p class="badge-empty">Henüz rozet kazanmadınız. Hedeflerinize para ayırarak ilk rozetinizi alın.</p>';
  }

  function renderGoals() {
    renderGoalBadges();
    const goals = state.data.goals;
    const active = goals.filter((g) => g.saved < g.target).length;
    $('#goal-count').textContent = `${active} aktif hedef`;
    const grid = $('#goal-grid');
    if (!goals.length) {
      grid.innerHTML = '<div class="card goal-empty">Henüz bir hedefiniz yok. Yukarıdan ilk hedefinizi oluşturun.</div>';
      return;
    }
    grid.innerHTML = goals.map((g, i) => {
      const tone = i % 2 === 0 ? 'blue' : 'green';
      const pct = Math.min(100, Math.round((g.saved / g.target) * 100));
      return `<article class="card goal">
        <div class="goal-top">
          <span class="goal-icon ${tone}">${icon('target')}</span>
          <span class="goal-pct">%${pct}</span>
        </div>
        <h4>${esc(g.name)}${g.saved >= g.target ? `<br><span class="goal-done">${icon('check')}Tamamlandı</span>` : ''}</h4>
        <div class="bar ${tone}" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"><span style="width:${pct}%"></span></div>
        <div class="goal-amounts"><b>${fmtInt(g.saved)} TL</b><span>${fmtInt(g.target)} TL</span></div>
        ${g.saved >= g.target
          ? '<button class="btn btn-outline" type="button" disabled>Hedefe ulaşıldı</button>'
          : `<button class="btn btn-outline" data-deposit="${g.id}" type="button">Para Ayır</button>`}
      </article>`;
    }).join('');
  }

  function addGoal(e) {
    e.preventDefault();
    const name = $('#goal-name').value.trim();
    const target = parseAmount($('#goal-target').value);
    if (!name) return showError('goal-error', 'Lütfen hedefinize bir ad verin.');
    if (!(target > 0) || Math.round(target) < 1) return showError('goal-error', 'Lütfen geçerli bir hedef tutarı girin.');   // hedefler tam liradır (en az ₺1)
    showError('goal-error', '');
    state.data.goals.push({ id: uid(), name, target: Math.round(target), saved: 0 });
    saveData();
    $('#goal-name').value = ''; $('#goal-target').value = '';
    renderGoals();
    toast('Hedef oluşturuldu.');
  }

  function openDeposit(id) {
    const g = state.data.goals.find((x) => x.id === id);
    if (!g) return;
    state.depositGoalId = id;
    $('#modal-sub').textContent = `“${g.name}” hedefi için ayırmak istediğiniz tutarı girin.`;
    $('#modal-amount').value = '';
    showError('modal-error', '');
    $('#modal').hidden = false;
    setTimeout(() => $('#modal-amount').focus(), 30);
  }
  const closeModal = () => { $('#modal').hidden = true; state.depositGoalId = null; };

  function confirmDeposit() {
    const g = state.data.goals.find((x) => x.id === state.depositGoalId);
    if (!g) return closeModal();
    const amt = parseAmount($('#modal-amount').value);
    if (!(amt > 0) || Math.round(amt) < 1) return showError('modal-error', 'Lütfen geçerli bir tutar girin.');   // en az ₺1
    g.saved = Math.min(g.target, g.saved + Math.round(amt));
    saveData();
    closeModal();
    renderGoals();
    toast(g.saved >= g.target ? 'Tebrikler, hedefinize ulaştınız!' : 'Tutar hedefe eklendi.');
  }

  /* =====================================================
     PROFİL
     ===================================================== */
  function renderProfile() {
    const u = state.user, d = state.data;
    const got = d.badges || {};
    const earnedCount = BADGES.filter((b) => got[b.id]).length;

    $('#pf-avatar').textContent = initials(u.name);
    $('#pf-name').textContent = u.name;
    $('#pf-email').textContent = u.email;
    const since = $('#pf-since');
    since.hidden = !u.created;
    if (u.created) since.textContent = `Üyelik başlangıcı: ${fmtDate(u.created)}`;
    $('#pf-name-input').value = u.name;
    $('#pf-email-input').value = u.email;

    $('#pf-tx').textContent = fmtInt(d.transactions.length);
    $('#pf-active').textContent = fmtInt(d.goals.filter((g) => g.saved < g.target).length);
    $('#pf-saved').textContent = '₺' + fmtInt(totalSaved(d));
    $('#pf-bdg').textContent = `${earnedCount}/${BADGES.length}`;

    $('#pf-badge-sub').textContent = `${BADGES.length} rozetten ${earnedCount}\u2019ini kazandınız.`;
    $('#pf-badges').innerHTML = BADGES.map((b) => {
      const when = got[b.id];
      const on = !!when;
      return `<div class="pf-badge ${on ? 'earned' : 'locked'}">
        <span class="medal ${on ? '' : 'locked'}">${icon(on ? b.icon : 'lock')}${on ? icon('sparkles', 'spark') : ''}</span>
        <div>
          <strong>${esc(b.name)}</strong>
          <small>${esc(on ? b.desc : b.hint)}</small>
          <span class="when">${on ? 'Kazanıldı: ' + fmtDate(when) : 'Kilitli'}</span>
        </div>
      </div>`;
    }).join('');
  }

  function saveProfile(e) {
    e.preventDefault();
    const name = $('#pf-name-input').value.trim();
    if (name.length < 2 || name.length > 60) return showError('profile-error', 'Lütfen adınızı ve soyadınızı girin.');
    const users = store.get('cb_users', {});
    if (!users[state.user.email]) return showError('profile-error', 'Hesap bulunamadı.');
    users[state.user.email].name = name;
    store.set('cb_users', users);
    state.user.name = name;
    showError('profile-error', '');
    applyUser();
    renderProfile();
    toast('Bilgileriniz güncellendi.');
  }

  function changePassword(e) {
    e.preventDefault();
    const cur = $('#pw-current').value, n1 = $('#pw-new').value, n2 = $('#pw-new2').value;
    const users = store.get('cb_users', {});
    const u = users[state.user.email];
    if (!u || u.pass !== hash(cur)) return showError('password-error', 'Mevcut şifre hatalı.');
    if (n1.length < 6) return showError('password-error', 'Yeni şifre en az 6 karakter olmalı.');
    if (n1 !== n2) return showError('password-error', 'Yeni şifreler eşleşmiyor.');
    if (n1 === cur) return showError('password-error', 'Yeni şifre mevcut şifreden farklı olmalı.');
    u.pass = hash(n1);
    store.set('cb_users', users);
    $('#password-form').reset();
    showError('password-error', '');
    toast('Şifreniz güncellendi.');
  }

  /* =====================================================
     YARDIM
     ===================================================== */
  function renderHelp() {
    const h = HELP[state.view] || HELP.dashboard;
    $('#help-pop').innerHTML = `
      <strong>${esc(h.title)}</strong>
      <p>${esc(h.intro)}</p>
      <ol>${h.steps.map((t) => `<li>${esc(t)}</li>`).join('')}</ol>
      <p class="help-sub">İpuçları</p>
      <ul>${h.tips.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>`;
  }

  /* =====================================================
     POPOVER & TOAST
     ===================================================== */
  function closePopovers() { $('#bell-pop').hidden = true; $('#help-pop').hidden = true; }
  let toastTimer;
  function toast(msg) {
    const t = $('#toast');
    t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 2200);
  }

  /* =====================================================
     OLAYLAR
     ===================================================== */
  function bindEvents() {
    // Giriş / Kayıt geçişi
    $$('[data-switch]').forEach((b) => b.addEventListener('click', () => showAuth(b.dataset.switch)));

    $('#login-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const email = $('#login-email').value.trim().toLowerCase();
      const pass = $('#login-pass').value;
      if (!validEmail(email)) return showError('login-error', 'Lütfen geçerli bir e-posta adresi girin.');
      if (!pass) return showError('login-error', 'Lütfen şifrenizi girin.');
      const u = store.get('cb_users', {})[email];
      if (!u || u.pass !== hash(pass)) return showError('login-error', 'E-posta veya şifre hatalı.');
      $('#login-pass').value = '';
      login(email, u);
    });

    $('#register-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const name = $('#reg-name').value.trim();
      const email = $('#reg-email').value.trim().toLowerCase();
      const pass = $('#reg-pass').value;
      if (name.length < 2) return showError('register-error', 'Lütfen adınızı ve soyadınızı girin.');
      if (!validEmail(email)) return showError('register-error', 'Lütfen geçerli bir e-posta adresi girin.');
      if (pass.length < 6) return showError('register-error', 'Şifre en az 6 karakter olmalı.');
      const users = store.get('cb_users', {});
      if (users[email]) return showError('register-error', 'Bu e-posta ile zaten bir hesap var.');
      users[email] = { name, pass: hash(pass), created: todayISO() };
      store.set('cb_users', users);
      store.set(dataKey(email), SEED_FOR_NEW_USERS ? seedData() : { transactions: [], goals: [], trends: {}, badges: {}, flags: {} });
      $('#register-form').reset();
      login(email, users[email]);
    });

    // Gezinme
    $$('[data-view]').forEach((b) => b.addEventListener('click', () => switchView(b.dataset.view)));
    $('#logout-btn').addEventListener('click', logout);

    // İşlem formu
    $$('.seg-btn').forEach((b) => b.addEventListener('click', () => {
      state.txType = b.dataset.type;
      $$('.seg-btn').forEach((x) => x.classList.toggle('active', x === b));
      fillCategories();
    }));
    $('#tx-form').addEventListener('submit', addTransaction);
    $('#focus-amount').addEventListener('click', () => $('#tx-amount').focus());
    $('#see-all').addEventListener('click', () => { state.showAll = !state.showAll; renderTransactions(); });
    $('#tx-body').addEventListener('click', (e) => {
      const ed = e.target.closest('[data-edit]'); if (ed) return startEdit(ed.dataset.edit);
      const del = e.target.closest('[data-del]'); if (del) openConfirm(del.dataset.del);
    });
    $('#tx-cancel').addEventListener('click', cancelEdit);
    $('#confirm-cancel').addEventListener('click', closeConfirm);
    $('#confirm-ok').addEventListener('click', confirmDelete);
    $('#confirm-modal').addEventListener('click', (e) => { if (e.target.id === 'confirm-modal') closeConfirm(); });

    // Raporlar
    $('#period-select').addEventListener('change', (e) => { state.period = e.target.value; renderReports(); });
    $('#download-btn').addEventListener('click', downloadReport);

    // Hedefler
    $('#goal-form').addEventListener('submit', addGoal);
    $('#goal-grid').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-deposit]');
      if (btn) openDeposit(btn.dataset.deposit);
    });
    $('#modal-cancel').addEventListener('click', closeModal);
    $('#modal-ok').addEventListener('click', confirmDeposit);
    $('#modal').addEventListener('click', (e) => { if (e.target.id === 'modal') closeModal(); });
    $('#modal-amount').addEventListener('keydown', (e) => { if (e.key === 'Enter') confirmDeposit(); });

    // Profil
    $('#profile-form').addEventListener('submit', saveProfile);
    $('#password-form').addEventListener('submit', changePassword);
    $$('[data-go]').forEach((b) => b.addEventListener('click', () => {
      if (b.dataset.go === 'badges') $('#pf-badges').scrollIntoView({ behavior: 'smooth', block: 'center' });
      else switchView(b.dataset.go);
    }));

    // Bildirim & yardım
    $('#bell-btn').addEventListener('click', (e) => {
      e.stopPropagation();
      const open = $('#bell-pop').hidden;
      closePopovers(); $('#bell-pop').hidden = !open;
    });
    $('#help-btn').addEventListener('click', (e) => {
      e.stopPropagation();
      const open = $('#help-pop').hidden;
      closePopovers();
      if (open) { renderHelp(); $('#help-pop').hidden = false; }
    });
    document.addEventListener('click', (e) => { if (!e.target.closest('.popover')) closePopovers(); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { closePopovers(); if (!$('#modal').hidden) closeModal(); if (!$('#confirm-modal').hidden) closeConfirm(); }
    });
  }

  /* =====================================================
     BAŞLAT
     ===================================================== */
  function init() {
    hydrateIcons();
    ensureDemoUser();
    bindEvents();
    const session = store.get('cb_session', null);
    const users = store.get('cb_users', {});
    if (session && users[session]) login(session);
    else showAuth('login');
  }

  init();
})();
