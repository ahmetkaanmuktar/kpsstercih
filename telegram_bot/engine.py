import json
import pathlib
import difflib
import re
from typing import Dict, List, Any, Tuple, Optional

TR_MAP = str.maketrans({
    "İ": "i", "I": "i", "ı": "i",
    "Ğ": "g", "ğ": "g",
    "Ü": "u", "ü": "u",
    "Ş": "s", "ş": "s",
    "Ö": "o", "ö": "o",
    "Ç": "c", "ç": "c",
    "Â": "a", "â": "a",
    "Î": "i", "î": "i",
    "Û": "u", "û": "u",
})

def norm_tr(text: str) -> str:
    if not text:
        return ""
    s = text.translate(TR_MAP).lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

BIG_CITIES = {"ANKARA", "İSTANBUL", "İZMİR", "ANTALYA", "BURSA", "ESKİŞEHİR", "KOCAELİ", "ADANA", "MERSİN", "KONYA", "KAYSERİ", "SAMSUN", "GAZİANTEP"}
REMOTE_CITIES = {"ŞIRNAK", "HAKKARİ", "AĞRI", "ARDAHAN", "IĞDIR", "KARS", "MUŞ", "SİİRT", "BİTLİS", "VAN", "TUNCELİ", "BİNGÖL", "BAYBURT", "GÜMÜŞHANE", "ARTVİN", "ERZİNCAN"}

COMPUTER_PROG_CODES = {
    "1118","1119","1120","1121","1122","1123","1124","1352","1353","1369","1449","1451",
    "1459","1460","1464","1466","1467","1468","1469","1470","1505","1512","1521","1524",
    "1525","1544","1545","4217","4218","4219","4221","4223","4224","4291","4321","4366",
    "4399","5310","8501","8504","8506","8507","8508","9075","9104","9214","9306","9392",
    "9457","9473","9583"
}

BROAD_EDU_CODES = {"3163", "3173", "3179", "3003", "3005", "3017", "3047", "3175", "3181", "3185", "3389"}
HIGH_VOLUME_EDU_CODES = {"3318", "3319"}

