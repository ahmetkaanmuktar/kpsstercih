(function () {
  const DB_ONLISANS = window.KPSS_DB;
  const DB_ORTA = window.KPSS_DB_ORTA;
  if (!DB_ONLISANS) {
    alert("Veritabanı (data.js) yüklenemedi!");
    return;
  }

  const TR_CHAR_MAP = {
    "İ": "i", "I": "i", "ı": "i", "Ğ": "g", "ğ": "g",
    "Ü": "u", "ü": "u", "Ş": "s", "ş": "s",
    "Ö": "o", "ö": "o", "Ç": "c", "ç": "c",
    "Â": "a", "â": "a", "Î": "i", "î": "i", "Û": "u", "û": "u"
  };

  function normTr(str) {
    if (!str) return "";
    let out = "";
    for (let i = 0; i < str.length; i++) {
      const ch = str[i];
      out += TR_CHAR_MAP[ch] !== undefined ? TR_CHAR_MAP[ch] : ch.toLowerCase();
    }
    return out.replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ").trim();
  }

  function trTitle(str) {
    if (!str) return "";
    const lowMap = { "İ": "i", "I": "ı", "Ğ": "ğ", "Ü": "ü", "Ş": "ş", "Ö": "ö", "Ç": "ç" };
    const upMap = { "i": "İ", "ı": "I", "ğ": "Ğ", "ü": "Ü", "ş": "Ş", "ö": "Ö", "ç": "Ç" };
    let s = "";
    for (const ch of str) s += lowMap[ch] || ch.toLowerCase();
    return s.trim().split(/\s+/).map(w => (upMap[w[0]] || w[0].toUpperCase()) + w.slice(1)).join(" ");
  }

  function diceSim(a, b) {
    if (a === b) return 1;
    if (a.length < 2 || b.length < 2) return 0;
    const bg = new Map();
    for (let i = 0; i < a.length - 1; i++) {
      const sub = a.slice(i, i + 2);
      bg.set(sub, (bg.get(sub) || 0) + 1);
    }
    let inter = 0;
    for (let i = 0; i < b.length - 1; i++) {
      const sub = b.slice(i, i + 2);
      const cnt = bg.get(sub) || 0;
      if (cnt > 0) {
        bg.set(sub, cnt - 1);
        inter++;
      }
    }
    return (2.0 * inter) / (a.length + b.length - 2);
  }

  // 7 Coğrafi Bölge Haritası
  const CITY_REGION = {
    "İSTANBUL":"Marmara","BURSA":"Marmara","KOCAELİ":"Marmara","BALIKESİR":"Marmara","TEKİRDAĞ":"Marmara","SAKARYA":"Marmara","ÇANAKKALE":"Marmara","EDİRNE":"Marmara","KIRKLARELİ":"Marmara","YALOVA":"Marmara","BİLECİK":"Marmara",
    "İZMİR":"Ege","MANİSA":"Ege","AYDIN":"Ege","DENİZLİ":"Ege","MUĞLA":"Ege","AFYONKARAHİSAR":"Ege","KÜTAHYA":"Ege","UŞAK":"Ege",
    "ANTALYA":"Akdeniz","ADANA":"Akdeniz","MERSİN":"Akdeniz","HATAY":"Akdeniz","KAHRAMANMARAŞ":"Akdeniz","OSMANİYE":"Akdeniz","ISPARTA":"Akdeniz","BURDUR":"Akdeniz",
    "ANKARA":"İç Anadolu","KONYA":"İç Anadolu","KAYSERİ":"İç Anadolu","ESKİŞEHİR":"İç Anadolu","SİVAS":"İç Anadolu","KIRIKKALE":"İç Anadolu","AKSARAY":"İç Anadolu","KARAMAN":"İç Anadolu","KIRŞEHİR":"İç Anadolu","NİĞDE":"İç Anadolu","NEVŞEHİR":"İç Anadolu","YOZGAT":"İç Anadolu","ÇANKIRI":"İç Anadolu",
    "SAMSUN":"Karadeniz","TRABZON":"Karadeniz","ORDU":"Karadeniz","ZONGULDAK":"Karadeniz","TOKAT":"Karadeniz","ÇORUM":"Karadeniz","GİRESUN":"Karadeniz","DÜZCE":"Karadeniz","KASTAMONU":"Karadeniz","RİZE":"Karadeniz","AMASYA":"Karadeniz","BOLU":"Karadeniz","KARABÜK":"Karadeniz","SİNOP":"Karadeniz","BARTIN":"Karadeniz","ARTVİN":"Karadeniz","GÜMÜŞHANE":"Karadeniz","BAYBURT":"Karadeniz",
    "ERZURUM":"Doğu Anadolu","MALATYA":"Doğu Anadolu","VAN":"Doğu Anadolu","ELAZIĞ":"Doğu Anadolu","AĞRI":"Doğu Anadolu","MUŞ":"Doğu Anadolu","BİTLİS":"Doğu Anadolu","KARS":"Doğu Anadolu","BİNGÖL":"Doğu Anadolu","ERZİNCAN":"Doğu Anadolu","IĞDIR":"Doğu Anadolu","HAKKARİ":"Doğu Anadolu","ARDAHAN":"Doğu Anadolu","TUNCELİ":"Doğu Anadolu",
    "GAZİANTEP":"Güneydoğu Anadolu","ŞANLIURFA":"Güneydoğu Anadolu","DİYARBAKIR":"Güneydoğu Anadolu","MARDİN":"Güneydoğu Anadolu","BATMAN":"Güneydoğu Anadolu","ŞIRNAK":"Güneydoğu Anadolu","ADIYAMAN":"Güneydoğu Anadolu","SİİRT":"Güneydoğu Anadolu","KİLİS":"Güneydoğu Anadolu"
  };

  const BIG_CITIES = new Set(["ANKARA","İSTANBUL","İZMİR","ANTALYA","BURSA","ESKİŞEHİR","KOCAELİ","ADANA","MERSİN","KONYA","KAYSERİ","SAMSUN","GAZİANTEP"]);
  const REMOTE_CITIES = new Set(["ŞIRNAK","HAKKARİ","AĞRI","ARDAHAN","IĞDIR","KARS","MUŞ","SİİRT","BİTLİS","VAN","TUNCELİ","BİNGÖL","BAYBURT","GÜMÜŞHANE","ARTVİN","ERZİNCAN"]);
  const COMPUTER_PROGS = new Set(["1118","1119","1120","1121","1122","1123","1124","1352","1353","1369","1449","1451","1459","1460","1464","1466","1467","1468","1469","1470","1505","1512","1521","1524","1525","1544","1545","4217","4218","4219","4221","4223","4224","4291","4321","4366","4399","5310","8501","8504","8506","8507","8508","9075","9104","9214","9306","9392","9457","9473","9583"]);
  const BROAD_EDU = new Set(["3163","3173","3179","3003","3005","3017","3047","3175","3181","3185","3389"]);
  const HIGH_VOL_EDU = new Set(["3318","3319"]);

  const PRESETS_BY_LEVEL = {
    onlisans: [
      ["1121", "Bilgisayar Prog."],
      ["8567", "Tapu Kadastro"],
      ["1188", "Harita Kadastro"],
      ["1249", "Muhasebe"],
      ["1130", "Büro Yönetimi"],
      ["1102", "Adalet"],
      ["9082", "Paramedik"],
      ["1152", "Elektrik"],
      ["1232", "Makine"]
    ],
    orta: [
      ["9008-0", "Anadolu/Düz/Açık Lise (2001)"],
      ["6006-2", "Bilişim Tek."],
      ["6013-3", "Elektrik-Elektronik"],
      ["6033-1", "Makine Tek."],
      ["6052-1", "Tesisat / İklimlendirme"],
      ["6045-1", "Raylı Sistemler"],
      ["6023-2", "Hasta ve Yaşlı Hiz."],
      ["6046-1", "Hemşirelik"],
      ["6058-1", "Yiyecek İçecek"],
      ["6026-0", "İmam Hatip (2049)"]
    ]
  };

  function buildEngineIndex(rawDb, levelKey) {
    if (!rawDb) return null;
    const anyEdu = (rawDb.meta && rawDb.meta.any_edu) || (levelKey === "orta" ? "2001" : "3001");
    const scoreType = (rawDb.meta && rawDb.meta.score_type) || (levelKey === "orta" ? "KPSSP94" : "KPSSP93");
    const pNorm = {};
    const pToEdu = {};
    Object.keys(rawDb.programs).forEach(pc => {
      pNorm[pc] = normTr(pc + " " + rawDb.programs[pc]);
      pToEdu[pc] = new Set([anyEdu]);
    });
    Object.values(rawDb.edu_quals).forEach(eq => {
      eq.programs.forEach(pc => {
        if (!pToEdu[pc]) pToEdu[pc] = new Set([anyEdu]);
        pToEdu[pc].add(eq.code);
      });
    });
    const eqTotals = {};
    const pById = {};
    rawDb.positions.forEach(p => {
      pById[p.id] = p;
      p.edu.forEach(e => {
        eqTotals[e] = (eqTotals[e] || 0) + p.quota;
      });
    });

    // Build Alan -> Dal tree for Ortaöğretim 2-step selector
    let alanList = [];
    let alanMap = {};
    if (levelKey === "orta") {
      Object.entries(rawDb.programs).forEach(([fullCode, fullName]) => {
        const dash = fullCode.indexOf("-");
        const alanCode = dash > 0 ? fullCode.slice(0, dash) : fullCode;
        const dalCode = dash > 0 ? fullCode.slice(dash + 1) : "0";
        const parts = fullName.split(" › ");
        const alanName = parts[0].trim();
        const dalName = parts.length > 1 ? parts.slice(1).join(" › ").trim() : "Dalı Yok / Genel Alan Mezuniyeti";
        if (!alanMap[alanCode]) {
          alanMap[alanCode] = { code: alanCode, name: alanName, dals: [], eduSet: new Set() };
        }
        alanMap[alanCode].dals.push({ fullCode, dalCode, dalName, fullName });
        if (pToEdu[fullCode]) {
          pToEdu[fullCode].forEach(ec => {
            if (ec !== anyEdu) alanMap[alanCode].eduSet.add(ec);
          });
        }
      });
      Object.values(alanMap).forEach(al => {
        let qSum = 0;
        al.eduSet.forEach(ec => { qSum += (eqTotals[ec] || 0); });
        al.activeQuota = qSum;
        al.dals.sort((a, b) => {
          const na = parseInt(a.dalCode, 10);
          const nb = parseInt(b.dalCode, 10);
          if (!isNaN(na) && !isNaN(nb)) return na - nb;
          return a.dalName.localeCompare(b.dalName, "tr");
        });
      });
      alanList = Object.values(alanMap).sort((a, b) => {
        if (a.code === "9008") return -1;
        if (b.code === "9008") return 1;
        return a.name.localeCompare(b.name, "tr");
      });
    }

    return {
      levelKey,
      db: rawDb,
      anyEdu,
      scoreType,
      progNorm: pNorm,
      progToEdu: pToEdu,
      eduQuotaTotals: eqTotals,
      posById: pById,
      alanList,
      alanMap
    };
  }

  const ENGINES = {
    onlisans: buildEngineIndex(DB_ONLISANS, "onlisans"),
    orta: buildEngineIndex(DB_ORTA, "orta")
  };

  // Persistent State (Preserves v3 Ön Lisans fields + adds isolated Ortaöğretim profile & basket)
  const STORAGE_KEY = "kpss_2026_2_universal_v3";
  let state = {
    active_level: "onlisans",
    full_name: "",
    wp_phone: "",
    // Ön Lisans (Tablo-2)
    programs: ["1121"],
    score: 76.98,
    basket: [],
    compare: [],
    // Ortaöğretim (Tablo-1)
    orta_programs: ["9008-0"],
    orta_imam_hatip: false,
    orta_score: 77.0,
    orta_basket: [],
    orta_compare: [],
    // Shared candidate attributes
    gender: "E",
    birth_year: 2004,
    licenses: ["B"],
    license_5yr: false,
    ogg: "none",
    cert_6225: true,
    cert_6205: false,
    cert_kalorifer: false,
    isg: "none",
    yds_en: "none",
    is_4b: false,
    is_kit_recent: false,
    ui_theme: "light"
  };

  function isOrta() {
    return state.active_level === "orta" && !!ENGINES.orta;
  }
  function curEng() {
    return isOrta() ? ENGINES.orta : ENGINES.onlisans;
  }
  function curProgs() {
    return isOrta() ? state.orta_programs : state.programs;
  }
  function setCurProgs(arr) {
    if (isOrta()) state.orta_programs = arr;
    else state.programs = arr;
  }
  function curScore() {
    return isOrta() ? state.orta_score : state.score;
  }
  function setCurScore(val) {
    if (isOrta()) state.orta_score = val;
    else state.score = val;
  }
  function curBasket() {
    return isOrta() ? state.orta_basket : state.basket;
  }
  function setCurBasket(arr) {
    if (isOrta()) state.orta_basket = arr;
    else state.basket = arr;
  }
  function curCompare() {
    return isOrta() ? state.orta_compare : state.compare;
  }
  function setCurCompare(arr) {
    if (isOrta()) state.orta_compare = arr;
    else state.compare = arr;
  }

  function isComputerProg(code) {
    return COMPUTER_PROGS.has(code) || code.startsWith("6006-") || code.startsWith("6102-");
  }

  function loadState() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY) || localStorage.getItem("kpss_2026_2_universal_v2");
      if (saved) {
        const parsed = JSON.parse(saved);
        state = Object.assign({}, state, parsed);
        if (!Array.isArray(state.compare)) state.compare = [];
        if (!Array.isArray(state.orta_programs) || state.orta_programs.length === 0) state.orta_programs = ["9008-0"];
        if (!Array.isArray(state.orta_basket)) state.orta_basket = [];
        if (!Array.isArray(state.orta_compare)) state.orta_compare = [];
        if (state.active_level !== "orta") state.active_level = "onlisans";
        if (state.ui_theme !== "dark") state.ui_theme = "light";
      }
    } catch (e) {}

    const sp = new URLSearchParams(window.location.search);
    if (sp.get("lvl") === "orta" && ENGINES.orta) state.active_level = "orta";
    else if (sp.get("lvl") === "onlisans") state.active_level = "onlisans";

    const eng = curEng();
    if (sp.has("n")) state.full_name = sp.get("n");
    if (sp.has("p")) {
      const ps = sp.get("p").split(",").filter(x => eng.db.programs[x]);
      if (ps.length) setCurProgs(ps.slice(0, 3));
    }
    if (sp.has("ih")) state.orta_imam_hatip = sp.get("ih") === "1";
    if (sp.has("g")) state.gender = sp.get("g");
    if (sp.has("y")) state.birth_year = parseInt(sp.get("y"), 10) || 2002;
    if (sp.has("s")) setCurScore(parseFloat(sp.get("s")) || 77.0);
    if (sp.has("b")) {
      const bs = sp.get("b").split(",").filter(x => eng.posById[x]);
      if (bs.length) setCurBasket(bs.slice(0, 30));
    }
  }

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (e) {}
    syncTelegramMainButton();
    renderFloatingBar();
  }

  function searchPrograms(query, limit = 18) {
    const eng = curEng();
    const DB = eng.db;
    const q = normTr(query);
    const entries = Object.entries(DB.programs);
    if (!q) {
      if (isOrta() && DB.programs["9008-0"]) {
        const rest = entries.filter(x => x[0] !== "9008-0").sort((a, b) => a[1].localeCompare(b[1], "tr")).slice(0, limit - 1);
        return [["9008-0", DB.programs["9008-0"] + " (Anadolu / Fen / Düz / Açık Lise)"], ...rest];
      }
      return entries.sort((a, b) => a[1].localeCompare(b[1], "tr")).slice(0, limit);
    }
    const rawTrim = query.trim();
    if (DB.programs[rawTrim]) {
      return [[rawTrim, DB.programs[rawTrim]]];
    }
    if (isOrta() && DB.programs[rawTrim + "-0"]) {
      return entries.filter(([c]) => c.startsWith(rawTrim + "-")).slice(0, limit);
    }
    const tokens = q.split(" ");
    const scored = [];
    for (const [code, name] of entries) {
      const nt = eng.progNorm[code];
      let activeQ = 0;
      if (eng.progToEdu[code]) {
        eng.progToEdu[code].forEach(ec => { if (ec !== eng.anyEdu) activeQ += (eng.eduQuotaTotals[ec] || 0); });
      }
      const popBoost = Math.min(8, activeQ * 0.4);
      if (nt === q || code === q) {
        scored.push([100 + popBoost, code, name]);
      } else if (tokens.every(t => nt.includes(t))) {
        const firstSpace = nt.indexOf(" ");
        const afterCode = firstSpace > 0 ? nt.slice(firstSpace + 1) : nt;
        const bonus = afterCode.startsWith(tokens[0]) ? 20 : 0;
        scored.push([80 + bonus + popBoost - name.length * 0.18, code, name]);
      } else {
        const words = nt.split(" ");
        let sum = 0;
        for (const t of tokens) {
          let best = 0;
          for (const w of words) {
            const sim = diceSim(t, w);
            if (sim > best) best = sim;
          }
          sum += best;
        }
        const avg = sum / tokens.length;
        if (avg >= 0.62) scored.push([avg * 60 + popBoost - name.length * 0.12, code, name]);
      }
    }
    scored.sort((a, b) => b[0] - a[0] || a[2].localeCompare(b[2], "tr"));
    return scored.slice(0, limit).map(x => [x[1], x[2]]);
  }

  function allowedEduCodes(progs) {
    const eng = curEng();
    const s = new Set();
    for (const pc of progs) {
      if (pc === "9006") {
        s.add(eng.anyEdu);
      } else if (eng.progToEdu[pc]) {
        eng.progToEdu[pc].forEach(c => s.add(c));
      }
      if (isOrta() && (pc.startsWith("6026-") || pc.startsWith("6326-") || pc.startsWith("6327-") || pc.startsWith("6328-"))) {
        s.add("2049");
      }
    }
    if (isOrta() && state.orta_imam_hatip) {
      s.add(eng.anyEdu);
      s.add("2049");
    }
    return s;
  }

  function hasLicenseFor(reqCode, userLicenses) {
    const sq = curEng().db.special_quals[reqCode];
    const acc = (sq && sq.meta && sq.meta.accepted) || [];
    const ul = new Set(userLicenses);
    if (acc.includes("CE+D") && ul.has("CE") && ul.has("D")) return true;
    return acc.some(a => ul.has(a));
  }

  function detectDestekDuties(pos) {
    const edu = new Set(pos.edu || []);
    const spec = new Set(pos.spec || []);
    const dutyBadges = [];
    const dutyWarns = [];
    const isDestek = spec.has("7348") || pos.title === "DESTEK PERSONELİ";

    if (spec.has("6262")) {
      dutyBadges.push("🧹 Temizlik Görevi");
      dutyWarns.push("6262 (Temizlik Hizmetleri): Ek bir sertifika istenmez; kurumda temizlik görevlisi olarak çalıştırılır.");
    }
    if (isDestek) {
      if (["6506", "6510", "6514", "6516", "6517"].some(c => spec.has(c))) {
        dutyBadges.push("🚗 Şoförlük");
      }
      if (edu.has("2055") && edu.has("2117")) {
        dutyBadges.push("🍽️ Garsonluk");
      } else if (edu.has("2117") || edu.has("3222") || spec.has("6205")) {
        dutyBadges.push("🍳 Aşçılık");
      }
      if (edu.has("2009")) {
        dutyBadges.push("🌿 Bahçıvanlık");
      }
      if (edu.has("2043")) {
        dutyBadges.push("🏥 Hastabakıcılık");
        dutyWarns.push("7348 + 2043: Üniversite hastanesinde hastabakıcılık (hasta taşıma ve öz bakım destek) görevi yürütülür.");
      }
      if (edu.has("2049")) {
        dutyBadges.push("⚰️ Gassallık");
        dutyWarns.push("7348 + 2049: Hastanede cenaze yıkama ve kefenleme (gassallık) görevi yürütülür.");
      }
      if (edu.has("2111") || edu.has("3233") || spec.has("6251") || spec.has("6297")) {
        dutyBadges.push("🔥 Kalorifercilik");
      }
    }
    return { dutyBadges, dutyWarns };
  }

  function estimateChance(pos, score) {
    const eng = curEng();
    const anyEdu = eng.anyEdu;
    const edu = pos.edu;
    const spec = new Set(pos.spec);
    let base;

    if (eng.levelKey === "orta") {
      if (edu.includes(anyEdu)) {
        if (pos.title === "DESTEK PERSONELİ" || pos.title === "HİZMETLİ" || pos.title === "GARSON") base = 79.0;
        else if (pos.title === "ŞOFÖR") base = 76.5;
        else base = 81.0;
      } else {
        let totQ = 0;
        edu.forEach(e => { totQ += (eng.eduQuotaTotals[e] || 1); });
        base = totQ >= 30 ? 77.5 : (totQ >= 10 ? 79.0 : 80.5);
      }
    } else if (edu.includes(anyEdu)) {
      if (spec.has("6551")) base = 73.8;
      else if (["6510","6514","6516","6517"].some(c => spec.has(c))) base = 72.8;
      else if (pos.title === "HİZMETLİ" || pos.title === "DESTEK PERSONELİ") base = 78.2;
      else base = 84.5;
    } else if (edu.some(e => HIGH_VOL_EDU.has(e))) {
      base = 76.2;
    } else if (edu.some(e => BROAD_EDU.has(e))) {
      base = 82.0;
    } else {
      let totQ = 0;
      edu.forEach(e => { totQ += (eng.eduQuotaTotals[e] || 1); });
      base = totQ >= 30 ? 78.0 : (totQ >= 10 ? 80.2 : 82.0);
    }

    if (pos.type === "MEMUR") base += (pos.sclass === "YH" ? 1.2 : 2.8);
    else if (pos.type === "KİT SÖZLEŞMELİ PERSONEL") base += 1.6;

    if (BIG_CITIES.has(pos.city)) base += 2.0;
    else if (REMOTE_CITIES.has(pos.city)) base -= 2.4;

    if (pos.quota >= 10) base -= 2.2;
    else if (pos.quota >= 5) base -= 1.4;
    else if (pos.quota >= 2) base -= 0.6;
    if (eng.levelKey === "orta" && pos.quota >= 20) base -= 1.5;

    if (spec.has("7376")) base -= 3.0;
    if (spec.has("6516") && spec.has("6510")) base -= 3.5;
    if (spec.has("7300") || spec.has("7248")) base -= 0.6;
    if (spec.has("7257")) base -= 0.5;
    if (spec.has("1103")) base += 0.6;

    const estMin = Math.max(64.0, base - 1.8).toFixed(1);
    const estMax = Math.min(95.0, base + 2.2).toFixed(1);
    const diff = score - base;
    let tier, label, rank;
    if (diff >= 2.2) { tier = "yuksek"; label = "Yüksek"; rank = 4; }
    else if (diff >= -0.8) { tier = "orta"; label = "Orta"; rank = 3; }
    else if (diff >= -3.8) { tier = "dusuk"; label = "Düşük"; rank = 2; }
    else { tier = "cokdusuk"; label = "Çok Düşük"; rank = 1; }

    let des = 0;
    if (pos.type === "MEMUR") des += (pos.sclass !== "YH" ? 30 : 14);
    else if (pos.type === "KİT SÖZLEŞMELİ PERSONEL") des += 22;
    else des += 15;
    if (!edu.includes(anyEdu)) des += 18;
    if (pos.title === "DESTEK PERSONELİ" || pos.title === "HİZMETLİ") des -= 12;
    if (BIG_CITIES.has(pos.city)) des += 5;
    else if (REMOTE_CITIES.has(pos.city)) des -= 3;
    des += base * 0.4;

    return { tier, label, rank, estBand: `${estMin}–${estMax}`, estMid: base, desirability: des };
  }

  function evaluatePosition(pos) {
    const eng = curEng();
    const DB = eng.db;
    const progs = curProgs();
    const allowedEdu = allowedEduCodes(progs);
    const hasAnySelection = progs.length > 0 || (isOrta() && state.orta_imam_hatip);

    if (pos.edu.length > 0 && hasAnySelection) {
      if (!pos.edu.some(e => allowedEdu.has(e))) {
        return { status: "ineligible", reason: "diploma" };
      }
    }
    const by = parseInt(state.birth_year, 10) || 2002;
    if (by <= 1961) return { status: "ineligible", reason: "age_65" };

    const has6225 = state.cert_6225 || progs.some(p => isComputerProg(p));
    const has6205 = state.cert_6205 || allowedEdu.has("3222") || allowedEdu.has("2117");
    const hasKal = state.cert_kalorifer || allowedEdu.has("3233") || allowedEdu.has("2111");

    const missingDocs = [];
    const warnings = [];
    const badges = [];
    let stayYears = 0;

    for (const sc of pos.spec) {
      const sq = DB.special_quals[sc] || { code: sc, name: sc, category: "condition", meta: {} };
      const cat = sq.category;
      const meta = sq.meta || {};

      if (cat === "gender") {
        if (state.gender && state.gender !== meta.gender) {
          return { status: "ineligible", reason: "gender" };
        }
        badges.push(meta.gender === "E" ? "Erkek" : "Kadın");
      } else if (cat === "age_max30") {
        if (by < 1996) return { status: "ineligible", reason: "age_30" };
        if (by === 1996) warnings.push(`${sc}: 17 Aralık 1996 ve sonrası doğum şartı (30 yaş sınırı).`);
        badges.push("30 Yaş Sınırı");
      } else if (cat === "age_ogg_armed") {
        if (by > 2005) return { status: "ineligible", reason: "age_21" };
        if (by === 2005) warnings.push("7304: 24 Aralık 2005 ve öncesi doğmuş olmak gerekir (21 yaş silahlı ÖGG şartı).");
        if (state.ogg !== "armed") {
          missingDocs.push({ code: "7304", label: "Silahlı Özel Güvenlik Kimlik Kartı (7304)", fast: false });
        }
        badges.push("Silahlı ÖGG");
      } else if (cat === "license") {
        if (!hasLicenseFor(sc, state.licenses)) {
          missingDocs.push({ code: sc, label: `${meta.req} Sınıfı Ehliyet (${sc})`, fast: false });
        } else {
          badges.push(`${meta.req} Ehliyet`);
        }
      } else if (cat === "license_exp") {
        if (!state.license_5yr) {
          missingDocs.push({ code: sc, label: "En Az 5 Yıllık Ehliyet (6519)", fast: false });
        }
      } else if (cat === "cert") {
        const ck = meta.cert_key;
        if (ck === "ogg") {
          if (state.ogg !== "unarmed" && state.ogg !== "armed") {
            missingDocs.push({ code: "6551", label: "Özel Güvenlik Kimlik Kartı (6551)", fast: false });
          }
        } else if (ck === "bilgisayar_6225") {
          if (!has6225) {
            missingDocs.push({ code: "6225", label: "Bilgisayar İşletmenliği Sertifikası / Okul Bilgisayar Dersi (6225)", fast: true });
          }
        } else if (ck === "ascilik_6205") {
          if (!has6205) {
            missingDocs.push({ code: "6205", label: "MEB Aşçılık Sertifikası (6205)", fast: false });
          }
        } else if (ck === "kalorifer") {
          if (!hasKal) {
            missingDocs.push({ code: sc, label: `Kalorifer/Doğalgaz Ateşçiliği Belgesi (${sc})`, fast: false });
          }
        } else {
          missingDocs.push({ code: sc, label: `${sq.name} (${sc})`, fast: false });
        }
      } else if (cat === "isg") {
        const rk = { none: 0, C: 1, B: 2, A: 3 };
        if ((rk[state.isg] || 0) < (rk[meta.level] || 1)) {
          missingDocs.push({ code: sc, label: `${meta.level} Sınıfı İSG Belgesi (${sc})`, fast: false });
        }
      } else if (cat === "yds") {
        const ord = { none: 0, E: 1, D: 2, C: 3, B: 4, A: 5 };
        if ((meta.lang || "").includes("İngilizce")) {
          if ((ord[state.yds_en] || 0) < (ord[meta.level] || 1)) {
            missingDocs.push({ code: sc, label: `YDS ${meta.level} İngilizce (${sc})`, fast: false });
          }
        } else {
          missingDocs.push({ code: sc, label: `YDS ${meta.level} ${meta.lang} (${sc})`, fast: false });
        }
      }

      if (meta.stay_years) {
        stayYears = Math.max(stayYears, meta.stay_years);
        badges.push(`${meta.stay_years} Yıl Tayin Yok`);
        warnings.push(`${sc}: Atandığın yerde en az ${meta.stay_years} yıl görev yapmadan isteğe bağlı tayin isteyemezsin.`);
      }
      if (meta.shift && !badges.includes("Vardiya")) badges.push("Vardiya");
      if (meta.travel_field) badges.push("Seyahat/Arazi");
      if (meta.heavy_hazard) badges.push("Ağır/Tehlikeli");
      if (meta.min_height_cm) {
        badges.push(`Boy ≥ ${meta.min_height_cm}cm`);
        warnings.push(`${sc}: En az 1,70 m boy ve Sağlık Kurulu Raporu zorunludur.`);
      }
      if (sc === "7348") {
        warnings.push("7348 (Destek Personeli): Kurumun Başvurma Özel Şartları bölümündeki görev tanımına (temizlik, şoförlük, garsonluk, aşçılık, bahçıvanlık, gassallık, hastabakıcılık, kalorifer) dikkat edin.");
      }
    }

    const { dutyBadges, dutyWarns } = detectDestekDuties(pos);
    warnings.push(...dutyWarns);

    if (pos.type === "KİT SÖZLEŞMELİ PERSONEL") {
      badges.push("KİT");
      if (state.is_kit_recent) {
        warnings.push("KİT 3 YIL ENGELİ: 1/1/2024 sonrası KİT pozisyonuna yerleştiysen 3 yıl dolmadan ataman yapılmaz!");
      }
    } else if (pos.type === "SÖZLEŞMELİ PERSONEL" && state.is_4b) {
      warnings.push("4/B ENGELİ: Halen 4/B sözleşmeliysen aynı ünvanlı sözleşmeli pozisyona ataman yapılmaz!");
    }

    const chance = estimateChance(pos, parseFloat(curScore()) || 77.0);
    if (missingDocs.length > 0) {
      const seen = new Set();
      const uniq = missingDocs.filter(d => {
        if (seen.has(d.code)) return false;
        seen.add(d.code);
        return true;
      });
      return { status: "unlockable", missingDocs: uniq, warnings, badges, dutyBadges, chance, stayYears };
    }
    return { status: "eligible", missingDocs: [], warnings, badges, dutyBadges, chance, stayYears };
  }

  // Level Switcher (Ön Lisans <-> Ortaöğretim)
  window.switchLevel = function (lvl) {
    if (lvl === "orta" && !ENGINES.orta) {
      showToast("Ortaöğretim veritabanı (data_orta.js) yüklenemedi!");
      return;
    }
    state.active_level = lvl === "orta" ? "orta" : "onlisans";
    copiedSteps.clear();
    nextStepIdx = 0;
    document.getElementById("fltQuery").value = "";
    const mobQ = document.getElementById("fltQueryMob");
    if (mobQ) mobQ.value = "";
    document.getElementById("fltCity").value = "";
    document.getElementById("expQuery").value = "";
    saveState();
    syncLevelUI();
    initExploreTab();
    syncProfileControls();
    renderAll();
    showToast(isOrta() ? "🏫 Ortaöğretim / Lise (KPSSP94 · Tablo-1) moduna geçildi" : "🎓 Ön Lisans (KPSSP93 · Tablo-2) moduna geçildi");
  };

  function initOrtaAlanDalDropdowns() {
    if (!ENGINES.orta) return;
    const selAlan = document.getElementById("selOrtaAlan");
    if (!selAlan) return;
    selAlan.innerHTML = ENGINES.orta.alanList.map(al => {
      if (al.code === "9008") {
        return `<option value="9008">9008 — ALANI YOK (Anadolu / Fen / Düz / Açık Lise)</option>`;
      }
      const qBadge = al.activeQuota > 0 ? ` (${al.activeQuota} alan kont.)` : "";
      return `<option value="${al.code}">${al.code} — ${al.name}${qBadge}</option>`;
    }).join("");
    populateOrtaDalSelect(selAlan.value);
  }

  function populateOrtaDalSelect(alanCode, selectedFullCode) {
    if (!ENGINES.orta) return;
    const selDal = document.getElementById("selOrtaDal");
    if (!selDal) return;
    const al = ENGINES.orta.alanMap[alanCode];
    if (!al) {
      selDal.innerHTML = "";
      return;
    }
    selDal.innerHTML = al.dals.map(d => {
      const lbl = d.dalCode === "0" ? `Dalı Yok / Genel (${al.name})` : `Dal ${d.dalCode} — ${d.dalName}`;
      return `<option value="${d.fullCode}">${lbl}</option>`;
    }).join("");
    if (selectedFullCode && al.dals.some(d => d.fullCode === selectedFullCode)) {
      selDal.value = selectedFullCode;
    }
  }

  window.applyOrtaAlanDalSelect = function () {
    if (!isOrta()) return;
    const selDal = document.getElementById("selOrtaDal");
    if (!selDal || !selDal.value) return;
    const code = selDal.value;
    state.orta_programs = [code];
    if (isComputerProg(code)) state.cert_6225 = true;
    saveState();
    syncProfileControls();
    renderAll();
    showToast(`${curEng().db.programs[code] || code} seçildi`);
  };

  function syncLevelUI() {
    const orta = isOrta();
    const eng = curEng();

    document.getElementById("lvlBtnOnlisans")?.classList.toggle("active", !orta);
    document.getElementById("lvlBtnOrta")?.classList.toggle("active", orta);

    const badge = document.getElementById("brandLevelBadge");
    if (badge) badge.textContent = orta ? "Ortaöğretim · Tablo-1" : "Ön Lisans · Tablo-2";

    const sub = document.getElementById("brandSubText");
    if (sub) {
      sub.textContent = orta
        ? "126 Alan / 671 Dal · 184 Kadro · 568 Kontenjan · Resmi Tablo-1 Doğrulamalı"
        : "873 Bölüm · 656 Kadro · 1.030 Kontenjan · Resmi Tablo-2 Doğrulamalı";
    }

    const heroT = document.getElementById("heroTitle");
    if (heroT) {
      heroT.textContent = orta
        ? "🏫 Lise Alan ve Dalını Seç, Sıfır Riskle Ortaöğretim Tercihini Oluştur"
        : "🎓 Bölümünü Seç, Sıfır Riskle Ön Lisans Tercih Listeni Oluştur";
    }
    const heroD = document.getElementById("heroDesc");
    if (heroD) {
      heroD.textContent = orta
        ? "e-Okul Alan + Dal kodları, İmam Hatip (2049), Destek Personeli görev tanımları (temizlik, şoförlük, gassallık, hastabakıcılık) ve KPSSP94 kuralları otomatik denetlenir."
        : "Ehliyet eşdeğerlikleri, 6225 ders muafiyeti, yaş/cinsiyet sınırları ve KPSSP93 B grubu puan yanma kuralları otomatik denetlenir.";
    }

    const alertOrta = document.getElementById("ortaDegreeAlert");
    if (alertOrta) alertOrta.style.display = orta ? "block" : "none";

    const alanBox = document.getElementById("ortaAlanDalBox");
    if (alanBox) alanBox.style.display = orta ? "block" : "none";

    const lblProg = document.getElementById("lblProgField");
    if (lblProg) {
      lblProg.textContent = orta
        ? "Mezun Olduğun Lise Alanı & Dalı (126 Alan · 671 Dal)"
        : "Mezun Olduğun Ön Lisans Bölümü (873 Bölüm)";
    }

    const pSearch = document.getElementById("progSearch");
    if (pSearch) {
      pSearch.placeholder = orta
        ? "Alan veya dal ara (ör: Alansız, Bilişim, Hemşirelik, 6006, 9008)..."
        : "Bölüm adı veya kodu yaz (ör: Bilgisayar, Tapu, 1121)...";
    }

    const lblScore = document.getElementById("lblScoreField");
    if (lblScore) lblScore.textContent = `${eng.scoreType} Puanı`;
    const lblWpScore = document.getElementById("lblWpScore");
    if (lblWpScore) lblWpScore.textContent = `📊 ${eng.scoreType} Puanın`;

    const optAll = document.getElementById("optScopeAll");
    if (optAll) optAll.textContent = `Alan + ${eng.anyEdu} Tümü`;
    const optOwn = document.getElementById("optScopeOwn");
    if (optOwn) optOwn.textContent = orta ? "Sadece Kendi Alan/Dalım" : "Sadece Kendi Bölümüm";
    const optAny = document.getElementById("optScopeAny");
    if (optAny) optAny.textContent = `Sadece ${eng.anyEdu} (Genel)`;

    const hdrCities = document.getElementById("hdrTopCities");
    if (hdrCities) hdrCities.textContent = `📍 En Çok ${orta ? "Ortaöğretim" : "Ön Lisans"} Alımı Yapan 12 İl`;
    const hdrInsts = document.getElementById("hdrTopInsts");
    if (hdrInsts) hdrInsts.textContent = `🏛️ En Çok ${orta ? "Ortaöğretim" : "Ön Lisans"} Alımı Yapan 12 Kurum`;
    const hdrLb = document.getElementById("hdrLeaderboard");
    if (hdrLb) hdrLb.textContent = `🏆 KPSS-2026/2 En Çok Kontenjan Ayrılan ${orta ? "Ortaöğretim Alan/Nitelikleri" : "Ön Lisans Bölümleri"}`;

    const presetsBox = document.getElementById("quickPresetsBox");
    if (presetsBox) {
      const list = PRESETS_BY_LEVEL[orta ? "orta" : "onlisans"];
      presetsBox.innerHTML = list.map(([code, label]) =>
        `<button type="button" class="preset-btn" onclick="setPresetProg('${code}')">${label}</button>`
      ).join("");
    }
  }

  // Toast & Clipboard
  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.style.display = "block";
    clearTimeout(window.__toastTimer);
    window.__toastTimer = setTimeout(() => { el.style.display = "none"; }, 1800);
  }

  window.copyText = function (txt, msg, el) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(txt).catch(() => fallbackCopy(txt));
    } else {
      fallbackCopy(txt);
    }
    if (el && el.classList) {
      const orig = el.innerHTML;
      el.classList.add("copied");
      el.innerHTML = "✓ " + txt;
      setTimeout(() => {
        el.classList.remove("copied");
        el.innerHTML = orig;
      }, 900);
    }
    showToast(msg || ("Kopyalandı: " + txt));
  };

  function fallbackCopy(txt) {
    const ta = document.createElement("textarea");
    ta.value = txt;
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    ta.remove();
  }

  function empTag(pos) {
    if (pos.type === "MEMUR") {
      const cls = pos.sclass ? ` (${pos.sclass}-${pos.grade})` : "";
      return `<span class="tag memur">Kadrolu Memur${cls}</span>`;
    }
    if (pos.type === "KİT SÖZLEŞMELİ PERSONEL") {
      return `<span class="tag kit">KİT (399)</span>`;
    }
    return `<span class="tag soz">4/B Sözleşmeli</span>`;
  }

  function formatEmpShort(p) {
    if (p.type === "MEMUR") return p.sclass ? `Kadrolu Memur ${p.sclass}/${p.grade}` : "Kadrolu Memur";
    if (p.type === "KİT SÖZLEŞMELİ PERSONEL") return "KİT Sözleşmeli";
    return "4/B Sözleşmeli";
  }

  // Floating Bottom Action Bar
  function renderFloatingBar() {
    const bar = document.getElementById("floatingBar");
    if (!bar) return;
    const bsk = curBasket();
    const cmp = curCompare();
    bar.classList.toggle("has-compare", cmp.length > 0);
    if (bsk.length === 0 && cmp.length === 0) {
      bar.classList.remove("show");
      return;
    }
    bar.classList.add("show");
    document.getElementById("fbBasketCount").textContent = `${bsk.length}/30`;
    const cmpBtn = document.getElementById("fbCompareBtn");
    if (cmp.length > 0) {
      cmpBtn.style.display = "inline-flex";
      cmpBtn.textContent = `⚖️ Kıyasla (${cmp.length})`;
    } else {
      cmpBtn.style.display = "none";
    }
  }

  // Compare Positions Modal
  window.toggleCompare = function (id) {
    const cmp = curCompare();
    const idx = cmp.indexOf(id);
    if (idx >= 0) {
      cmp.splice(idx, 1);
      showToast("Karşılaştırmadan çıkarıldı");
    } else {
      if (cmp.length >= 4) {
        showToast("En fazla 4 kadroyu yan yana kıyaslayabilirsin!");
        return;
      }
      cmp.push(id);
      showToast(`Karşılaştırmaya eklendi (${cmp.length}/4)`);
    }
    saveState();
    renderAll();
  };

  window.openCompareModal = function () {
    const eng = curEng();
    const cmp = curCompare();
    const bsk = curBasket();
    if (cmp.length === 0) {
      showToast("Karşılaştırmak için tablodaki ⚖️ butonuna tıkla");
      return;
    }
    const cols = cmp.map(id => eng.posById[id]).filter(Boolean);
    const evals = cols.map(p => evaluatePosition(p));

    const row = (label, fn) => `<tr><th>${label}</th>${cols.map((p, i) => `<td>${fn(p, evals[i])}</td>`).join("")}</tr>`;
    const tableHtml = `
      <div class="table-wrap" style="margin-top:12px">
        <table>
          <tbody>
            ${row("ÖSYM Kodu", p => `<span class="osym-code" onclick="copyText('${p.id}', 'Kopyalandı: ${p.id}', this)">📋 ${p.id}</span>`)}
            ${row("Kurum", p => `<b>${p.inst}</b>`)}
            ${row("Ünvan", p => `<b>${p.title}</b>`)}
            ${row("İl / İlçe", p => `${p.city} / ${p.district}`)}
            ${row("İstihdam Statüsü", p => empTag(p))}
            ${row("Kontenjan", p => `<b>${p.quota} Kişi</b>`)}
            ${row("Tahmini Taban & İhtimal", (p, ev) => `<span class="chance c-${ev.chance.tier}">${ev.chance.label}</span> <div class="small">~${ev.chance.estBand}</div>`)}
            ${row("Tayin / Zorunlu Süre", (p, ev) => ev.stayYears ? `<b style="color:var(--mid)">${ev.stayYears} Yıl Tayin Yok</b>` : `<span style="color:var(--ok)">Özel kısıt yok</span>`)}
            ${row("Görev & Şartlar", (p, ev) => [...(ev.dutyBadges || []).map(b => `<span class="tag duty">${b}</span>`), ...ev.badges.map(b => `<span class="tag cond">${b}</span>`)].join(" ") || "Standart mesai")}
            ${row("Aranan Kodlar", p => `<span class="small">${p.nits.join(", ")}</span>`)}
            ${row("İşlem", p => {
              const inB = bsk.includes(p.id);
              return `<button class="btn ${inB ? 'danger' : 'ok'} sm" onclick="toggleBasket('${p.id}');openCompareModal()">${inB ? 'Sepetten Çıkar' : '+ Sepete Ekle'}</button>
                      <button class="btn sec sm" onclick="toggleCompare('${p.id}');openCompareModal()">Kaldır</button>`;
            })}
          </tbody>
        </table>
      </div>
    `;

    document.getElementById("modalBody").innerHTML = `
      <div class="toolbar">
        <h3 style="margin:0">⚖️ Yan Yana Kadro Karşılaştırma (${cols.length} Kadro)</h3>
        <div style="display:flex;gap:6px">
          <button class="btn danger sm" onclick="clearCompare()">Temizle</button>
          <button class="btn sec sm" onclick="closeModal()">✕ Kapat</button>
        </div>
      </div>
      ${tableHtml}
    `;
    document.getElementById("modalBackdrop").classList.add("open");
  };

  window.clearCompare = function () {
    setCurCompare([]);
    saveState();
    closeModal();
    renderAll();
  };

  // ÖSYM AİS Paste Auto-Parser Modal (Supports BOTH Ön Lisans YÖKSİS & Ortaöğretim e-Okul)
  window.openAisModal = function () {
    document.getElementById("modalBody").innerHTML = `
      <div class="toolbar">
        <h3 style="margin:0">⚡ ÖSYM AİS Metni Yapıştır — 1 Saniyede Otomatik Doldur</h3>
        <button class="btn sec sm" onclick="closeModal()">✕ Kapat</button>
      </div>
      <div class="alert info">
        <b>🔒 %100 Tarayıcı İçi Gizlilik:</b> Yapıştırdığın metin hiçbir sunucuya gönderilmez; tamamen kendi cihazında çözümlenir. T.C. Kimlik No, telefon ve açık adresin kesinlikle kaydedilmez. Hem <b>Ön Lisans (YÖKSİS)</b> hem <b>Ortaöğretim (e-Okul Alan/Dal)</b> bilgilerini otomatik tanır!
      </div>
      <p class="small">ÖSYM AİS (<code>ais.osym.gov.tr</code>) başvuru/tercih veya eğitim bilgileri sayfasındayken <b>Ctrl+A</b> ve <b>Ctrl+C</b> ile kopyaladığın metni aşağıya yapıştır:</p>
      <textarea id="aisPasteArea" rows="9" placeholder="ÖSYM AİS sayfasından kopyaladığın metni buraya yapıştır..."></textarea>
      <div style="display:flex;gap:8px;margin-top:12px;justify-content:flex-end">
        <button class="btn sec" onclick="closeModal()">Vazgeç</button>
        <button class="btn ok" onclick="applyAisPaste()">⚡ Bilgilerimi Otomatik Doldur</button>
      </div>
    `;
    document.getElementById("modalBackdrop").classList.add("open");
  };

  window.applyAisPaste = function () {
    const txt = (document.getElementById("aisPasteArea")?.value || "");
    if (!txt.trim()) {
      showToast("Lütfen önce AİS metnini yapıştır!");
      return;
    }
    let found = [];
    const mAd = txt.match(/ADI:\s*([^\n\r]+)/i);
    const mSoy = txt.match(/SOYADI:\s*([^\n\r]+)/i);
    if (mAd) {
      let fn = mAd[1].trim();
      if (mSoy) fn += " " + mSoy[1].trim();
      state.full_name = trTitle(fn);
      found.push("Ad Soyad");
    }
    const mDt = txt.match(/DOĞUM TARİHİ:\s*(\d{2})[./-](\d{2})[./-](\d{4})/i);
    if (mDt) {
      state.birth_year = parseInt(mDt[3], 10);
      found.push("Doğum Yılı");
    }
    const mCins = txt.match(/CİNSİYETİ:\s*(ERKEK|KADIN)/i);
    if (mCins) {
      state.gender = mCins[1].toUpperCase().includes("ERKEK") ? "E" : "K";
      found.push("Cinsiyet");
    }

    // 1. Ön Lisans (YÖKSİS) program codes
    const onProgs = [];
    const reProg = /\b(\d{4})\s*-\s*([A-ZÇĞİÖŞÜa-zçğıöşü\s/()-]+)/g;
    let mp;
    while ((mp = reProg.exec(txt)) !== null) {
      const code = mp[1];
      if (ENGINES.onlisans.db.programs[code] && code !== "9008" && !onProgs.includes(code)) {
        onProgs.push(code);
      }
    }
    if (onProgs.length > 0) {
      state.programs = onProgs.slice(0, 3);
      if (onProgs.some(c => isComputerProg(c))) state.cert_6225 = true;
      found.push(`Ön Lisans (${onProgs.join(", ")})`);
    }

    // 2. Ortaöğretim (e-Okul Alan + Dal) codes e.g. "9008 - ALANI YOK (Dal: -1 - DALI YOK)" or "6006 - BİLİŞİM TEKNOLOJİLERİ (Dal: 2 - WEB PROGRAMCILIĞI)"
    const ortaProgs = [];
    if (ENGINES.orta) {
      const reOrta = /\b(\d{4})\s*-\s*[^\n\r(]+?(?:\(\s*Dal:\s*(-?\d+)[^)\n\r]*\))?(?=[\t\r\n]|$)/g;
      let mo;
      while ((mo = reOrta.exec(txt)) !== null) {
        const alan = mo[1];
        if (!ENGINES.orta.alanMap[alan]) continue;
        const rawDal = mo[2] ? parseInt(mo[2], 10) : 0;
        const dal = (!rawDal || rawDal < 0) ? "0" : String(rawDal);
        let candidate = `${alan}-${dal}`;
        if (!ENGINES.orta.db.programs[candidate]) {
          candidate = ENGINES.orta.alanMap[alan].dals[0].fullCode;
        }
        if (ENGINES.orta.db.programs[candidate] && !ortaProgs.includes(candidate)) {
          ortaProgs.push(candidate);
        }
      }
      if (/İMAM\s*HATİP\s*LİSESİ/i.test(txt)) {
        state.orta_imam_hatip = true;
        found.push("İmam Hatip (2049)");
      }
      if (ortaProgs.length > 0) {
        state.orta_programs = ortaProgs.slice(0, 3);
        if (ortaProgs.some(c => isComputerProg(c))) state.cert_6225 = true;
        found.push(`Lise Alan/Dal (${ortaProgs.join(", ")})`);
      }
    }

    // 3. Preference codes: 2020xxxxx (Ön Lisans) & 1020xxxxx (Ortaöğretim)
    const onPrefs = [];
    const rePosOn = /\b(2020\d{5})\b/g;
    let mc;
    while ((mc = rePosOn.exec(txt)) !== null) {
      if (ENGINES.onlisans.posById[mc[1]] && !onPrefs.includes(mc[1])) onPrefs.push(mc[1]);
    }
    if (onPrefs.length > 0) {
      state.basket = onPrefs.slice(0, 30);
      found.push(`${state.basket.length} Ön Lisans Tercihi`);
    }

    const ortaPrefs = [];
    if (ENGINES.orta) {
      const rePosOrta = /\b(1020\d{5})\b/g;
      let mco;
      while ((mco = rePosOrta.exec(txt)) !== null) {
        if (ENGINES.orta.posById[mco[1]] && !ortaPrefs.includes(mco[1])) ortaPrefs.push(mco[1]);
      }
      if (ortaPrefs.length > 0) {
        state.orta_basket = ortaPrefs.slice(0, 30);
        found.push(`${state.orta_basket.length} Ortaöğretim Tercihi`);
      }
    }

    // Auto-switch level if pasted text clearly targets Ortaöğretim
    if (ENGINES.orta && (ortaPrefs.length > 0 || (ortaProgs.length > 0 && onProgs.length === 0 && onPrefs.length === 0))) {
      state.active_level = "orta";
    } else if (onPrefs.length > 0) {
      state.active_level = "onlisans";
    }

    if (found.length === 0) {
      showToast("Metinde AİS bölüm, lise alanı veya kimlik bilgisi bulunamadı!");
      return;
    }
    saveState();
    syncLevelUI();
    initExploreTab();
    syncProfileControls();
    renderAll();
    closeModal();
    showToast("Otomatik dolduruldu: " + found.join(", "));
  };

  // Basket Management & Drag-and-Drop
  let dragSrcIdx = null;
  window.onDragStartRow = function (e, idx) {
    dragSrcIdx = idx;
    e.currentTarget.classList.add("dragging");
    e.dataTransfer.effectAllowed = "move";
  };
  window.onDragOverRow = function (e) {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  };
  window.onDropRow = function (e, targetIdx) {
    e.preventDefault();
    const bsk = curBasket();
    if (dragSrcIdx === null || dragSrcIdx === targetIdx) return;
    const moved = bsk.splice(dragSrcIdx, 1)[0];
    bsk.splice(targetIdx, 0, moved);
    dragSrcIdx = null;
    saveState();
    renderBasket();
  };
  window.onDragEndRow = function (e) {
    e.currentTarget.classList.remove("dragging");
    dragSrcIdx = null;
  };

  window.moveToTop = function (idx) {
    const bsk = curBasket();
    if (idx <= 0 || idx >= bsk.length) return;
    const item = bsk.splice(idx, 1)[0];
    bsk.unshift(item);
    saveState();
    renderBasket();
    showToast("1. sıraya taşındı");
  };

  window.toggleBasket = function (id) {
    const bsk = curBasket();
    const idx = bsk.indexOf(id);
    if (idx >= 0) {
      bsk.splice(idx, 1);
      showToast("Tercih sepetinden çıkarıldı");
    } else {
      if (bsk.length >= 30) {
        showToast("En fazla 30 tercih ekleyebilirsin!");
        return;
      }
      bsk.push(id);
      showToast(`Sepete eklendi (${bsk.length}/30)`);
    }
    saveState();
    renderAll();
  };

  window.moveBasket = function (idx, dir) {
    const bsk = curBasket();
    const ni = idx + dir;
    if (ni < 0 || ni >= bsk.length) return;
    const tmp = bsk[idx];
    bsk[idx] = bsk[ni];
    bsk[ni] = tmp;
    saveState();
    renderBasket();
  };

  window.sortBasket = function (mode) {
    const eng = curEng();
    const bsk = curBasket();
    const evalMap = {};
    bsk.forEach(id => {
      const p = eng.posById[id];
      if (p) evalMap[id] = evaluatePosition(p);
    });
    bsk.sort((a, b) => {
      const ea = evalMap[a]?.chance || { desirability: 0, estMid: 80 };
      const eb = evalMap[b]?.chance || { desirability: 0, estMid: 80 };
      if (mode === "strategy") return eb.desirability - ea.desirability;
      if (mode === "chance") return ea.estMid - eb.estMid;
      if (mode === "type") {
        const rankT = t => (t === "MEMUR" ? 3 : (t === "KİT SÖZLEŞMELİ PERSONEL" ? 2 : 1));
        return rankT(eng.posById[b].type) - rankT(eng.posById[a].type) || eb.desirability - ea.desirability;
      }
      return 0;
    });
    saveState();
    renderBasket();
    showToast(mode === "strategy" ? "Strateji sırasına dizildi (İdealden Garantiye)" : "Sıralama güncellendi");
  };

  window.autoFillBasket = function () {
    const items = currentFilteredEligible.slice();
    items.sort((a, b) => b.eval.chance.desirability - a.eval.chance.desirability);
    const selected = items.slice(0, 30).map(x => x.pos.id);
    setCurBasket(selected);
    saveState();
    renderAll();
    switchTab("tab-basket");
    showToast(`${selected.length} uygun kadro strateji sırasıyla sepete eklendi!`);
  };

  window.clearBasket = function () {
    setCurBasket([]);
    saveState();
    renderAll();
    showToast("Tercih sepeti temizlendi");
  };

  // Export CSV (Excel Turkish UTF-8 BOM compatible)
  window.downloadBasketCsv = function () {
    const eng = curEng();
    const bsk = curBasket();
    if (bsk.length === 0) {
      showToast("Önce sepetine tercih eklemelisin!");
      return;
    }
    const headers = ["Tercih Sırası", "Düzey", "ÖSYM Kodu", "Kurum Adı", "Ünvan", "İl", "İlçe", "İstihdam Şekli", "Kontenjan", "Aranan Nitelikler", "Tahmini Taban", "İhtimal"];
    const lvlName = isOrta() ? "Ortaöğretim" : "Ön Lisans";
    const rows = bsk.map((id, i) => {
      const p = eng.posById[id];
      if (!p) return [i + 1, lvlName, id];
      const ev = evaluatePosition(p);
      return [
        i + 1,
        lvlName,
        p.id,
        `"${p.inst.replace(/"/g, '""')}"`,
        `"${p.title.replace(/"/g, '""')}"`,
        p.city,
        p.district,
        p.type,
        p.quota,
        `"${p.nits.join(", ")}"`,
        ev.chance ? ev.chance.estBand : "-",
        ev.chance ? ev.chance.label : "-"
      ];
    });
    const csv = "\uFEFF" + [headers.join(";"), ...rows.map(r => r.join(";"))].join("\r\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `KPSS_2026_2_${isOrta() ? 'Ortaogretim' : 'OnLisans'}_Tercih_Listem_${bsk.length}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    showToast("Excel (CSV) dosyası indirildi!");
  };

  // Detail Modal
  window.openDetail = function (id) {
    const eng = curEng();
    const DB = eng.db;
    const p = eng.posById[id];
    if (!p) return;
    const ev = evaluatePosition(p);
    const eduHtml = p.edu.map(ec => {
      const eq = DB.edu_quals[ec];
      return `<li><b>${ec}:</b> ${eq ? eq.desc : ec}</li>`;
    }).join("");
    const specHtml = p.spec.map(sc => {
      const sq = DB.special_quals[sc];
      let extra = "";
      if (sq && sq.guide_detail) {
        extra = `<div class="small" style="margin-top:4px;padding:9px;background:var(--bg-elev);border-radius:9px;border:1px solid var(--line)">${sq.guide_detail}</div>`;
      }
      return `<li style="margin-bottom:7px"><b>${sc}:</b> ${sq ? sq.name : sc}${extra}</li>`;
    }).join("") || "<li>Ek özel şart kodu yok (yalnızca mezuniyet koşulu).</li>";

    const warnHtml = ev.warnings && ev.warnings.length
      ? `<div class="alert warn"><b>Dikkat Edilecek Hususlar:</b><ul style="margin:6px 0 0 18px">${ev.warnings.map(w => `<li>${w}</li>`).join("")}</ul></div>`
      : "";
    const missHtml = ev.missingDocs && ev.missingDocs.length
      ? `<div class="alert danger"><b>Eksik Belge Uyarısı (Belgesiz Tercih Etme!):</b><ul style="margin:6px 0 0 18px">${ev.missingDocs.map(d => `<li>${d.label}</li>`).join("")}</ul></div>`
      : (ev.status === "eligible"
          ? `<div class="alert ok"><b>✅ Tam Uygunluk:</b> Seçtiğin profil bu kadronun tüm mezuniyet, yaş, cinsiyet ve belge koşullarını eksiksiz karşılıyor.</div>`
          : `<div class="alert danger"><b>❌ Uygun Değil:</b> Mezuniyet alanın/dalın, cinsiyet veya yaş koşulu bu kadroyla eşleşmiyor.</div>`);

    const dutyTags = (ev.dutyBadges || []).map(b => `<span class="tag duty">${b}</span>`).join("");
    const inBasket = curBasket().includes(p.id);
    const inCmp = curCompare().includes(p.id);
    document.getElementById("modalBody").innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:start;gap:10px">
        <div>
          <span class="osym-code" title="Kodu kopyalamak için tıkla" onclick="copyText('${p.id}', 'ÖSYM kodu kopyalandı: ${p.id}', this)">📋 ${p.id}</span>
          ${empTag(p)}
          ${dutyTags}
          <span class="tag cond">${CITY_REGION[p.city] || "Türkiye"}</span>
          <h3 style="margin-top:8px">${p.inst} — ${p.title}</h3>
          <div class="small">${p.city} / ${p.district} · Birim: ${p.unit} · Teşkilat: ${p.org} · Kontenjan: <b>${p.quota}</b> · Kılavuz Sayfa: ${p.page}</div>
        </div>
        <button class="btn sec sm" onclick="closeModal()">✕ Kapat</button>
      </div>
      <div style="margin-top:12px">${missHtml}${warnHtml}</div>
      <div class="row2" style="margin-bottom:12px">
        <div class="stat-card">
          <div class="stat-label">Tahmini Taban Bandı</div>
          <div class="stat-val">${ev.chance ? ev.chance.estBand : "-"}</div>
          <div class="stat-sub">Kontenjan, il ve statüye göre referans tahmin</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">Senin Puanınla (${curScore()}) İhtimal</div>
          <div class="stat-val"><span class="chance c-${ev.chance ? ev.chance.tier : 'orta'}">${ev.chance ? ev.chance.label : "-"}</span></div>
          <div class="stat-sub">SBB Kayıt No: ${p.sbb}</div>
        </div>
      </div>
      <h4 style="margin:12px 0 6px">Öğrenim Koşulları (Birini Sağlamak Yeterlidir)</h4>
      <ul style="margin:0 0 12px 18px;font-size:13.5px">${eduHtml}</ul>
      <h4 style="margin:12px 0 6px">Özel Şartlar ve Resmi Kılavuz Açıklaması</h4>
      <ul style="margin:0 0 16px 18px;font-size:13.5px">${specHtml}</ul>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button class="btn" onclick="copyText('${p.id}')">📋 ÖSYM Kodunu Kopyala</button>
        <button class="btn sec" onclick="copySinglePlace('${p.id}')">📍 Tercih Yerini Kopyala</button>
        <button class="btn sec" onclick="toggleCompare('${p.id}');openDetail('${p.id}')">${inCmp ? '⚖️ Kıyaslamadan Çıkar' : '⚖️ Kıyaslamaya Ekle'}</button>
        ${ev.status === "eligible" || inBasket ? `<button class="btn ${inBasket ? 'danger' : 'ok'}" onclick="toggleBasket('${p.id}');openDetail('${p.id}')">${inBasket ? 'Sepetten Çıkar' : '+ Tercih Sepetime Ekle'}</button>` : ""}
      </div>
    `;
    document.getElementById("modalBackdrop").classList.add("open");
  };

  window.closeModal = function () {
    document.getElementById("modalBackdrop").classList.remove("open");
  };

  window.switchTab = function (tabId) {
    document.querySelectorAll(".tab-section").forEach(s => s.classList.remove("active"));
    document.querySelectorAll(".navtab, .mob-nav-item").forEach(b => b.classList.remove("active"));
    document.getElementById(tabId).classList.add("active");
    document.querySelectorAll(`.navtab[data-tab="${tabId}"], .mob-nav-item[data-tab="${tabId}"]`).forEach(btn => {
      btn.classList.add("active");
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  window.simulateCert = function (code) {
    const DB = curEng().db;
    if (code === "6551") state.ogg = "unarmed";
    else if (code === "7304") state.ogg = "armed";
    else if (code === "6225") state.cert_6225 = true;
    else if (code === "6205") state.cert_6205 = true;
    else if (code === "6251" || code === "6297") state.cert_kalorifer = true;
    else if (code === "6519") state.license_5yr = true;
    else if (DB.special_quals[code]?.category === "license") {
      const req = DB.special_quals[code].meta.req;
      if (!state.licenses.includes(req)) state.licenses.push(req);
    } else if (code === "7163") state.isg = "C";
    else if (code === "7165") state.isg = "B";
    else if (code === "7167") state.isg = "A";
    saveState();
    syncProfileControls();
    renderAll();
    switchTab("tab-eligible");
    showToast(`${code} belgesi profiline eklendi (simülasyon aktif)`);
  };

  let currentFilteredEligible = [];

  window.toggleMobileProfile = function () {
    const aside = document.getElementById("profileAside");
    const btn = document.getElementById("mobProfBtn");
    if (!aside) return;
    const open = aside.classList.toggle("mob-open");
    if (btn) btn.textContent = open ? "✕ Kapat" : "✏️ Düzenle";
  };

  window.toggleMobileFilters = function () {
    const box = document.getElementById("filterBarBox");
    const btn = document.getElementById("mobFilterBtn");
    if (!box) return;
    const open = box.classList.toggle("mob-open");
    if (btn) btn.textContent = open ? "✕ Gizle" : "🌪️ Filtre";
  };

  function syncProfileControls() {
    const eng = curEng();
    const DB = eng.db;
    const progs = curProgs();
    const scVal = curScore();

    const box = document.getElementById("selectedProgs");
    if (progs.length === 0) {
      box.innerHTML = `<span class="small" style="color:var(--vlow)">Henüz ${isOrta() ? 'alan/dal' : 'bölüm'} seçilmedi — yukarıdan ara ve seç.</span>`;
    } else {
      box.innerHTML = progs.map(pc => `
        <span class="prog-chip">
          <span>${pc} · ${DB.programs[pc] || pc}</span>
          <button title="Kaldır" onclick="removeProg('${pc}')">×</button>
        </span>
      `).join("");
    }

    // Sync Ortaöğretim 2-step dropdowns & İmam Hatip chip
    if (isOrta() && ENGINES.orta) {
      const firstProg = progs[0] || "9008-0";
      const dash = firstProg.indexOf("-");
      const alanCode = dash > 0 ? firstProg.slice(0, dash) : firstProg;
      const selAlan = document.getElementById("selOrtaAlan");
      if (selAlan && ENGINES.orta.alanMap[alanCode]) {
        selAlan.value = alanCode;
        populateOrtaDalSelect(alanCode, firstProg);
      }
      const chkIh = document.getElementById("chkImamHatip");
      if (chkIh) chkIh.classList.toggle("on", !!state.orta_imam_hatip);
    }

    // Update mobile compact profile summary bar
    const mobTitle = document.getElementById("mobProfTitle");
    const mobSub = document.getElementById("mobProfSub");
    if (mobTitle) {
      const pName = progs.length
        ? progs.map(c => DB.programs[c] || c).join(" + ")
        : (isOrta() ? "Alan/Dal Seçilmedi" : "Bölüm Seçilmedi");
      mobTitle.textContent = `${isOrta() ? '🏫' : '🎓'} ${pName}`;
    }
    if (mobSub) {
      const gTxt = state.gender === "E" ? "Erkek" : (state.gender === "K" ? "Kadın" : "Tümü");
      const lTxt = state.licenses.length ? state.licenses.join(",") + " Ehliyet" : "Ehliyetsiz";
      mobSub.textContent = `${eng.scoreType}: ${scVal} · ${gTxt} · ${lTxt}`;
    }

    document.getElementById("inpFullName").value = state.full_name || "";
    const wpFn = document.getElementById("wpFullName");
    if (wpFn) wpFn.value = state.full_name || "";
    const wpSc = document.getElementById("wpScore");
    if (wpSc) wpSc.value = scVal;
    const wpPh = document.getElementById("wpPhone");
    if (wpPh) wpPh.value = state.wp_phone || "";

    document.getElementById("inpGender").value = state.gender;
    document.getElementById("inpBirthYear").value = state.birth_year;
    document.getElementById("inpScore").value = scVal;
    document.getElementById("inpOgg").value = state.ogg;
    document.getElementById("inpIsg").value = state.isg;
    document.getElementById("inpYdsEn").value = state.yds_en;

    document.querySelectorAll(".lic-chip").forEach(el => {
      el.classList.toggle("on", state.licenses.includes(el.dataset.lic));
    });
    document.getElementById("chk5yr").classList.toggle("on", !!state.license_5yr);
    document.getElementById("chk6225").classList.toggle("on", !!state.cert_6225);
    document.getElementById("chk6205").classList.toggle("on", !!state.cert_6205);
    document.getElementById("chkKal").classList.toggle("on", !!state.cert_kalorifer);
    document.getElementById("chk4b").classList.toggle("on", !!state.is_4b);
    document.getElementById("chkKit").classList.toggle("on", !!state.is_kit_recent);
  }

  window.addProg = function (code) {
    const DB = curEng().db;
    if (!DB.programs[code]) return;
    const progs = curProgs().slice();
    if (!progs.includes(code)) {
      if (progs.length >= 3) progs.shift();
      progs.push(code);
    }
    setCurProgs(progs);
    if (isComputerProg(code)) state.cert_6225 = true;
    document.getElementById("progSearch").value = "";
    document.getElementById("progAcList").classList.remove("open");
    saveState();
    syncProfileControls();
    renderAll();
  };

  window.setPresetProg = function (code) {
    const DB = curEng().db;
    if (!DB.programs[code]) return;
    setCurProgs([code]);
    if (isComputerProg(code)) state.cert_6225 = true;
    if (isOrta() && code.startsWith("6026-")) state.orta_imam_hatip = true;
    saveState();
    syncProfileControls();
    renderAll();
    showToast(`${DB.programs[code]} seçildi`);
  };

  window.removeProg = function (code) {
    setCurProgs(curProgs().filter(x => x !== code));
    saveState();
    syncProfileControls();
    renderAll();
  };

  window.filterByCityJump = function (city) {
    document.getElementById("expCity").value = city;
    renderExploreSearch();
    document.getElementById("expQuery").scrollIntoView({ behavior: "smooth", block: "center" });
  };

  window.filterByInstJump = function (inst) {
    document.getElementById("expQuery").value = inst;
    renderExploreSearch();
    document.getElementById("expQuery").scrollIntoView({ behavior: "smooth", block: "center" });
  };

  function renderAll() {
    const DB = curEng().db;
    const bsk = curBasket();
    const eligible = [];
    const unlockable = [];
    for (const pos of DB.positions) {
      const ev = evaluatePosition(pos);
      if (ev.status === "eligible") eligible.push({ pos, eval: ev });
      else if (ev.status === "unlockable") unlockable.push({ pos, eval: ev });
    }

    document.getElementById("cntEligible").textContent = eligible.length;
    document.getElementById("cntBasket").textContent = `${bsk.length}/30`;
    document.getElementById("cntUnlock").textContent = unlockable.length;

    const mElig = document.getElementById("mobCntEligible");
    if (mElig) mElig.textContent = eligible.length;
    const mBsk = document.getElementById("mobCntBasket");
    if (mBsk) mBsk.textContent = `${bsk.length}/30`;
    const mUnl = document.getElementById("mobCntUnlock");
    if (mUnl) {
      mUnl.textContent = unlockable.length;
      mUnl.style.display = unlockable.length > 0 ? "inline-flex" : "none";
    }

    renderEligibleTab(eligible, unlockable);
    renderBasket();
    renderUnlockTab(unlockable);
    renderFloatingBar();
  }

  function renderEligibleTab(eligible, unlockable) {
    const eng = curEng();
    const anyEdu = eng.anyEdu;
    const bsk = curBasket();
    const cmp = curCompare();

    const totQuota = eligible.reduce((s, x) => s + x.pos.quota, 0);
    const memurCnt = eligible.filter(x => x.pos.type === "MEMUR").reduce((s, x) => s + x.pos.quota, 0);
    const kitCnt = eligible.filter(x => x.pos.type === "KİT SÖZLEŞMELİ PERSONEL").reduce((s, x) => s + x.pos.quota, 0);
    const sozCnt = totQuota - memurCnt - kitCnt;
    const ownFieldCnt = eligible.filter(x => !x.pos.edu.includes(anyEdu)).reduce((s, x) => s + x.pos.quota, 0);
    const unlockQuota = unlockable.reduce((s, x) => s + x.pos.quota, 0);

    const allowedEdu = [...allowedEduCodes(curProgs())].sort();
    document.getElementById("statsEligible").innerHTML = `
      <div class="stat-card">
        <div class="stat-label">Tam Uygun Kadro</div>
        <div class="stat-val" style="color:var(--ok)">${eligible.length} <span style="font-size:14px;color:var(--mut);font-weight:700">/ ${totQuota} kişi</span></div>
        <div class="stat-sub">Kodların: <b>${allowedEdu.join(", ") || "-"}</b></div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Alan Kadrosu vs ${anyEdu}</div>
        <div class="stat-val">${ownFieldCnt} <span style="font-size:14px;color:var(--mut);font-weight:700">alan · ${totQuota - ownFieldCnt} genel</span></div>
        <div class="stat-sub">${isOrta() ? 'Meslek alanında rekabet çok daha düşüktür' : 'Kendi bölümünde şansın daha yüksektir'}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">İstihdam Dağılımı</div>
        <div class="stat-val" style="font-size:18px;padding-top:4px">${memurCnt} Memur · ${kitCnt} KİT · ${sozCnt} 4/B</div>
        <div class="stat-sub">Belge eksiği olmayan güvenli havuz</div>
      </div>
      <div class="stat-card clickable" style="cursor:pointer" onclick="switchTab('tab-unlock')">
        <div class="stat-label">Belgeyle Açılacak</div>
        <div class="stat-val" style="color:var(--mid)">+${unlockable.length} <span style="font-size:14px;font-weight:700">(+${unlockQuota} kişi)</span></div>
        <div class="stat-sub">Fırsat analizi için tıkla →</div>
      </div>
    `;

    const q = normTr(document.getElementById("fltQuery").value);
    const region = document.getElementById("fltRegion").value;
    const city = document.getElementById("fltCity").value;
    const type = document.getElementById("fltType").value;
    const scope = document.getElementById("fltScope").value;
    const sort = document.getElementById("fltSort").value;

    let list = eligible.filter(({ pos, eval: ev }) => {
      if (region && CITY_REGION[pos.city] !== region) return false;
      if (city && pos.city !== city) return false;
      if (type && pos.type !== type) return false;
      if (scope === "own" && pos.edu.includes(anyEdu)) return false;
      if ((scope === "any" || scope === "3001" || scope === "2001") && !pos.edu.includes(anyEdu)) return false;
      if (scope === "nostay" && ev.stayYears > 0) return false;
      if (scope === "noshift" && ev.badges.includes("Vardiya")) return false;
      if (q) {
        const hay = normTr(`${pos.id} ${pos.inst} ${pos.title} ${pos.city} ${pos.district} ${pos.nits.join(" ")} ${(ev.dutyBadges || []).join(" ")}`);
        if (!q.split(" ").every(t => hay.includes(t))) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      if (sort === "strategy") return b.eval.chance.desirability - a.eval.chance.desirability;
      if (sort === "chance") return a.eval.chance.estMid - b.eval.chance.estMid;
      if (sort === "quota") return b.pos.quota - a.pos.quota || b.eval.chance.desirability - a.eval.chance.desirability;
      if (sort === "city") return a.pos.city.localeCompare(b.pos.city, "tr");
      return 0;
    });

    currentFilteredEligible = list;
    document.getElementById("fltResultCount").textContent = `${list.length} uygun kadro listeleniyor (${list.reduce((s,x)=>s+x.pos.quota,0)} toplam kontenjan)`;

    const tbody = document.getElementById("eligibleTbody");
    if (list.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:34px;color:var(--mut)">Seçtiğin filtrelere uygun kadro bulunamadı. Bölge/şehir filtresini sıfırlamayı veya sol panelden mezuniyet alanını kontrol etmeyi dene.</td></tr>`;
      return;
    }

    tbody.innerHTML = list.slice(0, 250).map(({ pos, eval: ev }, i) => {
      const inB = bsk.includes(pos.id);
      const inC = cmp.includes(pos.id);
      const dutyTags = (ev.dutyBadges || []).map(b => `<span class="tag duty">${b}</span>`).join("");
      const condTags = ev.badges.map(b => `<span class="tag cond">${b}</span>`).join("");
      return `
        <tr>
          <td class="c-idx small">#${i + 1}</td>
          <td class="c-code"><span class="osym-code" title="Kopyalamak için tıkla" onclick="copyText('${pos.id}', 'ÖSYM kodu kopyalandı: ${pos.id}', this)">📋 ${pos.id}</span></td>
          <td class="c-title">
            <b>${pos.title}</b>
            <div class="small">${pos.inst}</div>
          </td>
          <td class="c-city"><b>${pos.city}</b> <span class="small">/ ${pos.district} (${CITY_REGION[pos.city] || ""})</span></td>
          <td class="c-quota"><b>${pos.quota}</b></td>
          <td class="c-status">${empTag(pos)}<div>${dutyTags}${condTags}</div></td>
          <td class="c-chance">
            <span class="chance c-${ev.chance.tier}">${ev.chance.label}</span>
            <div class="small">~${ev.chance.estBand}</div>
          </td>
          <td class="c-actions" style="white-space:nowrap">
            <button class="btn ${inB ? 'danger' : 'ok'} sm" onclick="toggleBasket('${pos.id}')">${inB ? '✓ Sepette' : '+ Sepete Ekle'}</button>
            <button class="btn sec sm" onclick="openDetail('${pos.id}')">Şartlar</button>
            <button class="btn ${inC ? 'osym-red-btn' : 'sec'} sm" title="Yan yana kıyasla" onclick="toggleCompare('${pos.id}')">⚖️</button>
          </td>
        </tr>
      `;
    }).join("") + (list.length > 250 ? `<tr><td colspan="8" class="small" style="text-align:center;padding:12px">İlk 250 sonuç gösteriliyor. Bölge, şehir veya arama kutusuyla daraltabilirsin.</td></tr>` : "");
  }

  let copiedSteps = new Set();
  let nextStepIdx = 0;

  function formatPlaceLine(p, idx, shortMode) {
    const loc = p.district && p.district !== "-" ? `${p.city} / ${p.district}` : p.city;
    if (shortMode) return `${idx + 1}. ${loc} - ${p.inst} (${p.title})`;
    return `${idx + 1}. ${p.inst} / ${p.title} — ${loc} (${formatEmpShort(p)}, ${p.quota} Kişi)`;
  }

  window.copySinglePlace = function (id) {
    const p = curEng().posById[id];
    if (!p) return;
    const loc = p.district && p.district !== "-" ? `${p.city} / ${p.district}` : p.city;
    const txt = `${p.inst} / ${p.title} (${loc} - ${formatEmpShort(p)})`;
    window.copyText(txt, "Tercih yeri kopyalandı!");
  };

  window.copyStepCode = function (idx) {
    const bsk = curBasket();
    const id = bsk[idx];
    if (!id) return;
    copiedSteps.add(idx);
    nextStepIdx = idx + 1;
    window.copyText(id, `${idx + 1}. Tercih kodu kopyalandı: ${id}`);
    renderAisStepStrip();
  };

  window.resetStepCopy = function () {
    copiedSteps.clear();
    nextStepIdx = 0;
    renderAisStepStrip();
    showToast("Sıralı kopyalama işaretleri sıfırlandı");
  };

  function renderAisStepStrip() {
    const strip = document.getElementById("aisStepStrip");
    if (!strip) return;
    const eng = curEng();
    const bsk = curBasket();
    if (bsk.length === 0) {
      strip.innerHTML = `<span class="small">Sepete kadro eklediğinde sıralı kopyalama butonları burada oluşur.</span>`;
      return;
    }
    strip.innerHTML = bsk.map((id, idx) => {
      const p = eng.posById[id];
      const isDone = copiedSteps.has(idx);
      const isNext = !isDone && idx === nextStepIdx;
      const cls = isDone ? "step-chip done" : (isNext ? "step-chip next" : "step-chip");
      const title = p ? `${p.inst} - ${p.title} (${p.city})` : id;
      return `<button class="${cls}" title="${title}" onclick="copyStepCode(${idx})"><span>${isDone ? '✓' : (idx + 1) + '.'}</span><span>${id}</span></button>`;
    }).join("");
  }

  window.copyBasketMode = function (mode) {
    const eng = curEng();
    const bsk = curBasket();
    if (bsk.length === 0) {
      showToast("Sepetin henüz boş!");
      return;
    }
    if (mode === "codes_newline") {
      window.copyText(bsk.join("\n"), `${bsk.length} adet ÖSYM kodu alt alta kopyalandı!`);
    } else if (mode === "codes_comma") {
      window.copyText(bsk.join(", "), `${bsk.length} adet ÖSYM kodu virgülle kopyalandı!`);
    } else if (mode === "places_full") {
      const txt = bsk.map((id, i) => eng.posById[id] ? formatPlaceLine(eng.posById[id], i, false) : `${i + 1}. ${id}`).join("\n");
      window.copyText(txt, `${bsk.length} adet tercih yeri (kodsuz) kopyalandı!`);
    } else if (mode === "places_short") {
      const txt = bsk.map((id, i) => eng.posById[id] ? formatPlaceLine(eng.posById[id], i, true) : `${i + 1}. ${id}`).join("\n");
      window.copyText(txt, `${bsk.length} adet kısa tercih yeri özeti kopyalandı!`);
    } else if (mode === "combined") {
      const txt = bsk.map((id, i) => {
        const p = eng.posById[id];
        if (!p) return `${i + 1}. ${id}`;
        const loc = p.district && p.district !== "-" ? `${p.city} / ${p.district}` : p.city;
        return `${i + 1}. ${p.id} | ${p.inst} / ${p.title} — ${loc} [${formatEmpShort(p)}, ${p.quota} Kişi]`;
      }).join("\n");
      window.copyText(txt, "Kod + Tercih yerleri tam listesi kopyalandı!");
    }
  };

  function renderBasket() {
    const eng = curEng();
    const DB = eng.db;
    const bsk = curBasket();
    const progs = curProgs();

    const tbody = document.getElementById("basketTbody");
    const outCodes = document.getElementById("basketCodesOut");
    const outPlaces = document.getElementById("basketPlacesOut");
    const outCombined = document.getElementById("basketCombinedOut");
    const coachBox = document.getElementById("basketCoachBox");
    const printHdr = document.getElementById("printHeaderBox");

    if (printHdr) {
      const progTxt = progs.map(c => `${c} - ${DB.programs[c] || c}`).join(", ");
      const lvlTitle = isOrta() ? "Ortaöğretim (Tablo-1)" : "Ön Lisans (Tablo-2)";
      printHdr.innerHTML = `
        <h2 style="margin:0 0 4px">KPSS-2026/2 ${lvlTitle} Tercih Listesi</h2>
        <div><b>Aday:</b> ${state.full_name || "-"} · <b>${eng.scoreType} Puanı:</b> ${curScore()} · <b>Mezuniyet:</b> ${progTxt} · <b>Tercih Sayısı:</b> ${bsk.length}/30</div>
      `;
    }

    if (bsk.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;padding:32px;color:var(--mut)">${isOrta() ? 'Ortaöğretim' : 'Ön Lisans'} tercih sepetin henüz boş. "Uygun Kadrolar" sekmesinden <b>+ Ekle</b> butonuna basabilir veya <b>✨ İlk 30'u Strateji Sırasıyla Doldur</b> butonunu kullanabilirsin.</td></tr>`;
      outCodes.value = "";
      if (outPlaces) outPlaces.value = "";
      if (outCombined) outCombined.value = "";
      if (coachBox) coachBox.innerHTML = "";
      const wpPrev = document.getElementById("wpPreviewOut");
      if (wpPrev) wpPrev.value = buildWhatsAppMessage("full");
      document.getElementById("basketRiskBox").innerHTML = "";
      copiedSteps.clear();
      nextStepIdx = 0;
      renderAisStepStrip();
      return;
    }

    let riskWarnings = [];
    let idealCnt = 0, realCnt = 0, safeCnt = 0, totalQ = 0;

    tbody.innerHTML = bsk.map((id, idx) => {
      const p = eng.posById[id];
      if (!p) return "";
      totalQ += p.quota;
      const ev = evaluatePosition(p);
      if (ev.status !== "eligible") {
        riskWarnings.push(`<b>${idx + 1}. Tercih (${p.id} - ${p.inst}):</b> Seçili profiline göre uygun değil veya eksik belge var!`);
      }
      const rk = ev.chance ? ev.chance.rank : 2;
      if (rk <= 1) idealCnt++;
      else if (rk === 2) realCnt++;
      else safeCnt++;

      const dutyTags = (ev.dutyBadges || []).map(b => `<span class="tag duty">${b}</span>`).join("");
      return `
        <tr draggable="true" ondragstart="onDragStartRow(event,${idx})" ondragover="onDragOverRow(event)" ondrop="onDropRow(event,${idx})" ondragend="onDragEndRow(event)">
          <td class="c-idx"><span class="drag-handle no-print" title="Sürükleyip sırala">☰</span><b>${idx + 1}. Tercih</b></td>
          <td class="c-code"><span class="osym-code" title="Sadece kodu kopyala" onclick="copyText('${p.id}', '${idx + 1}. Tercih kodu kopyalandı: ${p.id}', this)">📋 ${p.id}</span></td>
          <td class="c-title">
            <b>${p.title}</b>
            <div class="small">${p.inst}</div>
            <span class="place-copy no-print" onclick="copySinglePlace('${p.id}')">📍 Yeri kopyala</span>
          </td>
          <td class="c-city"><b>${p.city}</b> <span class="small">/ ${p.district}</span></td>
          <td class="c-quota"><b>${p.quota}</b></td>
          <td class="c-status">${empTag(p)}<div>${dutyTags}</div></td>
          <td class="c-chance"><span class="chance c-${ev.chance ? ev.chance.tier : 'orta'}">${ev.chance ? ev.chance.label : '-'}</span> <div class="small">~${ev.chance ? ev.chance.estBand : ''}</div></td>
          <td class="c-actions no-print" style="white-space:nowrap">
            <button class="btn sec sm" title="1. sıraya taşı" onclick="moveToTop(${idx})">🔝</button>
            <button class="btn sec sm" onclick="moveBasket(${idx},-1)">↑</button>
            <button class="btn sec sm" onclick="moveBasket(${idx},1)">↓</button>
            <button class="btn sec sm" onclick="openDetail('${p.id}')">Şartlar</button>
            <button class="btn danger sm" onclick="toggleBasket('${p.id}')">✕</button>
          </td>
        </tr>
      `;
    }).join("");

    if (coachBox) {
      coachBox.innerHTML = `
        <div class="coach-grid no-print">
          <div class="stat-card">
            <div class="stat-label">Toplam Seçilen</div>
            <div class="stat-val">${bsk.length}<span style="font-size:15px;color:var(--mut)">/30</span></div>
            <div class="stat-sub">Toplam ${totalQ} kişilik kontenjan havuzu</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">İdeal / Sürpriz Hedef</div>
            <div class="stat-val" style="color:var(--ac)">${idealCnt}</div>
            <div class="stat-sub">Listenin üst sıralarında yer almalı</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Gerçekçi Hedef</div>
            <div class="stat-val" style="color:var(--low)">${realCnt}</div>
            <div class="stat-sub">Orta sıralardaki ana hedeflerin</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Yüksek / Orta Şans (Garanti)</div>
            <div class="stat-val" style="color:var(--ok)">${safeCnt}</div>
            <div class="stat-sub">${safeCnt > 0 ? 'Açıkta kalma riskini düşürür' : 'Listenin sonuna yedek eklemen önerilir'}</div>
          </div>
        </div>
      `;
    }

    outCodes.value = bsk.join("\n");
    if (outPlaces) {
      outPlaces.value = bsk.map((id, i) => eng.posById[id] ? formatPlaceLine(eng.posById[id], i, false) : `${i + 1}. ${id}`).join("\n");
    }
    if (outCombined) {
      outCombined.value = bsk.map((id, i) => {
        const p = eng.posById[id];
        if (!p) return `${i + 1}. ${id}`;
        const loc = p.district && p.district !== "-" ? `${p.city} / ${p.district}` : p.city;
        return `${i + 1}. ${p.id} | ${p.inst} / ${p.title} — ${loc} [${formatEmpShort(p)}, ${p.quota} Kişi]`;
      }).join("\n");
    }
    const wpPrev = document.getElementById("wpPreviewOut");
    if (wpPrev) wpPrev.value = buildWhatsAppMessage("full");
    renderAisStepStrip();

    const riskBox = document.getElementById("basketRiskBox");
    if (riskWarnings.length > 0) {
      riskBox.innerHTML = `<div class="alert danger"><b>⚠️ PUAN YANMA RİSKİ TESPİT EDİLDİ!</b><ul style="margin:6px 0 0 18px">${riskWarnings.map(w => `<li>${w}</li>`).join("")}</ul></div>`;
    } else {
      riskBox.innerHTML = `<div class="alert ok"><b>✅ Sıfır Belge Riski Denetimi Başarılı:</b> Sepetindeki ${bsk.length} kadronun tamamı seçtiğin mezuniyet alanına, yaş/cinsiyet bilgine ve mevcut belgelerine %100 uyumludur. Satırları <b>☰</b> ikonundan sürükleyerek de sıralayabilirsin.</div>`;
    }
  }

  function renderUnlockTab(unlockable) {
    const DB = curEng().db;
    const groups = {};
    unlockable.forEach(({ pos, eval: ev }) => {
      ev.missingDocs.forEach(d => {
        if (!groups[d.code]) {
          const sq = DB.special_quals[d.code];
          groups[d.code] = {
            code: d.code,
            label: d.label,
            fast: d.fast,
            duration: sq?.meta?.duration || "Tercih son günü (24 Aralık 2026) itibarıyla belgenin alınmış olması şarttır.",
            positions: 0,
            quota: 0
          };
        }
        groups[d.code].positions += 1;
        groups[d.code].quota += pos.quota;
      });
    });

    const sortedGroups = Object.values(groups).sort((a, b) => b.quota - a.quota);
    const grid = document.getElementById("unlockDocGrid");
    if (sortedGroups.length === 0) {
      grid.innerHTML = `<div class="alert ok">Seçtiğin mezuniyet alanı için belge eksikliği nedeniyle kapalı kalan ek kadro bulunmuyor!</div>`;
    } else {
      grid.innerHTML = sortedGroups.map(g => `
        <div class="doc-card">
          <div>
            <span class="tag ${g.fast ? 'memur' : 'miss'}">${g.fast ? '⚡ Hızlı / Transkriptle Geçerli Olabilir!' : '📅 Sonraki Atama (2027/1) Hedefi'}</span>
            <h4 style="margin:8px 0 4px">${g.label}</h4>
            <div style="font-size:22px;font-weight:900;color:var(--mid)">+${g.positions} Kadro · +${g.quota} Kontenjan</div>
            <p class="small" style="margin:6px 0 0">${g.duration}</p>
          </div>
          <button class="btn sec sm" onclick="simulateCert('${g.code}')">🧪 Bu Belgem Var Say (Simüle Et)</button>
        </div>
      `).join("");
    }

    const tbody = document.getElementById("unlockTbody");
    tbody.innerHTML = unlockable.slice(0, 150).map(({ pos, eval: ev }, i) => `
      <tr>
        <td class="c-idx small">#${i + 1}</td>
        <td class="c-code"><span class="osym-code" onclick="copyText('${pos.id}', 'ÖSYM kodu kopyalandı: ${pos.id}', this)">📋 ${pos.id}</span></td>
        <td class="c-title"><b>${pos.title}</b><div class="small">${pos.inst}</div></td>
        <td class="c-city"><b>${pos.city}</b> <span class="small">/ ${pos.district}</span></td>
        <td class="c-quota"><b>${pos.quota}</b></td>
        <td class="c-status">${ev.missingDocs.map(d => `<span class="tag miss">${d.label}</span>`).join("")}</td>
        <td class="c-chance"><span class="chance c-${ev.chance.tier}">${ev.chance.label}</span> <span class="small">~${ev.chance.estBand}</span></td>
        <td class="c-actions"><button class="btn sec sm" onclick="openDetail('${pos.id}')">Detay</button></td>
      </tr>
    `).join("");
  }

  // Explore Tab: Visual Charts + Leaderboard + Full Dictionary
  function initExploreTab() {
    const eng = curEng();
    const DB = eng.db;
    const cityCount = DB.meta.cities.length;
    const cityOpts = `<option value="">Tüm İller (${cityCount} İl)</option>` + DB.meta.cities.map(c => `<option value="${c}">${c}</option>`).join("");
    document.getElementById("fltCity").innerHTML = cityOpts;
    document.getElementById("expCity").innerHTML = cityOpts;

    const cityQ = {};
    const instQ = {};
    let memQ = 0, kitQ = 0, sozQ = 0;
    DB.positions.forEach(p => {
      cityQ[p.city] = (cityQ[p.city] || 0) + p.quota;
      instQ[p.inst] = (instQ[p.inst] || 0) + p.quota;
      if (p.type === "MEMUR") memQ += p.quota;
      else if (p.type === "KİT SÖZLEŞMELİ PERSONEL") kitQ += p.quota;
      else sozQ += p.quota;
    });

    const tot = DB.meta.total_quota;
    document.getElementById("globalStatsSummary").innerHTML = `
      <div class="stat-card">
        <div class="stat-label">Toplam Açılan Kontenjan</div>
        <div class="stat-val" style="color:var(--ac)">${tot} <span style="font-size:14px;color:var(--mut)">kişi</span></div>
        <div class="stat-sub">${DB.meta.total_positions} farklı kadro satırı · ${cityCount} İl</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">4/B Sözleşmeli Personel</div>
        <div class="stat-val">${sozQ} <span style="font-size:14px;color:var(--mut)">(%${Math.round(sozQ*100/tot)})</span></div>
        <div class="stat-sub">Bakanlıklar ve Üniversiteler</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">KİT Sözleşmeli (399)</div>
        <div class="stat-val" style="color:var(--mid)">${kitQ} <span style="font-size:14px;color:var(--mut)">(%${Math.round(kitQ*100/tot)})</span></div>
        <div class="stat-sub">TCDD, TÜRASAŞ, TİGEM, TMO, DMO vb.</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Kadrolu Memur (657-4/A)</div>
        <div class="stat-val" style="color:var(--ok)">${memQ} <span style="font-size:14px;color:var(--mut)">(%${Math.round(memQ*100/tot)})</span></div>
        <div class="stat-sub">Merkez Kurumlar, Üniversiteler, KGK vb.</div>
      </div>
    `;

    const topCities = Object.entries(cityQ).sort((a, b) => b[1] - a[1]).slice(0, 12);
    const maxCity = topCities[0] ? topCities[0][1] : 1;
    document.getElementById("chartTopCities").innerHTML = topCities.map(([c, q]) => `
      <div class="bar-row" title="${c} kadrolarını filtrelemek için tıkla" onclick="filterByCityJump('${c}')">
        <div class="bar-label">📍 ${c}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, Math.round(q*100/maxCity))}%"></div></div>
        <div class="bar-val">${q}</div>
      </div>
    `).join("");

    const topInsts = Object.entries(instQ).sort((a, b) => b[1] - a[1]).slice(0, 12);
    const maxInst = topInsts[0] ? topInsts[0][1] : 1;
    document.getElementById("chartTopInsts").innerHTML = topInsts.map(([ins, q]) => {
      const safeIns = ins.replace(/'/g, "\\'");
      return `
        <div class="bar-row" title="${ins} kadrolarını filtrelemek için tıkla" onclick="filterByInstJump('${safeIns}')">
          <div class="bar-label">${ins}</div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, Math.round(q*100/maxInst))}%"></div></div>
          <div class="bar-val">${q}</div>
        </div>
      `;
    }).join("");

    const eduStats = Object.values(DB.edu_quals).map(eq => {
      const matching = DB.positions.filter(p => p.edu.includes(eq.code));
      const q = matching.reduce((s, p) => s + p.quota, 0);
      const sampleProg = eq.code === "2001" ? "9008-0" : (eq.programs[0] || "");
      return { code: eq.code, desc: eq.desc, posCount: matching.length, quota: q, sampleProg };
    }).filter(x => x.quota > 0).sort((a, b) => b.quota - a.quota);

    document.getElementById("leaderboardTbody").innerHTML = eduStats.slice(0, 35).map((x, idx) => `
      <tr>
        <td class="small">${idx + 1}</td>
        <td><b>${x.code}</b></td>
        <td>${x.desc}</td>
        <td>${x.posCount}</td>
        <td><b>${x.quota}</b></td>
        <td>${x.sampleProg && DB.programs[x.sampleProg] ? `<button class="btn sec sm" onclick="setPresetProg('${x.sampleProg}');switchTab('tab-eligible')">${x.code === '2001' ? '2001 Seç' : 'Bu Alanı Seç'}</button>` : `<span class="small">Tüm Mezunlar</span>`}</td>
      </tr>
    `).join("");

    renderExploreSearch();
  }

  window.renderExploreSearch = function () {
    const eng = curEng();
    const DB = eng.db;
    const q = normTr(document.getElementById("expQuery").value);
    const city = document.getElementById("expCity").value;
    const list = DB.positions.filter(pos => {
      if (city && pos.city !== city) return false;
      if (q) {
        const hay = normTr(`${pos.id} ${pos.inst} ${pos.title} ${pos.city} ${pos.district} ${pos.nits.join(" ")}`);
        if (!q.split(" ").every(t => hay.includes(t))) return false;
      }
      return true;
    });

    document.getElementById("expCount").textContent = `${list.length} kadro / ${list.reduce((s,p)=>s+p.quota,0)} toplam kontenjan`;
    document.getElementById("expTbody").innerHTML = list.slice(0, 150).map(pos => {
      const { dutyBadges } = detectDestekDuties(pos);
      const dutyHtml = dutyBadges.map(b => `<span class="tag duty">${b}</span>`).join("");
      return `
        <tr>
          <td class="c-code"><span class="osym-code" onclick="copyText('${pos.id}', 'ÖSYM kodu kopyalandı: ${pos.id}', this)">📋 ${pos.id}</span></td>
          <td class="c-title"><b>${pos.title}</b><div class="small">${pos.inst}</div></td>
          <td class="c-city"><b>${pos.city}</b> <span class="small">/ ${pos.district}</span></td>
          <td class="c-quota"><b>${pos.quota}</b></td>
          <td class="c-status">${empTag(pos)}<div>${dutyHtml}</div></td>
          <td class="c-chance small">Kodlar: ${pos.nits.join(", ")}</td>
          <td class="c-actions" style="white-space:nowrap">
            <button class="btn sec sm" onclick="openDetail('${pos.id}')">🔎 Şartları İncele</button>
            <button class="btn sec sm" onclick="toggleCompare('${pos.id}')">⚖️</button>
          </td>
        </tr>
      `;
    }).join("");

    const rawQ = document.getElementById("expQuery").value.trim();
    const dictBox = document.getElementById("nitDictBox");
    if (/^\d{4}$/.test(rawQ)) {
      if (DB.edu_quals[rawQ]) {
        const eq = DB.edu_quals[rawQ];
        const pNames = eq.programs.slice(0, 18).map(pc => `${pc} (${DB.programs[pc] || ""})`).join(", ") + (eq.programs.length > 18 ? ` ... (+${eq.programs.length - 18} dal)` : "");
        dictBox.innerHTML = `<div class="alert info"><b>Öğrenim Nitelik Kodu ${rawQ}:</b> ${eq.desc}<div class="small" style="margin-top:4px">Kapsadığı kodlar: ${pNames || "Tüm Mezunlar"}</div></div>`;
      } else if (DB.special_quals[rawQ]) {
        const sq = DB.special_quals[rawQ];
        dictBox.innerHTML = `<div class="alert info"><b>Özel Koşul Kodu ${rawQ}:</b> ${sq.name}${sq.guide_detail ? `<div class="small" style="margin-top:6px">${sq.guide_detail}</div>` : ""}</div>`;
      } else {
        const otherEng = isOrta() ? ENGINES.onlisans : ENGINES.orta;
        if (otherEng && otherEng.db.edu_quals[rawQ]) {
          const otherLvl = isOrta() ? "Ön Lisans (Tablo-2)" : "Ortaöğretim (Tablo-1)";
          dictBox.innerHTML = `<div class="alert warn"><b>${rawQ}</b> kodu <b>${otherLvl}</b> düzeyine aittir: ${otherEng.db.edu_quals[rawQ].desc}</div>`;
        } else {
          dictBox.innerHTML = "";
        }
      }
    } else {
      dictBox.innerHTML = "";
    }
  };

  // Share, WhatsApp & Telegram integration
  function buildWhatsAppMessage(mode) {
    const eng = curEng();
    const DB = eng.db;
    const bsk = curBasket();
    const progs = curProgs();
    const fn = (state.full_name || "").trim() || "Belirtilmedi";
    const sc = curScore() !== undefined && curScore() !== "" ? curScore() : "-";
    const progTxt = progs.length
      ? progs.map(c => `${c} - ${DB.programs[c] || c}`).join(", ")
      : "Seçilmedi";

    const header = [
      `🎯 *KPSS-2026/2 ${isOrta() ? 'ORTAÖĞRETİM (LİSE)' : 'ÖN LİSANS'} TERCİH LİSTEM*`,
      `👤 *Ad Soyad:* ${fn}`,
      `📊 *${eng.scoreType} Puanı:* ${sc}`,
      `${isOrta() ? '🏫 *Alan/Dal:*' : '🎓 *Bölüm:*'} ${progTxt}`,
      `📋 *Tercih Sayısı:* ${bsk.length} / 30`
    ].join("\n");

    if (bsk.length === 0) {
      return header + "\n\n_(Henüz sepete tercih eklenmedi.)_";
    }

    if (mode === "codes") {
      return header + "\n\n*— ÖSYM TERCİH KODLARI —*\n" + bsk.join("\n");
    }

    const placeLines = bsk.map((id, i) => {
      const p = eng.posById[id];
      if (!p) return `*${i + 1}.* ${id}`;
      const loc = p.district && p.district !== "-" ? `${p.city} / ${p.district}` : p.city;
      if (mode === "places") {
        return `*${i + 1}.* ${p.inst}\n   💼 ${p.title} | 📍 ${loc} | 👥 ${p.quota} Kişi (${formatEmpShort(p)})`;
      }
      return `*${i + 1}.* ${p.id} — ${p.inst}\n   💼 ${p.title} | 📍 ${loc} | 👥 ${p.quota} Kişi (${formatEmpShort(p)})`;
    }).join("\n\n");

    if (mode === "places") {
      return header + "\n\n*— TERCİH YERLERİM —*\n" + placeLines;
    }

    return (
      header +
      "\n\n*— TERCİH SIRALAMAM —*\n" +
      placeLines +
      "\n\n*— AİS KOPYALAMALIK ÖSYM KODLARI —*\n" +
      bsk.join("\n")
    );
  }

  function normalizeTrPhone(raw) {
    const digits = (raw || "").replace(/\D/g, "");
    if (!digits) return "";
    if (digits.length === 10 && digits.startsWith("5")) return "90" + digits;
    if (digits.length === 11 && digits.startsWith("05")) return "9" + digits;
    if (digits.length >= 11) return digits;
    return "";
  }

  window.sendToWhatsApp = function (mode) {
    if (curBasket().length === 0) {
      switchTab("tab-basket");
      showToast("Önce sepetine en az 1 tercih eklemelisin!");
      return;
    }
    const msg = buildWhatsAppMessage(mode || "full");
    const phone = normalizeTrPhone(state.wp_phone);
    const base = phone ? `https://wa.me/${phone}` : "https://wa.me/";
    const url = `${base}?text=${encodeURIComponent(msg)}`;
    window.open(url, "_blank");
  };

  window.copyShareLink = function () {
    const url = new URL(window.location.href.split("?")[0]);
    if (isOrta()) url.searchParams.set("lvl", "orta");
    if (state.full_name) url.searchParams.set("n", state.full_name);
    const progs = curProgs();
    const bsk = curBasket();
    if (progs.length) url.searchParams.set("p", progs.join(","));
    if (isOrta() && state.orta_imam_hatip) url.searchParams.set("ih", "1");
    if (state.gender) url.searchParams.set("g", state.gender);
    url.searchParams.set("y", state.birth_year);
    url.searchParams.set("s", curScore());
    if (bsk.length) url.searchParams.set("b", bsk.join(","));
    window.copyText(url.toString(), "Paylaşım bağlantısı kopyalandı!");
  };

  window.shareOnTelegram = function () {
    const text = buildWhatsAppMessage("full").replace(/\*/g, "");
    const tgUrl = `https://t.me/share/url?url=${encodeURIComponent("https://ais.osym.gov.tr")}&text=${encodeURIComponent(text)}`;
    window.open(tgUrl, "_blank");
  };

  function syncTelegramMainButton() {
    const tg = window.Telegram && window.Telegram.WebApp;
    if (!tg || !tg.MainButton) return;
    const bsk = curBasket();
    if (bsk.length > 0) {
      tg.MainButton.setText(`Tercih Listemi Sohbete Gönder (${bsk.length}/30)`);
      tg.MainButton.show();
    } else {
      tg.MainButton.hide();
    }
  }

  function initTelegramWebApp() {
    const tg = window.Telegram && window.Telegram.WebApp;
    if (!tg) return;
    try {
      tg.ready();
      tg.expand();
      if (tg.colorScheme === "dark") {
        state.ui_theme = "dark";
        document.body.classList.add("dark");
      }
      tg.MainButton.onClick(() => {
        tg.sendData(JSON.stringify({
          action: "save_basket",
          level: state.active_level,
          programs: curProgs(),
          score: curScore(),
          basket: curBasket()
        }));
      });
    } catch (e) {}
  }

  function updateCountdown() {
    const end = new Date("2026-12-24T23:59:00+03:00").getTime();
    const now = Date.now();
    const el = document.getElementById("deadlinePill");
    const diff = end - now;
    if (diff <= 0) {
      el.textContent = "Tercih Süresi Sona Erdi (24 Aralık 23:59)";
      return;
    }
    const d = Math.floor(diff / 86400000);
    const h = Math.floor((diff % 86400000) / 3600000);
    const m = Math.floor((diff % 3600000) / 60000);
    el.textContent = `⏳ Son Tercih: ${d}g ${h}s ${m}dk kaldı`;
  }

  // Event Listeners
  document.addEventListener("DOMContentLoaded", () => {
    initOrtaAlanDalDropdowns();
    loadState();
    const themeBtnEl = document.getElementById("themeBtn");
    if (state.ui_theme === "dark") {
      document.body.classList.add("dark");
      if (themeBtnEl) themeBtnEl.textContent = "☀️";
    } else {
      document.body.classList.remove("dark");
      if (themeBtnEl) themeBtnEl.textContent = "🌙";
    }

    themeBtnEl.addEventListener("click", () => {
      const isDark = document.body.classList.toggle("dark");
      state.ui_theme = isDark ? "dark" : "light";
      themeBtnEl.textContent = isDark ? "☀️" : "🌙";
      saveState();
    });

    const selAlan = document.getElementById("selOrtaAlan");
    const selDal = document.getElementById("selOrtaDal");
    if (selAlan && selDal) {
      selAlan.addEventListener("change", () => {
        populateOrtaDalSelect(selAlan.value);
        window.applyOrtaAlanDalSelect();
      });
      selDal.addEventListener("change", () => {
        window.applyOrtaAlanDalSelect();
      });
    }
    const chkIh = document.getElementById("chkImamHatip");
    if (chkIh) {
      chkIh.addEventListener("click", () => {
        state.orta_imam_hatip = !state.orta_imam_hatip;
        saveState();
        syncProfileControls();
        renderAll();
      });
    }

    const pSearch = document.getElementById("progSearch");
    const pList = document.getElementById("progAcList");
    function renderAc() {
      const res = searchPrograms(pSearch.value, 18);
      pList.innerHTML = res.map(([c, n]) => `
        <div class="ac-item" onclick="addProg('${c}')">
          <span>${n}</span>
          <span class="ac-code">${c}</span>
        </div>
      `).join("");
      pList.classList.add("open");
    }
    pSearch.addEventListener("focus", renderAc);
    pSearch.addEventListener("input", renderAc);
    document.addEventListener("click", e => {
      if (!e.target.closest(".ac-wrap")) pList.classList.remove("open");
    });

    // Keyboard shortcut '/' or Ctrl+K to focus search
    document.addEventListener("keydown", e => {
      if ((e.ctrlKey && e.key.toLowerCase() === "k") || (e.key === "/" && !["INPUT","TEXTAREA","SELECT"].includes(document.activeElement?.tagName))) {
        e.preventDefault();
        document.getElementById("fltQuery")?.focus();
      }
      if (e.key === "Escape") closeModal();
    });

    document.getElementById("inpFullName").addEventListener("input", e => {
      state.full_name = e.target.value;
      const wpFn = document.getElementById("wpFullName");
      if (wpFn && wpFn.value !== state.full_name) wpFn.value = state.full_name;
      saveState();
      const wpPrev = document.getElementById("wpPreviewOut");
      if (wpPrev) wpPrev.value = buildWhatsAppMessage("full");
    });

    document.getElementById("wpFullName").addEventListener("input", e => {
      state.full_name = e.target.value;
      const fn = document.getElementById("inpFullName");
      if (fn && fn.value !== state.full_name) fn.value = state.full_name;
      saveState();
      const wpPrev = document.getElementById("wpPreviewOut");
      if (wpPrev) wpPrev.value = buildWhatsAppMessage("full");
    });

    document.getElementById("wpScore").addEventListener("input", e => {
      const val = parseFloat(e.target.value);
      if (!isNaN(val)) {
        setCurScore(val);
        document.getElementById("inpScore").value = val;
        saveState();
        renderAll();
      }
    });

    document.getElementById("wpPhone").addEventListener("input", e => {
      state.wp_phone = e.target.value;
      saveState();
    });

    ["inpGender","inpBirthYear","inpScore","inpOgg","inpIsg","inpYdsEn"].forEach(id => {
      document.getElementById(id).addEventListener("change", e => {
        const val = e.target.value;
        if (id === "inpGender") state.gender = val;
        if (id === "inpBirthYear") state.birth_year = parseInt(val, 10) || 2002;
        if (id === "inpScore") {
          const sc = parseFloat(val) || 77.0;
          setCurScore(sc);
          const wpSc = document.getElementById("wpScore");
          if (wpSc) wpSc.value = sc;
        }
        if (id === "inpOgg") state.ogg = val;
        if (id === "inpIsg") state.isg = val;
        if (id === "inpYdsEn") state.yds_en = val;
        saveState();
        renderAll();
      });
    });

    document.querySelectorAll(".lic-chip").forEach(el => {
      el.addEventListener("click", () => {
        const lic = el.dataset.lic;
        if (state.licenses.includes(lic)) {
          state.licenses = state.licenses.filter(x => x !== lic);
        } else {
          state.licenses.push(lic);
        }
        saveState();
        syncProfileControls();
        renderAll();
      });
    });

    const toggleMap = {
      chk5yr: "license_5yr",
      chk6225: "cert_6225",
      chk6205: "cert_6205",
      chkKal: "cert_kalorifer",
      chk4b: "is_4b",
      chkKit: "is_kit_recent"
    };
    Object.entries(toggleMap).forEach(([id, key]) => {
      document.getElementById(id).addEventListener("click", () => {
        state[key] = !state[key];
        saveState();
        syncProfileControls();
        renderAll();
      });
    });

    ["fltQuery","fltRegion","fltCity","fltType","fltScope","fltSort"].forEach(id => {
      document.getElementById(id).addEventListener(id === "fltQuery" ? "input" : "change", e => {
        if (id === "fltQuery") {
          const mobQ = document.getElementById("fltQueryMob");
          if (mobQ && mobQ.value !== e.target.value) mobQ.value = e.target.value;
        }
        renderAll();
      });
    });

    const mobQEl = document.getElementById("fltQueryMob");
    if (mobQEl) {
      mobQEl.addEventListener("input", e => {
        document.getElementById("fltQuery").value = e.target.value;
        renderAll();
      });
    }

    document.getElementById("modalBackdrop").addEventListener("click", e => {
      if (e.target.id === "modalBackdrop") closeModal();
    });

    syncLevelUI();
    initExploreTab();
    syncProfileControls();
    renderAll();
    updateCountdown();
    setInterval(updateCountdown, 30000);
    initTelegramWebApp();
  });
})();