class KPSSEngine:
    def __init__(self, db_path: Optional[pathlib.Path] = None, level: str = "onlisans"):
        if db_path is None:
            fname = "kpss_2026_2_orta_db.json" if level == "orta" else "kpss_2026_2_db.json"
            db_path = pathlib.Path(__file__).resolve().parent.parent / "data" / fname
        self.db_path = pathlib.Path(db_path)
        self.db: Dict[str, Any] = json.loads(self.db_path.read_text(encoding="utf-8"))
        meta = self.db.get("meta", {})
        self.any_edu: str = meta.get("any_edu", "3001")   # 'herhangi bir ön lisans/ortaöğretim' kodu
        self.level: str = meta.get("level_key", "onlisans")
        self.score_type: str = meta.get("score_type", "KPSSP93")
        self.programs: Dict[str, str] = self.db["programs"]
        self.edu_quals: Dict[str, Dict[str, Any]] = self.db["edu_quals"]
        self.special_quals: Dict[str, Dict[str, Any]] = self.db["special_quals"]
        self.positions: List[Dict[str, Any]] = self.db["positions"]

        # Pre-index normalized program names & reverse program -> edu_quals map
        self.prog_norm: Dict[str, str] = {k: norm_tr(f"{k} {v}") for k, v in self.programs.items()}
        self.prog_to_edu: Dict[str, set] = {k: {self.any_edu} for k in self.programs}
        for eq_code, eq in self.edu_quals.items():
            for pc in eq["programs"]:
                self.prog_to_edu.setdefault(pc, {self.any_edu}).add(eq_code)

        # Count total quota per edu_code for floor estimation
        self.edu_quota_totals: Dict[str, int] = {}
        for p in self.positions:
            for e in p["edu"]:
                self.edu_quota_totals[e] = self.edu_quota_totals.get(e, 0) + p["quota"]

    @staticmethod
    def default_profile() -> Dict[str, Any]:
        return {
            "full_name": "",         # e.g. "Ahmet Kaan"
            "programs": [],          # list of program codes e.g. ["1121"]
            "university": "",        # e.g. "Bayburt Üniversitesi"
            "grad_date": "",         # e.g. "03.11.2025"
            "gpa": "",               # e.g. "2.49 / 4"
            "gender": "",            # "E", "K", or "" (belirtilmedi)
            "birth_date": "",        # e.g. "09.10.2004" (optional exact date)
            "birth_year": 2002,      # int birth year
            "score": 77.0,           # float KPSSP93
            "ranking": "",           # optional ranking e.g. "145200"
            "home_city": "",         # e.g. "HATAY"
            "pref_cities": [],       # empty = Tüm Türkiye, or list of cities
            "only_pref_cities": False,
            "licenses": [],          # e.g. ["B"]
            "license_5yr": False,    # 6519
            "ogg": "none",           # "none" | "unarmed" | "armed"
            "cert_6225": False,      # Bilgisayar dersi / sertifikası
            "cert_6205": False,      # Aşçılık
            "cert_kalorifer": False, # 6251 / 6297
            "isg": "none",           # "none" | "C" | "B" | "A"
            "yds_en": "none",        # "none" | "A" | "B" | "C" | "D" | "E"
            "extra_certs": [],       # specific 7xxx cert codes if user holds them
            "military": "",          # "" | "tecilli" | "yapti" | "muaf" | "askerde" | "kacak"
            "is_4b": False,
            "is_kit_recent": False,
            "imam_hatip": False,     # Ortaöğretim 2049 İmam Hatip Lisesi mezunu kuralı
            "note": "",
        }

    @staticmethod
    def parse_birth_iso(profile: Dict[str, Any]) -> Tuple[int, Optional[str]]:
        """Returns (birth_year, 'YYYY-MM-DD' or None)."""
        bd = (profile.get("birth_date") or "").strip()
        m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](19\d\d|20[01]\d)", bd)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= mo <= 12 and 1 <= d <= 31:
                return y, f"{y:04d}-{mo:02d}-{d:02d}"
        by = int(profile.get("birth_year") or 2002)
        return by, None

    def search_programs(self, query: str, limit: int = 12) -> List[Tuple[str, str]]:
        q = norm_tr(query)
        if not q:
            return sorted(self.programs.items(), key=lambda x: x[1])[:limit]
        if query.strip() in self.programs:
            c = query.strip()
            return [(c, self.programs[c])]

        tokens = q.split()
        scored = []
        for code, name in self.programs.items():
            nt = self.prog_norm[code]
            # Boost programs that actually have dedicated positions in this kılavuz
            own_edu = self.prog_to_edu.get(code, {self.any_edu}) - {self.any_edu}
            active_quota = sum(self.edu_quota_totals.get(e, 0) for e in own_edu)
            pop_boost = min(8.0, active_quota * 0.4)
            if q == nt or code == q:
                scored.append((100.0 + pop_boost, code, name))
            elif all(t in nt for t in tokens):
                bonus = 20.0 if nt.split(" ", 1)[1].startswith(tokens[0]) else 0.0
                scored.append((80.0 + bonus + pop_boost - len(name) * 0.25, code, name))
            else:
                # Fuzzy match for typos like "bilğisyar" -> "bilgisayar"
                words = nt.split()
                sim_sum = 0.0
                for t in tokens:
                    best_w = max((difflib.SequenceMatcher(None, t, w).ratio() for w in words), default=0.0)
                    sim_sum += best_w
                avg_sim = sim_sum / len(tokens)
                if avg_sim >= 0.72:
                    scored.append((avg_sim * 60.0 + pop_boost - len(name) * 0.15, code, name))
        scored.sort(key=lambda x: (-x[0], x[2]))
        return [(c, n) for _, c, n in scored[:limit]]

    def allowed_edu_codes(self, prog_codes: List[str], imam_hatip: bool = False) -> set:
        if not prog_codes and not (self.level == "orta" and imam_hatip):
            return set()
        allowed = set()
        for pc in prog_codes:
            if pc == "9006":
                allowed.add(self.any_edu)
            else:
                allowed |= self.prog_to_edu.get(pc, {self.any_edu})
                if self.level == "orta" and pc.startswith(("6026-", "6326-", "6327-", "6328-")):
                    allowed.add("2049")
        if self.level == "orta" and imam_hatip:
            allowed.add(self.any_edu)
            allowed.add("2049")
        return allowed

    @staticmethod
    def detect_destek_duties(pos: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """Detects explicit Destek Personeli (7348 / 6262) sub-duties from edu & spec codes."""
        edu = set(pos.get("edu") or [])
        spec = set(pos.get("spec") or [])
        badges: List[str] = []
        warns: List[str] = []
        is_destek = ("7348" in spec) or (pos.get("title") == "DESTEK PERSONELİ")

        if "6262" in spec:
            badges.append("🧹 Temizlik Görevi")
            warns.append("6262 (Temizlik Hizmetleri): Ek bir sertifika istenmez; kurumda temizlik görevlisi olarak çalıştırılır.")
        if is_destek:
            if any(c in spec for c in ("6506", "6510", "6514", "6516", "6517")):
                badges.append("🚗 Şoförlük")
            if "2055" in edu and "2117" in edu:
                badges.append("🍽️ Garsonluk")
            elif "2117" in edu or "3222" in edu or "6205" in spec:
                badges.append("🍳 Aşçılık")
            if "2009" in edu:
                badges.append("🌿 Bahçıvanlık")
            if "2043" in edu:
                badges.append("🏥 Hastabakıcılık")
                warns.append("7348 + 2043: Hastanede hastabakıcılık (hasta taşıma ve öz bakım destek) görevi yürütülür.")
            if "2049" in edu:
                badges.append("⚰️ Gassallık")
                warns.append("7348 + 2049: Hastanede cenaze yıkama ve kefenleme (gassallık) görevi yürütülür.")
            if "2111" in edu or "3233" in edu or "6251" in spec or "6297" in spec:
                badges.append("🔥 Kalorifercilik")
        return badges, warns

    def has_license_for(self, req_code: str, user_licenses: List[str]) -> bool:
        sq = self.special_quals.get(req_code, {})
        accepted = sq.get("meta", {}).get("accepted", [])
        ul = set(user_licenses)
        if "CE+D" in accepted and "CE" in ul and "D" in ul:
            return True
        return any(a in ul for a in accepted)

    def evaluate_position(self, pos: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluates a Tablo-2 position against a user profile.
        Returns status:
          - 'eligible': All diploma, gender, age, and certificate conditions met!
          - 'unlockable': Diploma, gender, and age met; ONLY missing 1+ certificates/licenses!
          - 'ineligible': Wrong diploma, wrong gender, or age disqualified.
        """
        progs = profile.get("programs") or []
        imam_hatip = bool(profile.get("imam_hatip"))
        allowed_edu = self.allowed_edu_codes(progs, imam_hatip=imam_hatip)

        # 1. Education check (if position has edu codes, at least ONE must be in allowed_edu)
        if pos["edu"]:
            if not progs and not (self.level == "orta" and imam_hatip):
                edu_ok = True
            else:
                edu_ok = any(e in allowed_edu for e in pos["edu"])
        else:
            edu_ok = True

        if not edu_ok:
            return {"status": "ineligible", "reason": "diploma"}

        gender = profile.get("gender", "")
        birth_year, birth_iso = self.parse_birth_iso(profile)
        ulic = profile.get("licenses") or []
        ogg = profile.get("ogg", "none")
        has_6225 = bool(profile.get("cert_6225")) or any(
            (p in COMPUTER_PROG_CODES) or p.startswith(("6006-", "6102-")) for p in progs
        )
        has_6205 = bool(profile.get("cert_6205")) or ("3222" in allowed_edu) or ("2117" in allowed_edu)
        has_kal = bool(profile.get("cert_kalorifer")) or ("3233" in allowed_edu) or ("2111" in allowed_edu)
        isg = profile.get("isg", "none")
        yds_en = profile.get("yds_en", "none")
        extra_certs = set(profile.get("extra_certs") or [])

        if birth_iso:
            if birth_iso <= "1961-12-16":
                return {"status": "ineligible", "reason": "age_65"}
        elif birth_year < 1961:
            return {"status": "ineligible", "reason": "age_65"}

        missing_docs = []
        warnings = []
        badges = []

        if profile.get("military") == "kacak":
            warnings.append("ASKERLİK UYARISI: Yoklama kaçağı veya bakaya durumda olan adayların ataması yapılmaz (Kılavuz Başvuru Genel Şartları 1/d).")

        for sc in pos["spec"]:
            sq = self.special_quals.get(sc, {"code": sc, "name": sc, "category": "condition", "meta": {}})
            cat = sq.get("category", "condition")
            meta = sq.get("meta", {})

            if cat == "gender":
                req_g = meta.get("gender")
                if gender and gender != req_g:
                    return {"status": "ineligible", "reason": "gender"}
                if not gender:
                    badges.append("Erkek" if req_g == "E" else "Kadın")

            elif cat == "age_max30":
                # 17 Aralık 1996 ve sonrası doğanlar
                if birth_iso:
                    if birth_iso < "1996-12-17":
                        return {"status": "ineligible", "reason": "age_30"}
                else:
                    if birth_year < 1996:
                        return {"status": "ineligible", "reason": "age_30"}
                    if birth_year == 1996:
                        warnings.append(f"{sc}: 17 Aralık 1996 ve sonrasında doğmuş olma şartı vardır (30 yaş sınırı).")
                badges.append("30 Yaş Sınırı")

            elif cat == "age_ogg_armed":
                # 7304: 21 yaş üstü (24 Aralık 2005 ve öncesi) + Silahlı ÖGG
                if birth_iso:
                    if birth_iso > "2005-12-24":
                        return {"status": "ineligible", "reason": "age_21_armed"}
                else:
                    if birth_year > 2005:
                        return {"status": "ineligible", "reason": "age_21_armed"}
                    if birth_year == 2005:
                        warnings.append("7304: 24 Aralık 2005 ve öncesinde doğmuş olma şartı vardır (21 yaş silah ruhsatı şartı).")
                if ogg != "armed":
                    missing_docs.append({"code": "7304", "label": "Silahlı Özel Güvenlik Kimlik Kartı", "fast": False})
                badges.append("Silahlı ÖGG")

            elif cat == "license":
                if not self.has_license_for(sc, ulic):
                    req_cls = meta.get("req", "")
                    missing_docs.append({"code": sc, "label": f"{req_cls} Sınıfı Sürücü Belgesi ({sc})", "fast": False})
                else:
                    badges.append(f"{meta.get('req','')} Ehliyet")

            elif cat == "license_exp":
                if not profile.get("license_5yr"):
                    missing_docs.append({"code": sc, "label": "En Az 5 Yıllık Sürücü Belgesi (6519)", "fast": False})

            elif cat == "cert":
                ckey = meta.get("cert_key", "")
                if ckey == "ogg":
                    if ogg not in ("unarmed", "armed"):
                        missing_docs.append({"code": "6551", "label": "Özel Güvenlik Görevlisi Kimlik Kartı (6551)", "fast": False})
                elif ckey == "bilgisayar_6225":
                    if not has_6225:
                        missing_docs.append({"code": "6225", "label": "MEB Bilgisayar İşletmenliği Sertifikası veya Okul Bilgisayar Dersi Transkripti (6225)", "fast": True})
                elif ckey == "ascilik_6205":
                    if not has_6205:
                        missing_docs.append({"code": "6205", "label": "MEB Onaylı Aşçılık Sertifikası (6205)", "fast": False})
                elif ckey == "kalorifer":
                    if not has_kal:
                        missing_docs.append({"code": sc, "label": f"MEB Kalorifer/Doğalgaz Ateşçiliği Sertifikası ({sc})", "fast": False})
                else:
                    if sc not in extra_certs:
                        missing_docs.append({"code": sc, "label": f"{sq['name']} ({sc})", "fast": False})

            elif cat == "isg":
                req_lvl = meta.get("level", "C")
                rank = {"none": 0, "C": 1, "B": 2, "A": 3}
                if rank.get(isg, 0) < rank.get(req_lvl, 1):
                    missing_docs.append({"code": sc, "label": f"{req_lvl} Sınıfı İş Güvenliği Uzmanlığı Belgesi ({sc})", "fast": False})

            elif cat == "yds":
                lang = meta.get("lang", "")
                req_lvl = meta.get("level", "E")
                order = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1, "none": 0}
                if "İngilizce" in lang:
                    if order.get(yds_en, 0) < order.get(req_lvl, 1):
                        missing_docs.append({"code": sc, "label": f"YDS {req_lvl} Düzeyi İngilizce ({sc})", "fast": False})
                else:
                    if sc not in extra_certs:
                        missing_docs.append({"code": sc, "label": f"YDS {req_lvl} {lang} ({sc})", "fast": False})

            # Always collect work condition badges & warnings
            if meta.get("stay_years"):
                yr = meta["stay_years"]
                badges.append(f"{yr} Yıl Tayin Yok")
                warnings.append(f"{sc}: Atandığın işyerinde/ilde en az {yr} yıl görev yapmadan isteğe bağlı tayin isteyemezsin.")
            if meta.get("shift"):
                if "Vardiya" not in badges:
                    badges.append("Vardiya")
            if meta.get("travel_field"):
                badges.append("Seyahat/Arazi")
            if meta.get("heavy_hazard"):
                badges.append("Ağır/Tehlikeli İş")
            if meta.get("min_height_cm"):
                badges.append(f"Boy ≥ {meta['min_height_cm']}cm")
                warnings.append(f"{sc}: En az 1,70 m boy ve tam teşekküllü Sağlık Kurulu Raporu şartı vardır.")
            if sc == "7348":
                warnings.append("7348 (Destek Personeli): Kurumun Başvurma Özel Şartları bölümündeki görev tanımını (temizlik, şoförlük, garsonluk, aşçılık, bahçıvanlık, gassallık, hastabakıcılık, kalorifercilik) kontrol edin.")

        duty_badges, duty_warns = self.detect_destek_duties(pos)
        for db in duty_badges:
            if db not in badges:
                badges.append(db)
        warnings.extend(duty_warns)

        # Employment status warnings
        if pos["type"] == "KİT SÖZLEŞMELİ PERSONEL":
            badges.append("KİT (3 Yıl Kuralı)")
            if profile.get("is_kit_recent"):
                warnings.append("DİKKAT (KİT 3 Yıl Yasağı): 1/1/2024 sonrası KİT pozisyonuna yerleştiysen, öğrenimle ihraz edilen farklı ünvan hariç 3 yıl dolmadan ataman yapılmaz!")
        elif pos["type"] == "SÖZLEŞMELİ PERSONEL" and profile.get("is_4b"):
            warnings.append("DİKKAT (4/B Kuralı): Halen 4/B sözleşmeli personelsen, aynı ünvanlı sözleşmeli pozisyona yerleşirsen ataman yapılmaz!")

        est = self.estimate_chance(pos, float(profile.get("score") or 77.0))

        if missing_docs:
            # Deduplicate missing docs by code
            seen = set()
            uniq_docs = []
            for d in missing_docs:
                if d["code"] not in seen:
                    seen.add(d["code"])
                    uniq_docs.append(d)
            return {
                "status": "unlockable",
                "missing_docs": uniq_docs,
                "warnings": warnings,
                "badges": badges,
                "chance": est
            }

        return {
            "status": "eligible",
            "missing_docs": [],
            "warnings": warnings,
            "badges": badges,
            "chance": est
        }

    def estimate_chance(self, pos: Dict[str, Any], score: float) -> Dict[str, Any]:
        """
        Heuristic closing score band estimator calibrated to KPSS Ön Lisans trends.
        """
        edu = pos["edu"]
        spec = set(pos["spec"])

        if self.level == "orta":
            # Ortaöğretim (Tablo-1): geçmiş taban verisi eklenmedi, kaba kontenjan/şehir/statü tahmini
            if self.any_edu in edu:
                if pos["title"] in ("DESTEK PERSONELİ", "HİZMETLİ", "GARSON"):
                    base = 79.0
                elif pos["title"] == "ŞOFÖR":
                    base = 76.5
                else:
                    base = 81.0
            else:
                tot_q = sum(self.edu_quota_totals.get(e, 1) for e in edu)
                base = 77.5 if tot_q >= 30 else (79.0 if tot_q >= 10 else 80.5)
        elif self.any_edu in edu:
            if "6551" in spec:
                base = 73.8
            elif any(c in spec for c in ("6510", "6514", "6516", "6517")):
                base = 72.8
            elif pos["title"] in ("HİZMETLİ", "DESTEK PERSONELİ"):
                base = 78.2
            else:
                base = 84.5
        elif any(e in HIGH_VOLUME_EDU_CODES for e in edu):
            base = 76.2
        elif any(e in BROAD_EDU_CODES for e in edu):
            base = 82.0
        else:
            tot_q = sum(self.edu_quota_totals.get(e, 1) for e in edu)
            if tot_q >= 30:
                base = 78.0
            elif tot_q >= 10:
                base = 80.2
            else:
                base = 82.0

        # Employment type modifier
        if pos["type"] == "MEMUR":
            if pos["sclass"] == "YH":
                base += 1.2
            else:
                base += 2.8
        elif pos["type"] == "KİT SÖZLEŞMELİ PERSONEL":
            base += 1.6

        # City modifier
        if pos["city"] in BIG_CITIES:
            base += 2.0
        elif pos["city"] in REMOTE_CITIES:
            base -= 2.4

        # Quota modifier
        q = pos["quota"]
        if q >= 10:
            base -= 2.2
        elif q >= 5:
            base -= 1.4
        elif q >= 2:
            base -= 0.6
        if self.level == "orta" and q >= 20:
            base -= 1.5

        # Hard conditions modifier
        if "7376" in spec: # Yer altı maden
            base -= 3.0
        if "6516" in spec and "6510" in spec: # G + C ehliyet iş makinası
            base -= 3.5
        if "7300" in spec or "7248" in spec:
            base -= 0.6
        if "7257" in spec:
            base -= 0.5
        if "1103" in spec: # Kadın kontenjanı genelde az olduğu için hafif yüksek kapatabilir
            base += 0.6

        est_min = round(max(64.0, base - 1.8), 1)
        est_max = round(min(95.0, base + 2.2), 1)
        diff = score - base

        if diff >= 2.2:
            tier, label, rank = "yuksek", "Yüksek", 4
        elif diff >= -0.8:
            tier, label, rank = "orta", "Orta", 3
        elif diff >= -3.8:
            tier, label, rank = "dusuk", "Düşük", 2
        else:
            tier, label, rank = "cokdusuk", "Çok Düşük", 1

        # Strategy desirability score (higher = should be placed HIGHER in preference list!)
        desirability = 0.0
        if pos["type"] == "MEMUR":
            desirability += 30 if pos["sclass"] != "YH" else 14
        elif pos["type"] == "KİT SÖZLEŞMELİ PERSONEL":
            desirability += 22
        else:
            desirability += 15

        if self.any_edu not in edu:
            desirability += 18  # Own profession bonus!
        if pos["title"] in ("DESTEK PERSONELİ", "HİZMETLİ"):
            desirability -= 12
        if pos["city"] in BIG_CITIES:
            desirability += 5
        elif pos["city"] in REMOTE_CITIES:
            desirability -= 3
        desirability += base * 0.4

        return {
            "tier": tier,
            "label": label,
            "rank": rank,
            "est_band": f"{est_min:.1f} – {est_max:.1f}",
            "est_mid": round(base, 2),
            "desirability": round(desirability, 2)
        }

    def analyze_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        eligible = []
        unlockable = []
        for pos in self.positions:
            ev = self.evaluate_position(pos, profile)
            if ev["status"] == "eligible":
                eligible.append({"pos": pos, "eval": ev})
            elif ev["status"] == "unlockable":
                unlockable.append({"pos": pos, "eval": ev})

        # Group unlockable by missing document combinations
        doc_groups: Dict[str, Dict[str, Any]] = {}
        for item in unlockable:
            for d in item["eval"]["missing_docs"]:
                dc = d["code"]
                if dc not in doc_groups:
                    doc_groups[dc] = {
                        "code": dc,
                        "label": d["label"],
                        "fast": d["fast"],
                        "positions": 0,
                        "quota": 0
                    }
                doc_groups[dc]["positions"] += 1
                doc_groups[dc]["quota"] += item["pos"]["quota"]

        return {
            "eligible": eligible,
            "unlockable": unlockable,
            "doc_groups": sorted(doc_groups.values(), key=lambda x: (-x["quota"], -x["positions"])),
            "total_eligible_positions": len(eligible),
            "total_eligible_quota": sum(x["pos"]["quota"] for x in eligible),
            "total_unlockable_positions": len(unlockable),
            "total_unlockable_quota": sum(x["pos"]["quota"] for x in unlockable),
        }
