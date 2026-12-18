import json
import os
import re
import sys
import time
import pathlib
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple

BASE_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from engine import KPSSEngine, norm_tr, COMPUTER_PROG_CODES

CONFIG_PATH = BASE_DIR / "config.json"
USERS_DB_PATH = BASE_DIR / "users_state.json"


def is_computer_prog_any(code: str) -> bool:
    return (code in COMPUTER_PROG_CODES) or code.startswith(("6006-", "6102-"))


class UserStore:
    def __init__(self, path: pathlib.Path, engine: KPSSEngine):
        self.path = path
        self.engine = engine
        self.data: Dict[str, Dict[str, Any]] = {}
        self.load()

    def _normalize_user(self, u: Dict[str, Any]) -> Dict[str, Any]:
        def_p = self.engine.default_profile()
        merged = dict(def_p)
        merged.update(u.get("profile") or {})
        u["profile"] = merged
        u.setdefault("level", "onlisans")
        if u["level"] not in ("onlisans", "orta"):
            u["level"] = "onlisans"
        u.setdefault("basket", [])
        u.setdefault("orta_programs", ["9008-0"])
        u.setdefault("orta_score", 77.0)
        u.setdefault("orta_imam_hatip", False)
        u.setdefault("orta_basket", [])
        u.setdefault("filter_type", "ALL")
        u.setdefault("sort_mode", "strategy")
        u.setdefault("city_filter", "")
        u.setdefault("awaiting", "")
        u.setdefault("wizard_step", 0)
        return u

    def load(self):
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                for uid, u in raw.items():
                    self._normalize_user(u)
                self.data = raw
            except Exception:
                self.data = {}

    def save(self):
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    def get(self, user_id: int) -> Dict[str, Any]:
        uid = str(user_id)
        if uid not in self.data:
            self.data[uid] = self._normalize_user({
                "level": "onlisans",
                "profile": self.engine.default_profile(),
                "basket": [],
                "orta_programs": ["9008-0"],
                "orta_score": 77.0,
                "orta_imam_hatip": False,
                "orta_basket": [],
            })
        else:
            self._normalize_user(self.data[uid])
        return self.data[uid]


class KPSSBotHandler:
    """
    Dual-Level (Ön Lisans Tablo-2 KPSSP93 & Ortaöğretim Tablo-1 KPSSP94) Telegram Bot Handler
    with full Personal Info Add/Edit/Delete Center, Step-by-Step Setup Wizard,
    ÖSYM AİS Auto-Parser (YÖKSİS + e-Okul Alan/Dal), and Separate Code/Place Basket Copy.
    """
    def __init__(self, engine: KPSSEngine, store: UserStore, webapp_url: str = "", eng_orta: Optional[KPSSEngine] = None):
        self.eng_on = engine
        self.eng_orta = eng_orta or KPSSEngine(level="orta")
        self.engines = {"onlisans": self.eng_on, "orta": self.eng_orta}
        self.store = store
        self.webapp_url = webapp_url.strip()

        self.pos_by_id_on = {p["id"]: p for p in self.eng_on.positions}
        self.pos_by_id_orta = {p["id"]: p for p in self.eng_orta.positions}

        all_cities = set(self.eng_on.db["meta"]["cities"]) | set(self.eng_orta.db["meta"]["cities"])
        self.city_map = {norm_tr(c): c for c in all_cities}

        # Group Ortaöğretim programs by 4-digit Alan code
        self.orta_alan_map: Dict[str, List[Tuple[str, str]]] = {}
        for full_code, full_name in self.eng_orta.programs.items():
            alan = full_code.split("-")[0]
            self.orta_alan_map.setdefault(alan, []).append((full_code, full_name))

    # ---------------- LEVEL & PROFILE HELPERS ----------------
    def is_orta(self, u: Dict[str, Any]) -> bool:
        return u.get("level") == "orta"

    def cur_engine(self, u: Dict[str, Any]) -> KPSSEngine:
        return self.eng_orta if self.is_orta(u) else self.eng_on

    def cur_pos_map(self, u: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        return self.pos_by_id_orta if self.is_orta(u) else self.pos_by_id_on

    def cur_progs(self, u: Dict[str, Any]) -> List[str]:
        return u.get("orta_programs") or [] if self.is_orta(u) else (u["profile"].get("programs") or [])

    def set_cur_progs(self, u: Dict[str, Any], progs: List[str]):
        if self.is_orta(u):
            u["orta_programs"] = progs
        else:
            u["profile"]["programs"] = progs

    def cur_score(self, u: Dict[str, Any]) -> float:
        if self.is_orta(u):
            return float(u.get("orta_score") or 77.0)
        return float(u["profile"].get("score") or 77.0)

    def set_cur_score(self, u: Dict[str, Any], val: float):
        if self.is_orta(u):
            u["orta_score"] = val
        else:
            u["profile"]["score"] = val

    def cur_basket(self, u: Dict[str, Any]) -> List[str]:
        return u["orta_basket"] if self.is_orta(u) else u["basket"]

    def set_cur_basket(self, u: Dict[str, Any], arr: List[str]):
        if self.is_orta(u):
            u["orta_basket"] = arr
        else:
            u["basket"] = arr

    def effective_profile(self, u: Dict[str, Any], level: Optional[str] = None) -> Dict[str, Any]:
        lvl = level or u.get("level", "onlisans")
        eff = dict(u["profile"])
        if lvl == "orta":
            eff["programs"] = list(u.get("orta_programs") or [])
            eff["score"] = float(u.get("orta_score") or 77.0)
            eff["imam_hatip"] = bool(u.get("orta_imam_hatip"))
        else:
            eff["imam_hatip"] = False
        return eff

    def level_switch_row(self, u: Dict[str, Any]) -> List[Dict[str, str]]:
        orta = self.is_orta(u)
        return [
            {"text": f"{'✅ ' if not orta else ''}🎓 Ön Lisans (P93)", "callback_data": "setlvl:onlisans"},
            {"text": f"{'✅ ' if orta else ''}🏫 Ortaöğretim (P94)", "callback_data": "setlvl:orta"},
        ]

    # ---------------- FORMATTING HELPERS ----------------
    def format_progs(self, u: Dict[str, Any], progs: Optional[List[str]] = None) -> str:
        eng = self.cur_engine(u)
        plist = progs if progs is not None else self.cur_progs(u)
        extra_ih = " + <b>İmam Hatip (2049)</b>" if (self.is_orta(u) and u.get("orta_imam_hatip")) else ""
        if not plist:
            return ("🕌 <b>İmam Hatip (2049)</b>" if extra_ih else "⚠️ <i>Henüz seçilmedi</i>")
        return ", ".join(f"<b>{c}</b> ({eng.programs.get(c, c)})" for c in plist) + extra_ih

    def format_birth(self, prof: Dict[str, Any]) -> str:
        bd = (prof.get("birth_date") or "").strip()
        if bd:
            return bd
        return str(prof.get("birth_year") or 2002)

    def profile_summary_text(self, u: Dict[str, Any]) -> str:
        orta = self.is_orta(u)
        eng = self.cur_engine(u)
        eff = self.effective_profile(u)
        progs = eff.get("programs") or []
        name_line = f"👋 Merhaba <b>{eff['full_name']}</b>!\n" if eff.get("full_name") else ""
        g_map = {"E": "Erkek", "K": "Kadın", "": "Belirtilmedi"}
        ogg_map = {"none": "Yok", "unarmed": "Silahsız (6551)", "armed": "Silahlı (6551+7304)"}
        lics = ", ".join(eff.get("licenses") or []) or "Yok"
        if eff.get("license_5yr"):
            lics += " (5+ yıl)"

        certs = []
        if eff.get("cert_6225") or any(is_computer_prog_any(c) for c in progs):
            certs.append("6225 Bilgisayar")
        if eff.get("cert_6205"):
            certs.append("6205 Aşçılık")
        if eff.get("cert_kalorifer"):
            certs.append("Kalorifer")
        if eff.get("isg", "none") != "none":
            certs.append(f"İSG-{eff['isg']}")
        if eff.get("yds_en", "none") != "none":
            certs.append(f"YDS İng-{eff['yds_en']}")
        for ec in (eff.get("extra_certs") or []):
            certs.append(f"Kod-{ec}")

        pref_c = eff.get("pref_cities") or []
        city_info = (", ".join(pref_c) + (" [Filtre Aktif]" if eff.get("only_pref_cities") else "")) if pref_c else "Tüm Türkiye"
        if eff.get("home_city"):
            city_info = f"{eff['home_city']} (Tercih: {city_info})"

        res = eng.analyze_profile(eff)
        bsk = self.cur_basket(u)
        lvl_hdr = "🏫 <b>KPSS-2026/2 Ortaöğretim (Lise · Tablo-1) Robotu</b>" if orta else "🎯 <b>KPSS-2026/2 Ön Lisans (Tablo-2) Tercih Robotu</b>"
        edu_lbl = "🏫 <b>Lise Alan/Dal:</b>" if orta else "🎓 <b>Bölüm:</b>"

        return (
            f"{lvl_hdr}\n"
            f"{name_line}"
            "⏳ <i>Son Tercih: 24 Aralık 2026, 23:59</i>\n\n"
            f"{edu_lbl} {self.format_progs(u, progs)}\n"
            + (f"🏛️ <b>Okul / Mezuniyet:</b> {eff.get('university') or '-'} · {eff.get('grad_date') or '-'}\n" if (eff.get("university") or eff.get("grad_date")) else "")
            + f"👤 <b>Cinsiyet / Doğum:</b> {g_map.get(eff.get('gender',''), 'Belirtilmedi')} · {self.format_birth(eff)}\n"
            f"📊 <b>{eng.score_type} Puanı:</b> <b>{eff.get('score', 77.0)}</b>"
            + (f" (Sıralama: {eff['ranking']})" if eff.get("ranking") else "") + "\n"
            f"📍 <b>Şehir:</b> {city_info}\n"
            f"🚗 <b>Ehliyet:</b> {lics} | 🛡️ <b>ÖGG:</b> {ogg_map.get(eff.get('ogg','none'))}\n"
            f"📜 <b>Belgeler:</b> {', '.join(certs) or 'Yok'}\n\n"
            f"✅ <b>Tam Uygun:</b> <b>{res['total_eligible_positions']}</b> kadro (<b>{res['total_eligible_quota']}</b> kontenjan)\n"
            f"🔑 <b>Belgeyle Açılacak:</b> +{res['total_unlockable_positions']} kadro (+{res['total_unlockable_quota']} kontenjan)\n"
            f"📋 <b>Tercih Sepetin:</b> <b>{len(bsk)}/30</b>\n\n"
            "💡 <i>Üstteki butonlarla <b>Ön Lisans ↔ Ortaöğretim</b> arasında geçiş yapabilir veya <b>📝 Bilgilerim</b>'den profilini düzenleyebilirsin!</i>"
        )

    def main_menu_kb(self, u: Dict[str, Any]) -> Dict[str, Any]:
        eng = self.cur_engine(u)
        res = eng.analyze_profile(self.effective_profile(u))
        bsk = self.cur_basket(u)
        orta = self.is_orta(u)
        rows = []
        if self.webapp_url.startswith("https://"):
            url = self.webapp_url + ("?lvl=orta" if orta and "?" not in self.webapp_url else "")
            rows.append([{"text": "🌐 Görsel Tercih Robotunu Aç (Mini App)", "web_app": {"url": url}}])
        rows.append(self.level_switch_row(u))
        rows.extend([
            [
                {"text": "📝 Bilgilerim (Ekle / Düzenle)", "callback_data": "info_hub"}
            ],
            [
                {"text": f"🎯 Uygun Kadrolar ({res['total_eligible_positions']})", "callback_data": "elig:0"},
                {"text": f"🔑 Belge Fırsatları ({res['total_unlockable_positions']})", "callback_data": "unlock:0"}
            ],
            [
                {"text": f"📋 Sepetim ({len(bsk)}/30)", "callback_data": "basket"},
                {"text": "✨ İlk 30'u Doldur", "callback_data": "autofill"}
            ],
            [
                {"text": "🏫 Lise Alan/Dal Seç" if orta else "🎓 Hızlı Bölüm Seç", "callback_data": "ask_prog"},
                {"text": "🔍 Kod / Şehir Ara", "callback_data": "ask_search"}
            ],
            [
                {"text": "🛡️ Kritik Kurallar & Puan Kalkanı", "callback_data": "rules"}
            ]
        ])
        return {"inline_keyboard": rows}

    # ---------------- BİLGİLERİM & DÜZENLEME MERKEZİ ----------------
    def info_hub_view(self, u: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        orta = self.is_orta(u)
        eng = self.cur_engine(u)
        p = u["profile"]
        progs = self.cur_progs(u)
        sc = self.cur_score(u)

        g_map = {"E": "Erkek", "K": "Kadın", "": "➕ Eklenmedi"}
        ogg_map = {"none": "Yok", "unarmed": "Silahsız (6551)", "armed": "Silahlı (6551+7304)"}
        mil_map = {"": "➕ Eklenmedi", "tecilli": "Tecilli", "yapti": "Yaptı", "muaf": "Muaf", "askerde": "Askerde", "kacak": "⚠️ Yoklama Kaçağı/Bakaya"}
        lics = ", ".join(p.get("licenses") or []) or "Yok"
        if p.get("license_5yr"):
            lics += " (5+ Yıllık)"

        certs = []
        if p.get("cert_6225") or any(is_computer_prog_any(c) for c in progs):
            certs.append("6225 Bilgisayar")
        if p.get("cert_6205"):
            certs.append("6205 Aşçılık")
        if p.get("cert_kalorifer"):
            certs.append("Kalorifer")
        for ec in (p.get("extra_certs") or []):
            certs.append(f"Kod:{ec}")

        pref_c = p.get("pref_cities") or []
        pref_str = (", ".join(pref_c) + (" (Sadece bu iller)" if p.get("only_pref_cities") else " (Öncelikli)")) if pref_c else "Tüm Türkiye"
        lvl_txt = "Ortaöğretim / Lise (Tablo-1 · KPSSP94)" if orta else "Ön Lisans (Tablo-2 · KPSSP93)"

        txt = (
            "📝 <b>Kayıtlı Bilgilerim & Düzenleme Merkezi</b>\n"
            f"📌 <b>Aktif Düzey:</b> <b>{lvl_txt}</b>\n"
            "<i>Değiştirmek veya eklemek istediğin bilginin butonuna dokun:</i>\n\n"
            f"1️⃣ <b>Ad Soyad:</b> {p.get('full_name') or '<i>➕ Eklenmedi</i>'}\n"
            f"2️⃣ <b>Cinsiyet:</b> {g_map.get(p.get('gender',''), '➕ Eklenmedi')}\n"
            f"3️⃣ <b>Doğum Tarihi:</b> {self.format_birth(p)}\n"
            f"4️⃣ <b>{'Lise Alan/Dalı' if orta else 'Ön Lisans Bölümü'}:</b> {self.format_progs(u, progs)}\n"
            f"5️⃣ <b>Okul / Üniversite:</b> {p.get('university') or '<i>➕ Eklenmedi</i>'}\n"
            f"6️⃣ <b>Mezuniyet Tarihi / Notu:</b> {p.get('grad_date') or '-'} / {p.get('gpa') or '-'}\n"
            f"7️⃣ <b>{eng.score_type} Puanı / Sıralama:</b> <b>{sc}</b> / {p.get('ranking') or '-'}\n"
            f"8️⃣ <b>Yaşadığı İl / Tercih İlleri:</b> {p.get('home_city') or '-'} / {pref_str}\n"
            f"9️⃣ <b>Ehliyet:</b> {lics}\n"
            f"🔟 <b>ÖGG / Sertifikalar:</b> {ogg_map.get(p.get('ogg','none'))} · {', '.join(certs) or 'Ek sertifika yok'}\n"
            f"🌐 <b>YDS İngilizce / İSG:</b> YDS: {p.get('yds_en') if p.get('yds_en')!='none' else 'Yok'} · İSG: {p.get('isg') if p.get('isg')!='none' else 'Yok'}\n"
            f"🪖 <b>Askerlik / Çalışma:</b> {mil_map.get(p.get('military',''), '-')} · 4/B: {'Evet' if p.get('is_4b') else 'Hayır'} · KİT(2024+): {'Evet' if p.get('is_kit_recent') else 'Hayır'}\n"
            f"🗒️ <b>Kişisel Notum:</b> {p.get('note') or '<i>➕ Eklenmedi</i>'}"
        )

        kb = {"inline_keyboard": [
            self.level_switch_row(u),
            [
                {"text": "✏️ Ad Soyad", "callback_data": "ed:name"},
                {"text": "⚧️ Cinsiyet", "callback_data": "ed:gender"},
                {"text": "🎂 Doğum Tarihi", "callback_data": "ed:birth"}
            ],
            [
                {"text": "🏫 Alan/Dal Seç" if orta else "🎓 Bölüm Ekle/Değiştir", "callback_data": "ed:progs"},
                {"text": "🏛️ Okul & Mezuniyet", "callback_data": "ed:school"}
            ],
            [
                {"text": "📊 Puan & Sıralama", "callback_data": "ed:score"},
                {"text": "📍 Şehir Bilgilerim", "callback_data": "ed:cities"}
            ],
            [
                {"text": "🚗 Ehliyetlerim", "callback_data": "ed:lic"},
                {"text": "🛡️ ÖGG & Sertifikalar", "callback_data": "ed:certs"}
            ],
            [
                {"text": "🌐 YDS & İSG", "callback_data": "ed:ydsisg"},
                {"text": "🪖 Askerlik & 4B/KİT", "callback_data": "ed:workmil"}
            ],
            [
                {"text": "🗒️ Kişisel Not Ekle / Düzenle", "callback_data": "ed:note"}
            ],
            [
                {"text": "🧙‍♂️ Adım Adım Doldur", "callback_data": "wiz:start"},
                {"text": "⚡ ÖSYM AİS Metni Yapıştır", "callback_data": "ed:ais_paste"}
            ],
            [
                {"text": "🗑️ Bilgileri Sıfırla", "callback_data": "ed:reset_ask"},
                {"text": "🏠 Ana Menü", "callback_data": "menu"}
            ]
        ]}
        return txt, kb

    def sub_editor_view(self, u: Dict[str, Any], section: str) -> Tuple[str, Dict[str, Any]]:
        orta = self.is_orta(u)
        eng = self.cur_engine(u)
        p = u["profile"]

        if section == "gender":
            g = p.get("gender", "")
            txt = f"⚧️ <b>Cinsiyet Seçimi</b>\nMevcut: <b>{ {'E':'Erkek','K':'Kadın','':'Belirtilmedi'}[g] }</b>\n<i>(Kılavuzdaki 1101 Erkek ve 1103 Kadın özel şartlı kadroları doğru filtrelemek için kullanılır.)</i>"
            kb = {"inline_keyboard": [
                [
                    {"text": f"{'✅ ' if g=='E' else ''}Erkek", "callback_data": "setg:E"},
                    {"text": f"{'✅ ' if g=='K' else ''}Kadın", "callback_data": "setg:K"},
                    {"text": f"{'✅ ' if g=='' else ''}Fark Etmez", "callback_data": "setg:"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        if section == "progs":
            progs = self.cur_progs(u)
            if orta:
                txt = (
                    "🏫 <b>Ortaöğretim (Lise) Mezuniyet Alan & Dalı Düzenle</b>\n"
                    f"Mevcut: {self.format_progs(u, progs)}\n\n"
                    "• Anadolu, Fen, Düz veya Açık Öğretim Lisesi mezunuysan <b>9008-0 (ALANI YOK)</b> seçmelisin (tüm 2001 kadrolarını açar).\n"
                    "• Meslek lisesi mezunuysan tam <b>Alan ve Dalını</b> seçmelisin.\n"
                    "• İmam Hatip Lisesi mezunuysan (Fen ve Sosyal Bilimler programı dahil) aşağıdaki <b>2049</b> butonunu açabilirsin."
                )
            else:
                txt = (
                    "🎓 <b>Ön Lisans Mezuniyet Bölümü Düzenle</b>\n"
                    f"Mevcut Bölüm(ler): {self.format_progs(u, progs)}\n\n"
                    "• Tek diploman varsa <b>1. Bölümü Değiştir</b>'e bas.\n"
                    "• İki ayrı ön lisans diploman varsa <b>2. Bölüm Ekle</b>'ye bas."
                )
            rows = [
                [
                    {"text": "🔄 Alan/Dal Değiştir" if orta else "🔄 1. Bölümü Değiştir", "callback_data": "ask_prog"},
                    {"text": "➕ 2. Alan/Bölüm Ekle", "callback_data": "ask_prog_add"}
                ]
            ]
            if orta:
                ih = bool(u.get("orta_imam_hatip"))
                rows.append([{"text": f"{'✅ ' if ih else '⬜ '}🕌 İmam Hatip Lisesi Mezunuyum (2049)", "callback_data": "t_ih"}])
            for c in progs:
                rows.append([{"text": f"❌ Kaldır: {c} - {eng.programs.get(c, c)}", "callback_data": f"rmprog:{c}"}])
            rows.append([{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}])
            return txt, {"inline_keyboard": rows}

        if section == "school":
            txt = (
                "🏫 <b>Okul / Üniversite & Mezuniyet Bilgileri</b>\n\n"
                f"• Okul / Üniversite: <b>{p.get('university') or 'Eklenmedi'}</b>\n"
                f"• Mezuniyet Tarihi: <b>{p.get('grad_date') or 'Eklenmedi'}</b> <i>(Eşit puanda önce mezun olan yerleşir)</i>\n"
                f"• Diploma Notu: <b>{p.get('gpa') or 'Eklenmedi'}</b>"
            )
            kb = {"inline_keyboard": [
                [
                    {"text": "🏫 Okul/Üniversite Yaz", "callback_data": "aw:university"},
                    {"text": "📅 Mezuniyet Tarihi", "callback_data": "aw:grad_date"}
                ],
                [
                    {"text": "📈 Diploma Notu Yaz", "callback_data": "aw:gpa"},
                    {"text": "🧹 Okul Bilgisini Temizle", "callback_data": "clr:school"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        if section == "score":
            txt = (
                "📊 <b>KPSS Puanı & Sıralama Düzenle</b>\n\n"
                f"• {eng.score_type} Puanın: <b>{self.cur_score(u)}</b>\n"
                f"• Başarı Sıralaman: <b>{p.get('ranking') or 'Eklenmedi'}</b>"
            )
            kb = {"inline_keyboard": [
                [
                    {"text": f"📊 {eng.score_type} Puanı Gir", "callback_data": "aw:score"},
                    {"text": "🏅 Sıralama Gir", "callback_data": "aw:ranking"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        if section == "cities":
            pref = p.get("pref_cities") or []
            only = bool(p.get("only_pref_cities"))
            txt = (
                "📍 <b>Şehir Bilgilerim & İl Tercihlerim</b>\n\n"
                f"• Yaşadığım İl: <b>{p.get('home_city') or 'Eklenmedi'}</b>\n"
                f"• Tercih İllerim: <b>{', '.join(pref) if pref else 'Tüm Türkiye (81 İl)'}</b>\n"
                f"• Sadece Tercih İllerimi Göster: <b>{'Açık ✅' if (pref and only) else 'Kapalı (Tüm Türkiye görünür)'}</b>"
            )
            rows = [
                [
                    {"text": "🏠 Yaşadığım İli Yaz", "callback_data": "aw:home_city"},
                    {"text": "🗺️ Tercih İlleri Yaz", "callback_data": "aw:pref_cities"}
                ]
            ]
            if pref:
                rows.append([
                    {"text": f"{'✅ ' if only else ''}Sadece Bu İlleri Filtrele", "callback_data": "tbool_cityfilter"},
                    {"text": "🌍 Tüm Türkiye Yap", "callback_data": "clr:pref_cities"}
                ])
            rows.append([{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}])
            return txt, {"inline_keyboard": rows}

        if section == "lic":
            lics = set(p.get("licenses") or [])
            txt = (
                "🚗 <b>Sürücü Belgesi (Ehliyet) Düzenle</b>\n"
                f"Seçili Ehliyetlerin: <b>{', '.join(sorted(lics)) or 'Yok'}</b>\n"
                f"5+ Yıllık Deneyim (6519): <b>{'Evet ✅' if p.get('license_5yr') else 'Hayır'}</b>\n\n"
                "<i>Not: Kılavuz 3.7 gereği üst sınıf ehliyetin (ör: DE, CE, D, C) alt sınıfları otomatik karşıladığı sistemde tanımlıdır.</i>"
            )
            kb = {"inline_keyboard": [
                [
                    {"text": f"{'✅ ' if 'B' in lics else ''}B", "callback_data": "tlic:B"},
                    {"text": f"{'✅ ' if 'BE' in lics else ''}BE", "callback_data": "tlic:BE"},
                    {"text": f"{'✅ ' if 'C' in lics else ''}C", "callback_data": "tlic:C"},
                    {"text": f"{'✅ ' if 'CE' in lics else ''}CE", "callback_data": "tlic:CE"}
                ],
                [
                    {"text": f"{'✅ ' if 'D' in lics else ''}D", "callback_data": "tlic:D"},
                    {"text": f"{'✅ ' if 'DE' in lics else ''}DE", "callback_data": "tlic:DE"},
                    {"text": f"{'✅ ' if 'G' in lics else ''}G (İş Mak.)", "callback_data": "tlic:G"},
                    {"text": f"{'✅ ' if 'A' in lics else ''}A/A2", "callback_data": "tlic:A"}
                ],
                [
                    {"text": f"{'✅ ' if p.get('license_5yr') else ''}5+ Yıllık Ehliyet (6519)", "callback_data": "tbool_sub:license_5yr:lic"},
                    {"text": "🧹 Ehliyet Yok", "callback_data": "clr:lic"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        if section == "certs":
            ogg = p.get("ogg", "none")
            extras = ", ".join(p.get("extra_certs") or []) or "Yok"
            txt = (
                "🛡️ <b>Özel Güvenlik & Sertifikalarım</b>\n"
                "⚠️ <i>Sadece 24 Aralık 2026 itibarıyla elinde olan belgeleri işaretle!</i>\n\n"
                f"• Özel Güvenlik Kartı: <b>{ {'none':'Yok','unarmed':'Silahsız (6551)','armed':'Silahlı (6551+7304)'}[ogg] }</b>\n"
                f"• 6225 Bilgisayar Dersi / Sertifikası: <b>{'Var ✅' if p.get('cert_6225') else 'Yok'}</b>\n"
                f"• 6205 MEB Aşçılık Sertifikası: <b>{'Var ✅' if p.get('cert_6205') else 'Yok'}</b>\n"
                f"• 6251/6297 Kalorifer Ateşçiliği: <b>{'Var ✅' if p.get('cert_kalorifer') else 'Yok'}</b>\n"
                f"• Ek Özel Nitelik Kodları (7xxx): <b>{extras}</b>"
            )
            kb = {"inline_keyboard": [
                [
                    {"text": f"{'✅ ' if ogg=='none' else ''}ÖGG Yok", "callback_data": "setogg:none"},
                    {"text": f"{'✅ ' if ogg=='unarmed' else ''}Silahsız ÖGG", "callback_data": "setogg:unarmed"},
                    {"text": f"{'✅ ' if ogg=='armed' else ''}Silahlı ÖGG", "callback_data": "setogg:armed"}
                ],
                [
                    {"text": f"{'✅ ' if p.get('cert_6225') else ''}💻 6225 Bilgisayar Dersi/Sert.", "callback_data": "tbool_sub:cert_6225:certs"}
                ],
                [
                    {"text": f"{'✅ ' if p.get('cert_6205') else ''}🍳 6205 Aşçılık", "callback_data": "tbool_sub:cert_6205:certs"},
                    {"text": f"{'✅ ' if p.get('cert_kalorifer') else ''}🔥 Kalorifer", "callback_data": "tbool_sub:cert_kalorifer:certs"}
                ],
                [
                    {"text": "➕ 4 Haneli Ek Belge Kodu Ekle", "callback_data": "aw:extra_cert"},
                    {"text": "🧹 Ek Kodları Sil", "callback_data": "clr:extra_certs"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        if section == "ydsisg":
            yds = p.get("yds_en", "none")
            isg = p.get("isg", "none")
            txt = (
                "🌐 <b>YDS İngilizce & İSG Uzmanlığı Düzenle</b>\n\n"
                f"• YDS İngilizce Düzeyi: <b>{yds if yds!='none' else 'Yok'}</b>\n"
                f"• İş Güvenliği Uzmanlığı (İSG): <b>{isg + ' Sınıfı' if isg!='none' else 'Yok'}</b>"
            )
            kb = {"inline_keyboard": [
                [
                    {"text": f"{'✅ ' if yds=='none' else ''}YDS Yok", "callback_data": "setyds:none"},
                    {"text": f"{'✅ ' if yds=='E' else ''}E", "callback_data": "setyds:E"},
                    {"text": f"{'✅ ' if yds=='D' else ''}D", "callback_data": "setyds:D"},
                    {"text": f"{'✅ ' if yds=='C' else ''}C", "callback_data": "setyds:C"},
                    {"text": f"{'✅ ' if yds=='B' else ''}B", "callback_data": "setyds:B"},
                    {"text": f"{'✅ ' if yds=='A' else ''}A", "callback_data": "setyds:A"}
                ],
                [
                    {"text": f"{'✅ ' if isg=='none' else ''}İSG Yok", "callback_data": "setisg:none"},
                    {"text": f"{'✅ ' if isg=='C' else ''}C Sınıfı", "callback_data": "setisg:C"},
                    {"text": f"{'✅ ' if isg=='B' else ''}B Sınıfı", "callback_data": "setisg:B"},
                    {"text": f"{'✅ ' if isg=='A' else ''}A Sınıfı", "callback_data": "setisg:A"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        if section == "workmil":
            mil = p.get("military", "")
            txt = (
                "🪖 <b>Askerlik & Mevcut Çalışma Durumu</b>\n\n"
                f"• Askerlik Durumu: <b>{mil or 'Belirtilmedi'}</b>\n"
                f"• Halen 4/B Sözleşmeli Personel misin?: <b>{'Evet' if p.get('is_4b') else 'Hayır'}</b>\n"
                f"• 1/1/2024 Sonrası KİT'e Yerleştin mi?: <b>{'Evet' if p.get('is_kit_recent') else 'Hayır'}</b>"
            )
            kb = {"inline_keyboard": [
                [
                    {"text": f"{'✅ ' if mil=='tecilli' else ''}Tecilli", "callback_data": "setmil:tecilli"},
                    {"text": f"{'✅ ' if mil=='yapti' else ''}Yaptı", "callback_data": "setmil:yapti"},
                    {"text": f"{'✅ ' if mil=='muaf' else ''}Muaf", "callback_data": "setmil:muaf"},
                    {"text": f"{'✅ ' if mil=='askerde' else ''}Askerde", "callback_data": "setmil:askerde"}
                ],
                [
                    {"text": f"{'⚠️ ' if mil=='kacak' else ''}Yoklama Kaçağı / Bakaya", "callback_data": "setmil:kacak"}
                ],
                [
                    {"text": f"{'✅ ' if p.get('is_4b') else '⬜ '}Halen 4/B Sözleşmeliyim", "callback_data": "tbool_sub:is_4b:workmil"}
                ],
                [
                    {"text": f"{'✅ ' if p.get('is_kit_recent') else '⬜ '}2024+ KİT'e Yerleştim", "callback_data": "tbool_sub:is_kit_recent:workmil"}
                ],
                [{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]
            ]}
            return txt, kb

        return self.info_hub_view(u)

    @staticmethod
    def tr_title(s: str) -> str:
        low_map = str.maketrans({"İ": "i", "I": "ı", "Ğ": "ğ", "Ü": "ü", "Ş": "ş", "Ö": "ö", "Ç": "ç"})
        up_map = {"i": "İ", "ı": "I", "ğ": "Ğ", "ü": "Ü", "ş": "Ş", "ö": "Ö", "ç": "Ç"}
        words = s.translate(low_map).lower().split()
        out = []
        for w in words:
            first = up_map.get(w[0], w[0].upper())
            out.append(first + w[1:])
        return " ".join(out)

    # ---------------- ÖSYM AİS METNİ OTOMATİK OKUYUCU (ÖN LİSANS + ORTAÖĞRETİM) ----------------
    def try_parse_ais_text(self, u: Dict[str, Any], text: str) -> Optional[str]:
        """
        Detects pasted ÖSYM AİS application/education text, fills non-sensitive profile fields
        for both Ön Lisans (YÖKSİS) and Ortaöğretim (e-Okul Alan/Dal).
        """
        if not ("EĞİTİM BİLGİLERİ" in text or "DOĞUM TARİHİ:" in text or "YÖKSİS" in text or "e-Okul" in text):
            return None

        p = u["profile"]
        updated = []

        m_ad = re.search(r"ADI:\s*([^\n\r]+)", text)
        m_soyad = re.search(r"SOYADI:\s*([^\n\r]+)", text)
        if m_ad:
            fn = m_ad.group(1).strip()
            if m_soyad:
                fn += " " + m_soyad.group(1).strip()
            p["full_name"] = self.tr_title(fn)
            updated.append(f"Ad Soyad: <b>{p['full_name']}</b>")

        m_dt = re.search(r"DOĞUM TARİHİ:\s*(\d{2}[./-]\d{2}[./-]\d{4})", text)
        if m_dt:
            bd = m_dt.group(1).replace("/", ".").replace("-", ".")
            p["birth_date"] = bd
            p["birth_year"] = int(bd.split(".")[-1])
            updated.append(f"Doğum Tarihi: <b>{bd}</b>")

        m_cins = re.search(r"CİNSİYETİ:\s*(ERKEK|KADIN)", text, re.IGNORECASE)
        if m_cins:
            p["gender"] = "E" if "ERKEK" in m_cins.group(1).upper() else "K"
            updated.append(f"Cinsiyet: <b>{'Erkek' if p['gender']=='E' else 'Kadın'}</b>")

        m_addr_city = re.search(r"/\s*([A-ZÇĞİÖŞÜ]{3,20})\s*[\n\r]", text)
        if m_addr_city:
            cand = norm_tr(m_addr_city.group(1))
            if cand in self.city_map:
                p["home_city"] = self.city_map[cand]
                updated.append(f"İl: <b>{p['home_city']}</b>")

        m_uni = re.search(r"\d{4}\s*-\s*([A-ZÇĞİÖŞÜ\s]+ÜNİVERSİTESİ)", text)
        if m_uni:
            p["university"] = self.tr_title(m_uni.group(1).strip())
            updated.append(f"Üniversite: <b>{p['university']}</b>")

        # 1. Ön Lisans 4-digit program codes
        found_on_progs = []
        for m_pr in re.finditer(r"\b(\d{4})\s*-\s*([A-ZÇĞİÖŞÜa-zçğıöşü\s/()-]+)", text):
            code = m_pr.group(1)
            if code in self.eng_on.programs and code != "9008":
                if code not in found_on_progs:
                    found_on_progs.append(code)
        if found_on_progs:
            p["programs"] = found_on_progs[:2]
            if any(is_computer_prog_any(c) for c in p["programs"]):
                p["cert_6225"] = True
            on_str = ", ".join(f"{c} ({self.eng_on.programs[c]})" for c in p["programs"])
            updated.append(f"Ön Lisans Bölümü: <b>{on_str}</b>")

        # 2. Ortaöğretim e-Okul Alan + Dal codes
        found_orta_progs = []
        for mo in re.finditer(r"\b(\d{4})\s*-\s*[^\n\r(]+?(?:\(\s*Dal:\s*(-?\d+)[^)\n\r]*\))?(?=[\t\r\n]|$)", text):
            alan = mo.group(1)
            if alan not in self.orta_alan_map:
                continue
            raw_dal = int(mo.group(2)) if mo.group(2) else 0
            dal = "0" if raw_dal <= 0 else str(raw_dal)
            cand = f"{alan}-{dal}"
            if cand not in self.eng_orta.programs:
                cand = self.orta_alan_map[alan][0][0]
            if cand in self.eng_orta.programs and cand not in found_orta_progs:
                found_orta_progs.append(cand)
        if re.search(r"İMAM\s*HATİP\s*LİSESİ", text, re.IGNORECASE):
            u["orta_imam_hatip"] = True
            updated.append("İmam Hatip Lisesi: <b>2049 Dahil Edildi</b>")
        if found_orta_progs:
            u["orta_programs"] = found_orta_progs[:2]
            if any(is_computer_prog_any(c) for c in u["orta_programs"]):
                p["cert_6225"] = True
            or_str = ", ".join(f"{c} ({self.eng_orta.programs[c]})" for c in u["orta_programs"])
            updated.append(f"Lise Alan/Dal: <b>{or_str}</b>")

        m_mez = re.search(r"Mezun\s*-\s*(\d{2}[./]\d{2}[./]\d{4})", text)
        if m_mez:
            p["grad_date"] = m_mez.group(1)
            updated.append(f"Mezuniyet: <b>{p['grad_date']}</b>")

        m_gpa = re.search(r"(\d[.,]\d{2,5}\s*/\s*(?:4|100))", text)
        if m_gpa:
            p["gpa"] = m_gpa.group(1).replace("000", "")
            updated.append(f"Not: <b>{p['gpa']}</b>")

        # 3. Preference codes (2020xxxxx Ön Lisans, 1020xxxxx Ortaöğretim)
        on_prefs = []
        for mc in re.findall(r"\b(2020\d{5})\b", text):
            if mc in self.pos_by_id_on and mc not in on_prefs:
                on_prefs.append(mc)
        if on_prefs:
            u["basket"] = on_prefs[:30]
            updated.append(f"Ön Lisans Sepeti: <b>{len(u['basket'])} tercih aktarıldı</b>")

        orta_prefs = []
        for mc in re.findall(r"\b(1020\d{5})\b", text):
            if mc in self.pos_by_id_orta and mc not in orta_prefs:
                orta_prefs.append(mc)
        if orta_prefs:
            u["orta_basket"] = orta_prefs[:30]
            updated.append(f"Ortaöğretim Sepeti: <b>{len(u['orta_basket'])} tercih aktarıldı</b>")

        if orta_prefs or (found_orta_progs and not found_on_progs and not on_prefs):
            u["level"] = "orta"
        elif on_prefs:
            u["level"] = "onlisans"

        if not updated:
            return None

        u["awaiting"] = ""
        self.store.save()
        return (
            "⚡ <b>ÖSYM AİS Bilgilerin Otomatik Okundu ve Kaydedildi!</b>\n"
            "🔒 <i>(Gizliliğin için T.C. Kimlik No, telefon ve açık adres bilgilerin kaydedilmedi.)</i>\n\n"
            "<b>Güncellenen Alanlar:</b>\n• " + "\n• ".join(updated)
        )

    # ---------------- WIZARD FLOW ----------------
    def wizard_prompt(self, u: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        step = u.get("wizard_step", 1)
        orta = self.is_orta(u)
        eng = self.cur_engine(u)
        p = u["profile"]
        if step == 1:
            u["awaiting"] = "wiz_name"
            self.store.save()
            return (
                "🧙‍♂️ <b>Adım 1/5 — Ad Soyad</b>\n"
                f"Mevcut: <b>{p.get('full_name') or 'Yok'}</b>\n\n"
                "Adını ve soyadını yaz (veya geçmek için aşağıdaki butona bas):",
                {"inline_keyboard": [[{"text": "⏭️ Bu Adımı Geç", "callback_data": "wiz:next"}, {"text": "✕ Kapat", "callback_data": "info_hub"}]]}
            )
        if step == 2:
            u["awaiting"] = "wiz_prog"
            self.store.save()
            ex = "<code>Alansız</code>, <code>Bilişim</code>, <code>Hemşirelik</code>, <code>9008</code>" if orta else "<code>Bilgisayar Programcılığı</code>, <code>Tapu</code>, <code>1121</code>"
            return (
                f"🧙‍♂️ <b>Adım 2/5 — Mezun Olduğun {'Lise Alanı/Dalı' if orta else 'Ön Lisans Bölümü'}</b>\n"
                f"Mevcut: {self.format_progs(u)}\n\n"
                f"Alan/bölüm adını veya kodunu yaz (ör: {ex}):",
                {"inline_keyboard": [[{"text": "⏭️ Geç", "callback_data": "wiz:next"}, {"text": "✕ Kapat", "callback_data": "info_hub"}]]}
            )
        if step == 3:
            u["awaiting"] = ""
            self.store.save()
            return (
                "🧙‍♂️ <b>Adım 3/5 — Cinsiyet Seçimi</b>\n"
                "Cinsiyetini seç:",
                {"inline_keyboard": [
                    [{"text": "Erkek", "callback_data": "wiz_g:E"}, {"text": "Kadın", "callback_data": "wiz_g:K"}],
                    [{"text": "⏭️ Geç", "callback_data": "wiz:next"}, {"text": "✕ Kapat", "callback_data": "info_hub"}]
                ]}
            )
        if step == 4:
            u["awaiting"] = "wiz_birth"
            self.store.save()
            return (
                "🧙‍♂️ <b>Adım 4/5 — Doğum Tarihi</b>\n"
                f"Mevcut: <b>{self.format_birth(p)}</b>\n\n"
                "Doğum tarihini <code>GG.AA.YYYY</code> (ör: <code>09.10.2004</code>) veya sadece yıl (<code>2004</code>) olarak yaz:",
                {"inline_keyboard": [[{"text": "⏭️ Geç", "callback_data": "wiz:next"}, {"text": "✕ Kapat", "callback_data": "info_hub"}]]}
            )
        if step == 5:
            u["awaiting"] = "wiz_score"
            self.store.save()
            return (
                f"🧙‍♂️ <b>Adım 5/5 — {eng.score_type} Puanın</b>\n"
                f"Mevcut: <b>{self.cur_score(u)}</b>\n\n"
                f"{eng.score_type} puanını yaz (ör: <code>76.98</code>):",
                {"inline_keyboard": [[{"text": "✅ Bitir", "callback_data": "info_hub"}]]}
            )
        u["wizard_step"] = 0
        u["awaiting"] = ""
        self.store.save()
        return self.info_hub_view(u)

    # ---------------- ELIGIBLE, UNLOCK & BASKET VIEWS ----------------
    def get_filtered_eligible(self, u: Dict[str, Any]) -> List[Dict[str, Any]]:
        eng = self.cur_engine(u)
        eff = self.effective_profile(u)
        res = eng.analyze_profile(eff)
        items = res["eligible"]
        ft = u.get("filter_type", "ALL")
        cf = u.get("city_filter", "")
        if ft == "MEMUR":
            items = [x for x in items if x["pos"]["type"] == "MEMUR"]
        elif ft == "KIT":
            items = [x for x in items if x["pos"]["type"] == "KİT SÖZLEŞMELİ PERSONEL"]
        elif ft == "SOZ":
            items = [x for x in items if x["pos"]["type"] == "SÖZLEŞMELİ PERSONEL"]

        if cf:
            items = [x for x in items if x["pos"]["city"] == cf]
        elif eff.get("only_pref_cities") and eff.get("pref_cities"):
            pset = set(eff["pref_cities"])
            items = [x for x in items if x["pos"]["city"] in pset]

        sm = u.get("sort_mode", "strategy")
        if sm == "chance":
            items.sort(key=lambda x: x["eval"]["chance"]["est_mid"])
        else:
            items.sort(key=lambda x: -x["eval"]["chance"]["desirability"])
        return items

    def eligible_page_view(self, u: Dict[str, Any], page: int) -> Tuple[str, Dict[str, Any]]:
        items = self.get_filtered_eligible(u)
        bsk = self.cur_basket(u)
        per_page = 5
        total = len(items)
        max_page = max(0, (total - 1) // per_page)
        page = max(0, min(page, max_page))
        chunk = items[page * per_page : (page + 1) * per_page]

        ft = u.get("filter_type", "ALL")
        sm = u.get("sort_mode", "strategy")
        cf = u.get("city_filter", "")
        lvl_tag = "Ortaöğretim" if self.is_orta(u) else "Ön Lisans"
        hdr = (
            f"🎯 <b>Sana Uygun {lvl_tag} Kadroları</b> ({total} kadro / {sum(x['pos']['quota'] for x in items)} kişi)\n"
            f"Filtre: <b>{ft}</b>" + (f" · İl: <b>{cf}</b>" if cf else "") +
            f" · Sıra: <b>{'Strateji (Önerilen)' if sm=='strategy' else 'Gelme İhtimali'}</b>\n"
            f"Sayfa: {page+1}/{max_page+1} — <i>Kodu kopyalamak için üstüne dokun:</i>\n\n"
        )

        if not chunk:
            body = "Seçili filtreye uygun kadro bulunamadı. Filtreyi 'Tümü' yapabilir veya 📝 Bilgilerim menüsünü kontrol edebilirsin."
        else:
            lines = []
            for idx, it in enumerate(chunk, page * per_page + 1):
                p = it["pos"]
                ev = it["eval"]
                in_b = " ✅[Sepette]" if p["id"] in bsk else ""
                st_short = "Memur" if p["type"] == "MEMUR" else ("KİT" if "KİT" in p["type"] else "4/B")
                duties, _ = KPSSEngine.detect_destek_duties(p)
                duty_str = f" · {' '.join(duties)}" if duties else ""
                lines.append(
                    f"<b>{idx}.</b> <code>{p['id']}</code> — <b>{p['title']}</b> ({st_short}){duty_str}{in_b}\n"
                    f"   🏛️ {p['inst']}\n"
                    f"   📍 {p['city']} / {p['district']} · Kont: <b>{p['quota']}</b> · İhtimal: <b>{ev['chance']['label']}</b> (~{ev['chance']['est_band']})"
                )
            body = "\n\n".join(lines)

        kb_rows = []
        if chunk:
            act_row = []
            for idx, it in enumerate(chunk, page * per_page + 1):
                pid = it["pos"]["id"]
                in_b = pid in bsk
                act_row.append({"text": f"{'➖' if in_b else '➕'} #{idx}", "callback_data": f"tb:{pid}:{page}"})
            kb_rows.append(act_row)

        nav_row = []
        if page > 0:
            nav_row.append({"text": "⬅️ Önceki", "callback_data": f"elig:{page-1}"})
        if cf:
            nav_row.append({"text": f"❌ {cf} Filtresini Kaldır", "callback_data": "clearcity"})
        if page < max_page:
            nav_row.append({"text": "Sonraki ➡️", "callback_data": f"elig:{page+1}"})
        if nav_row:
            kb_rows.append(nav_row)

        kb_rows.append([
            {"text": f"{'• ' if ft=='ALL' else ''}Tümü", "callback_data": "flt:ALL"},
            {"text": f"{'• ' if ft=='MEMUR' else ''}Memur", "callback_data": "flt:MEMUR"},
            {"text": f"{'• ' if ft=='KIT' else ''}KİT", "callback_data": "flt:KIT"},
            {"text": f"{'• ' if ft=='SOZ' else ''}4/B", "callback_data": "flt:SOZ"},
        ])
        kb_rows.append([
            {"text": "⭐ Strateji Sırası" if sm != "strategy" else "✅ Strateji Sırası", "callback_data": "srt:strategy"},
            {"text": "📈 İhtimal Sırası" if sm != "chance" else "✅ İhtimal Sırası", "callback_data": "srt:chance"},
        ])
        kb_rows.append([
            {"text": f"📋 Sepetim ({len(bsk)}/30)", "callback_data": "basket"},
            {"text": "📝 Bilgilerim", "callback_data": "info_hub"},
            {"text": "🏠 Menü", "callback_data": "menu"}
        ])
        return hdr + body, {"inline_keyboard": kb_rows}

    def unlock_view(self, u: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        eng = self.cur_engine(u)
        res = eng.analyze_profile(self.effective_profile(u))
        groups = res["doc_groups"]
        if not groups:
            txt = "🔑 <b>Belge Fırsat Analizi</b>\n\nSeçtiğin mezuniyet alanı için belge eksikliği yüzünden kapalı kalan ek kadro bulunmuyor!"
        else:
            lines = [
                "🔑 <b>Belge Alırsan Açılacak Kadrolar (Fırsat Analizi)</b>",
                "⚠️ <i>Uyarı: 24 Aralık 2026 itibarıyla elinde olmayan belgelerin kadrolarını bu atamada YAZMA (puanın yanar). Bir sonraki atama (2027/1) için en değerli belgeler:</i>\n"
            ]
            for g in groups[:10]:
                tag = "⚡ Transkript geçerli olabilir!" if g["fast"] else "📅 2027/1 Hedefi"
                lines.append(f"• <b>{g['label']}</b>\n  👉 <b>+{g['positions']} kadro / +{g['quota']} kontenjan</b> ({tag})")
            txt = "\n".join(lines)
        kb = {"inline_keyboard": [
            [{"text": "📝 Belgelerimi Düzenle", "callback_data": "ed:certs"}],
            [{"text": "🏠 Ana Menü", "callback_data": "menu"}]
        ]}
        return txt, kb

    def basket_view(self, u: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        eng = self.cur_engine(u)
        pos_map = self.cur_pos_map(u)
        eff = self.effective_profile(u)
        bsk = self.cur_basket(u)
        lvl_tag = "Ortaöğretim" if self.is_orta(u) else "Ön Lisans"

        if not bsk:
            txt = (
                f"📋 <b>{lvl_tag} Tercih Sepetin Boş (0/30)</b>\n\n"
                "Uygun kadrolar listesinden <b>➕</b> butonlarıyla tek tek ekleyebilir veya "
                "<b>✨ İlk 30'u Doldur</b> butonuyla strateji sırasına göre otomatik doldurabilirsin."
            )
            kb = {"inline_keyboard": [
                [{"text": "✨ İlk 30 Uygun Kadroyu Otomatik Doldur", "callback_data": "autofill"}],
                [{"text": "🎯 Uygun Kadrolara Git", "callback_data": "elig:0"}, {"text": "🏠 Menü", "callback_data": "menu"}]
            ]}
            return txt, kb

        owner = f" ({eff['full_name']})" if eff.get("full_name") else ""
        lines = [f"📋 <b>{lvl_tag} Tercih Sepetim{owner} ({len(bsk)}/30)</b>\n"]
        risk_cnt = 0
        for i, pid in enumerate(bsk, 1):
            p = pos_map.get(pid)
            if not p:
                continue
            ev = eng.evaluate_position(p, eff)
            warn = ""
            if ev["status"] != "eligible":
                risk_cnt += 1
                warn = " ⚠️[PROFİL UYUMSUZ!]"
            lines.append(f"<b>{i}.</b> <code>{pid}</code> · {p['title']} — {p['inst']} ({p['city']}){warn}")

        if risk_cnt:
            lines.append(f"\n🚨 <b>DİKKAT:</b> Sepetinde mevcut profilinle uyuşmayan {risk_cnt} kadro var! (Alan/bölüm değiştirdiysen 'İlk 30'u Doldur' veya 'Sepeti Temizle' yapabilirsin.)")
        else:
            lines.append("\n✅ <b>Risk Denetimi:</b> Tüm tercihler mezuniyetin ve belgelerinle %100 uyumlu.")

        txt = "\n".join(lines)
        kb = {"inline_keyboard": [
            [
                {"text": "📋 Sadece Kodları Al", "callback_data": "bcodes"},
                {"text": "📍 Sadece Tercih Yerlerini Al", "callback_data": "bplaces"}
            ],
            [
                {"text": "⭐ Strateji Sırasına Diz", "callback_data": "bsort:strategy"},
                {"text": "📈 İhtimale Göre Diz", "callback_data": "bsort:chance"}
            ],
            [
                {"text": "🎯 Kadro Ekle/Çıkar", "callback_data": "elig:0"},
                {"text": "🗑️ Sepeti Temizle", "callback_data": "bclear"}
            ],
            [
                {"text": "🏠 Ana Menü", "callback_data": "menu"}
            ]
        ]}
        return txt, kb

    def position_detail_view(self, u: Dict[str, Any], pid: str) -> Tuple[str, Dict[str, Any]]:
        if pid.startswith("1020"):
            eng = self.eng_orta
            p = self.pos_by_id_orta.get(pid)
            eff = self.effective_profile(u, level="orta")
            bsk = u["orta_basket"]
            lvl_badge = "Ortaöğretim · Tablo-1"
        else:
            eng = self.eng_on
            p = self.pos_by_id_on.get(pid)
            eff = self.effective_profile(u, level="onlisans")
            bsk = u["basket"]
            lvl_badge = "Ön Lisans · Tablo-2"

        if not p:
            return "Bu ÖSYM koduna ait kadro bulunamadı.", self.main_menu_kb(u)

        ev = eng.evaluate_position(p, eff)
        edu_desc = "\n".join(f"• <b>{c}:</b> {eng.edu_quals[c]['desc']}" for c in p["edu"])
        spec_desc = "\n".join(f"• <b>{c}:</b> {eng.special_quals.get(c,{}).get('name', c)}" for c in p["spec"]) or "• Ek özel şart yok."
        duties, _ = KPSSEngine.detect_destek_duties(p)
        duty_line = f"🛠️ <b>Görev Tanımı:</b> <b>{', '.join(duties)}</b>\n" if duties else ""
        status_map = {
            "eligible": "✅ SENİN PROFİLİNE TAM UYGUN",
            "unlockable": "⚠️ BELGE EKSİĞİN VAR (Belgesiz Yazma!)",
            "ineligible": "❌ MEZUNİYET / CİNSİYET / YAŞ UYGUN DEĞİL"
        }
        in_b = pid in bsk
        txt = (
            f"📌 <b>Kadro Analizi ({lvl_badge}):</b> <code>{p['id']}</code>\n"
            f"🏛️ <b>{p['inst']}</b>\n"
            f"💼 <b>{p['title']}</b> ({p['type']})\n"
            f"{duty_line}"
            f"📍 {p['city']} / {p['district']} · Kontenjan: <b>{p['quota']}</b>\n\n"
            f"🔎 <b>Durumun:</b> <b>{status_map.get(ev['status'], '')}</b>\n"
            + (f"📊 <b>Tahmini Taban:</b> ~{ev['chance']['est_band']} (İhtimal: <b>{ev['chance']['label']}</b>)\n" if "chance" in ev else "")
            + f"\n🎓 <b>Öğrenim Koşulu:</b>\n{edu_desc}\n\n"
            f"📜 <b>Özel Koşullar:</b>\n{spec_desc}"
        )
        rows = []
        if ev["status"] == "eligible" or in_b:
            rows.append([{"text": "➖ Sepetten Çıkar" if in_b else "➕ Tercih Sepetime Ekle", "callback_data": f"tbd:{pid}"}])
        rows.append([{"text": "🎯 Uygun Kadrolar", "callback_data": "elig:0"}, {"text": "🏠 Ana Menü", "callback_data": "menu"}])
        return txt, {"inline_keyboard": rows}

    # ---------------- TEXT HANDLER ----------------
    def handle_text(self, user_id: int, text: str) -> Tuple[str, Dict[str, Any]]:
        u = self.store.get(user_id)
        t = (text or "").strip()
        p = u["profile"]
        eng = self.cur_engine(u)

        # Commands
        if t.startswith("/start") or t.startswith("/menu"):
            u["awaiting"] = ""
            u["wizard_step"] = 0
            self.store.save()
            return self.profile_summary_text(u), self.main_menu_kb(u)

        if t.startswith("/ortaogretim") or t.startswith("/lise"):
            u["level"] = "orta"
            u["awaiting"] = ""
            u["city_filter"] = ""
            self.store.save()
            return "🏫 <b>Ortaöğretim / Lise (Tablo-1 · KPSSP94)</b> moduna geçildi!\n\n" + self.profile_summary_text(u), self.main_menu_kb(u)

        if t.startswith("/onlisans"):
            u["level"] = "onlisans"
            u["awaiting"] = ""
            u["city_filter"] = ""
            self.store.save()
            return "🎓 <b>Ön Lisans (Tablo-2 · KPSSP93)</b> moduna geçildi!\n\n" + self.profile_summary_text(u), self.main_menu_kb(u)

        if t.startswith("/bilgilerim") or t.startswith("/profil"):
            u["awaiting"] = ""
            self.store.save()
            return self.info_hub_view(u)

        if t.startswith("/kurulum"):
            u["wizard_step"] = 1
            return self.wizard_prompt(u)

        if t.startswith("/uygun"):
            u["awaiting"] = ""
            self.store.save()
            return self.eligible_page_view(u, 0)

        if t.startswith("/sepet"):
            u["awaiting"] = ""
            self.store.save()
            return self.basket_view(u)

        if t.startswith("/firsat"):
            u["awaiting"] = ""
            self.store.save()
            return self.unlock_view(u)

        if t.startswith("/puan"):
            arg = t.replace("/puan", "").strip().replace(",", ".")
            if not arg:
                u["awaiting"] = "score"
                self.store.save()
                return f"📊 Yeni {eng.score_type} puanını yaz (ör: <code>76.98</code>):", {"inline_keyboard": [[{"text": "⬅️ Geri", "callback_data": "info_hub"}]]}
            try:
                val = float(arg)
                if 40 <= val <= 100:
                    sc = round(val, 2)
                    self.set_cur_score(u, sc)
                    u["awaiting"] = ""
                    self.store.save()
                    txt, kb = self.info_hub_view(u)
                    return f"✅ {eng.score_type} puanın <b>{sc}</b> olarak güncellendi!\n\n" + txt, kb
            except ValueError:
                pass

        # Auto-detect pasted ÖSYM AİS block anytime!
        ais_msg = self.try_parse_ais_text(u, t)
        if ais_msg:
            hub_txt, hub_kb = self.info_hub_view(u)
            return ais_msg + "\n\n" + hub_txt, hub_kb

        # Awaiting field inputs
        aw = u.get("awaiting", "")

        if aw in ("name", "wiz_name"):
            p["full_name"] = t[:60].strip()
            u["awaiting"] = ""
            self.store.save()
            if aw == "wiz_name":
                u["wizard_step"] = 2
                return self.wizard_prompt(u)
            txt, kb = self.info_hub_view(u)
            return f"✅ Ad Soyad <b>{p['full_name']}</b> olarak kaydedildi!\n\n" + txt, kb

        if aw in ("birth", "wiz_birth"):
            m_full = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](19\d\d|20[01]\d)", t)
            if m_full:
                d, mo, y = int(m_full.group(1)), int(m_full.group(2)), int(m_full.group(3))
                if 1 <= mo <= 12 and 1 <= d <= 31:
                    p["birth_date"] = f"{d:02d}.{mo:02d}.{y:04d}"
                    p["birth_year"] = y
                    u["awaiting"] = ""
                    self.store.save()
                    if aw == "wiz_birth":
                        u["wizard_step"] = 5
                        return self.wizard_prompt(u)
                    txt, kb = self.info_hub_view(u)
                    return f"✅ Doğum tarihin <b>{p['birth_date']}</b> olarak kaydedildi!\n\n" + txt, kb
            if re.fullmatch(r"19\d\d|20[01]\d", t):
                p["birth_year"] = int(t)
                p["birth_date"] = ""
                u["awaiting"] = ""
                self.store.save()
                if aw == "wiz_birth":
                    u["wizard_step"] = 5
                    return self.wizard_prompt(u)
                txt, kb = self.info_hub_view(u)
                return f"✅ Doğum yılın <b>{t}</b> olarak kaydedildi!\n\n" + txt, kb
            return "Lütfen doğum tarihini <code>09.10.2004</code> veya sadece yıl <code>2004</code> şeklinde yaz:", {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": "info_hub"}]]}

        if aw in ("score", "wiz_score"):
            try:
                val = float(t.replace(",", "."))
                if 40 <= val <= 100:
                    sc = round(val, 2)
                    self.set_cur_score(u, sc)
                    u["awaiting"] = ""
                    u["wizard_step"] = 0
                    self.store.save()
                    txt, kb = self.info_hub_view(u)
                    return f"✅ {eng.score_type} puanın <b>{sc}</b> olarak kaydedildi!\n\n" + txt, kb
            except ValueError:
                pass
            return "Lütfen 40 ile 100 arasında geçerli bir puan yaz (ör: <code>76.98</code>):", {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": "info_hub"}]]}

        if aw == "ranking":
            p["ranking"] = t[:25].strip()
            u["awaiting"] = ""
            self.store.save()
            return self.sub_editor_view(u, "score")

        if aw == "university":
            p["university"] = t[:80].strip()
            u["awaiting"] = ""
            self.store.save()
            return self.sub_editor_view(u, "school")

        if aw == "grad_date":
            p["grad_date"] = t[:20].strip()
            u["awaiting"] = ""
            self.store.save()
            return self.sub_editor_view(u, "school")

        if aw == "gpa":
            p["gpa"] = t[:20].strip()
            u["awaiting"] = ""
            self.store.save()
            return self.sub_editor_view(u, "school")

        if aw == "home_city":
            nt_c = norm_tr(t)
            if nt_c in self.city_map:
                p["home_city"] = self.city_map[nt_c]
                u["awaiting"] = ""
                self.store.save()
                return self.sub_editor_view(u, "cities")
            return "Geçerli bir il adı yaz (ör: <code>Hatay</code>, <code>Ankara</code>):", {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": "ed:cities"}]]}

        if aw == "pref_cities":
            parts = re.split(r"[,;\n]+", t)
            found_c = []
            for part in parts:
                nc = norm_tr(part)
                if nc in self.city_map and self.city_map[nc] not in found_c:
                    found_c.append(self.city_map[nc])
            if found_c:
                p["pref_cities"] = found_c
                p["only_pref_cities"] = True
                u["awaiting"] = ""
                self.store.save()
                return self.sub_editor_view(u, "cities")
            return "Virgülle ayırarak il adlarını yaz (ör: <code>Hatay, Ankara, Adana, Mersin</code>):", {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": "ed:cities"}]]}

        if aw == "extra_cert":
            c = t.strip()
            if c in eng.special_quals:
                cur = p.get("extra_certs") or []
                if c not in cur:
                    cur.append(c)
                p["extra_certs"] = cur
                u["awaiting"] = ""
                self.store.save()
                return self.sub_editor_view(u, "certs")
            return "Geçerli 4 haneli özel koşul kodu yaz (ör: <code>7229</code>, <code>7290</code>):", {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": "ed:certs"}]]}

        if aw == "note":
            p["note"] = t[:200].strip()
            u["awaiting"] = ""
            self.store.save()
            txt, kb = self.info_hub_view(u)
            return "✅ Kişisel notun kaydedildi!\n\n" + txt, kb

        if aw == "ais_paste":
            return (
                "Gönderdiğin metinde ÖSYM AİS eğitim/kimlik alanlarını bulamadım. AİS başvuru sayfasındaki tüm metni kopyalayıp yapıştırabilir veya tek tek düzenleyebilirsin.",
                {"inline_keyboard": [[{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]]}
            )

        if aw == "wiz_prog":
            if self.is_orta(u) and t in self.orta_alan_map:
                matches = self.orta_alan_map[t][:12]
            else:
                matches = eng.search_programs(t, limit=10)
            if matches:
                rows = [[{"text": f"{'🏫' if self.is_orta(u) else '🎓'} {name} ({code})", "callback_data": f"wiz_setp:{code}"}] for code, name in matches]
                rows.append([{"text": "⏭️ Geç", "callback_data": "wiz:next"}])
                return f"🔍 <b>'{t}'</b> için mezuniyetini seç:", {"inline_keyboard": rows}

        # General smart detection: 9-digit ÖSYM code (2020xxxxx Ön Lisans or 1020xxxxx Ortaöğretim)
        if re.fullmatch(r"(?:1020|2020)\d{5}", t):
            u["awaiting"] = ""
            self.store.save()
            return self.position_detail_view(u, t)

        # 4-digit code lookup (checks both Ön Lisans 3xxx and Ortaöğretim 2xxx + special_quals + programs/alans)
        if re.fullmatch(r"\d{4}", t) and aw not in ("prog", "prog_add"):
            parts = []
            kb_rows = []
            for ek, e_obj, e_lbl in (("onlisans", self.eng_on, "Ön Lisans"), ("orta", self.eng_orta, "Ortaöğretim")):
                if t in e_obj.edu_quals:
                    eq = e_obj.edu_quals[t]
                    cnt = sum(1 for pos in e_obj.positions if t in pos["edu"])
                    q = sum(pos["quota"] for pos in e_obj.positions if t in pos["edu"])
                    parts.append(f"📘 <b>{e_lbl} Öğrenim Nitelik Kodu {t}:</b>\n{eq['desc']}\n👉 Kılavuzda <b>{cnt} kadro / {q} kontenjan</b> bulunuyor.")
            if t in eng.special_quals:
                sq = eng.special_quals[t]
                det = f"\n\n📖 <i>{sq['guide_detail'][:600]}</i>" if sq.get("guide_detail") else ""
                parts.append(f"📜 <b>Özel Koşul Kodu {t}:</b>\n{sq['name']}{det}")
            if not self.is_orta(u) and t in self.eng_on.programs:
                pname = self.eng_on.programs[t]
                parts.append(f"🎓 <b>Ön Lisans Bölüm Kodu {t}:</b> {pname}")
                kb_rows.append([{"text": f"🎓 Bölümüm Olarak Seç: {pname}", "callback_data": f"setp:{t}"}])
            if t in self.orta_alan_map:
                dals = self.orta_alan_map[t]
                alan_name = dals[0][1].split(" › ")[0]
                parts.append(f"🏫 <b>Ortaöğretim Lise Alan Kodu {t}:</b> {alan_name} ({len(dals)} dal)")
                if self.is_orta(u):
                    for dc, dn in dals[:8]:
                        kb_rows.append([{"text": f"🏫 Seç: {dn} ({dc})", "callback_data": f"setp:{dc}"}])
            if parts:
                kb_rows.append([{"text": "📝 Bilgilerim", "callback_data": "info_hub"}, {"text": "🏠 Menü", "callback_data": "menu"}])
                return "\n\n".join(parts), {"inline_keyboard": kb_rows}

        if re.fullmatch(r"\d{2}[.,]\d{1,4}", t):
            val = float(t.replace(",", "."))
            if 50 <= val <= 100:
                sc = round(val, 2)
                self.set_cur_score(u, sc)
                self.store.save()
                return f"✅ {eng.score_type} puanın <b>{sc}</b> olarak güncellendi!\n\n" + self.profile_summary_text(u), self.main_menu_kb(u)

        nt = norm_tr(t)
        if aw not in ("prog", "prog_add") and nt in self.city_map:
            city = self.city_map[nt]
            u["city_filter"] = city
            u["awaiting"] = ""
            self.store.save()
            return self.eligible_page_view(u, 0)

        add_mode = (aw == "prog_add")
        if self.is_orta(u) and t in self.orta_alan_map:
            matches = self.orta_alan_map[t][:12]
        else:
            matches = eng.search_programs(t, limit=12)
        if matches:
            cmd_prefix = "addp" if add_mode else "setp"
            icon = "🏫" if self.is_orta(u) else "🎓"
            rows = [[{"text": f"{icon} {name} ({code})", "callback_data": f"{cmd_prefix}:{code}"}] for code, name in matches]
            rows.append([{"text": "📝 Bilgilerim", "callback_data": "info_hub"}, {"text": "🏠 Menü", "callback_data": "menu"}])
            lbl = "ortaöğretim lise alan/dalları" if self.is_orta(u) else "ön lisans bölümleri"
            return (
                f"🔍 <b>'{t}'</b> için eşleşen {lbl}:\n"
                "Kaydetmek için aşağıdaki butona dokun:",
                {"inline_keyboard": rows}
            )

        return (
            "Aradığın ifadeye uygun bölüm/alan veya kod bulamadım. Bilgilerini düzenlemek için <b>📝 Bilgilerim</b> butonunu kullanabilirsin.",
            self.main_menu_kb(u)
        )

    # ---------------- CALLBACK HANDLER ----------------
    def handle_callback(self, user_id: int, data: str) -> Tuple[str, Dict[str, Any], str]:
        u = self.store.get(user_id)
        p = u["profile"]
        eng = self.cur_engine(u)
        toast = ""

        if data.startswith("setlvl:"):
            lvl = data.split(":")[1]
            u["level"] = "orta" if lvl == "orta" else "onlisans"
            u["awaiting"] = ""
            u["city_filter"] = ""
            self.store.save()
            toast = "Ortaöğretim (KPSSP94) moduna geçildi" if u["level"] == "orta" else "Ön Lisans (KPSSP93) moduna geçildi"
            return self.profile_summary_text(u), self.main_menu_kb(u), toast

        if data == "t_ih":
            u["orta_imam_hatip"] = not bool(u.get("orta_imam_hatip"))
            self.store.save()
            t, kb = self.sub_editor_view(u, "progs")
            return t, kb, "İmam Hatip (2049) durumu güncellendi"

        if data == "menu":
            u["awaiting"] = ""
            u["wizard_step"] = 0
            self.store.save()
            return self.profile_summary_text(u), self.main_menu_kb(u), toast

        if data == "info_hub" or data == "prof_menu":
            u["awaiting"] = ""
            u["wizard_step"] = 0
            self.store.save()
            t, kb = self.info_hub_view(u)
            return t, kb, toast

        # Wizard callbacks
        if data == "wiz:start":
            u["wizard_step"] = 1
            t, kb = self.wizard_prompt(u)
            return t, kb, "Kurulum sihirbazı başladı"

        if data == "wiz:next":
            u["wizard_step"] = u.get("wizard_step", 1) + 1
            t, kb = self.wizard_prompt(u)
            return t, kb, ""

        if data.startswith("wiz_setp:"):
            code = data.split(":", 1)[1]
            if code in eng.programs:
                self.set_cur_progs(u, [code])
                if is_computer_prog_any(code):
                    p["cert_6225"] = True
            u["wizard_step"] = 3
            t, kb = self.wizard_prompt(u)
            return t, kb, "Mezuniyet kaydedildi"

        if data.startswith("wiz_g:"):
            p["gender"] = data.split(":")[1]
            u["wizard_step"] = 4
            t, kb = self.wizard_prompt(u)
            return t, kb, "Cinsiyet kaydedildi"

        # Edit section routing
        if data.startswith("ed:"):
            sec = data.split(":", 1)[1]
            if sec == "name":
                u["awaiting"] = "name"
                self.store.save()
                return (
                    f"✏️ <b>Ad Soyad Düzenle</b>\nMevcut: <b>{p.get('full_name') or 'Eklenmedi'}</b>\n\nYeni adını ve soyadını sohbete yazıp gönder:",
                    {"inline_keyboard": [[{"text": "🧹 Adı Sil", "callback_data": "clr:name"}, {"text": "⬅️ Geri", "callback_data": "info_hub"}]]},
                    toast
                )
            if sec == "birth":
                u["awaiting"] = "birth"
                self.store.save()
                return (
                    f"🎂 <b>Doğum Tarihi Düzenle</b>\nMevcut: <b>{self.format_birth(p)}</b>\n\n"
                    "Doğum tarihini <code>GG.AA.YYYY</code> (ör: <code>09.10.2004</code>) veya sadece yıl (<code>2004</code>) olarak yaz:",
                    {"inline_keyboard": [[{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]]},
                    toast
                )
            if sec == "note":
                u["awaiting"] = "note"
                self.store.save()
                return (
                    f"🗒️ <b>Kişisel Not Düzenle</b>\nMevcut Not: <i>{p.get('note') or 'Yok'}</i>\n\nKendine özel tercih notunu sohbete yazıp gönder:",
                    {"inline_keyboard": [[{"text": "🧹 Notu Sil", "callback_data": "clr:note"}, {"text": "⬅️ Geri", "callback_data": "info_hub"}]]},
                    toast
                )
            if sec == "ais_paste":
                u["awaiting"] = "ais_paste"
                self.store.save()
                return (
                    "⚡ <b>ÖSYM AİS Bilgilerini Yapıştırarak Otomatik Doldur</b>\n\n"
                    "ÖSYM AİS başvuru/eğitim bilgileri ekranındaki yazıyı kopyalayıp doğrudan bu sohbete yapıştırıp gönder.\n\n"
                    "✅ Ad Soyad, Doğum Tarihi, Cinsiyet, Üniversite/Okul, Ön Lisans Bölümü, Lise Alan/Dalı ve Tercih Kodların <b>otomatik okunur</b>.\n"
                    "🔒 <i>T.C. Kimlik No, telefon ve açık adresin gizlilik için kesinlikle kaydedilmez.</i>",
                    {"inline_keyboard": [[{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}]]},
                    toast
                )
            if sec == "reset_ask":
                return (
                    "🗑️ <b>Kayıtlı tüm profil bilgilerini ve sepetini sıfırlamak istediğine emin misin?</b>",
                    {"inline_keyboard": [
                        [{"text": "✅ Evet, Tüm Bilgilerimi Sıfırla", "callback_data": "reset_confirm"}],
                        [{"text": "⬅️ Hayır, Vazgeç", "callback_data": "info_hub"}]
                    ]},
                    toast
                )
            u["awaiting"] = ""
            self.store.save()
            t, kb = self.sub_editor_view(u, sec)
            return t, kb, toast

        if data == "reset_confirm":
            u["profile"] = self.eng_on.default_profile()
            u["basket"] = []
            u["orta_programs"] = ["9008-0"]
            u["orta_score"] = 77.0
            u["orta_imam_hatip"] = False
            u["orta_basket"] = []
            u["city_filter"] = ""
            u["awaiting"] = ""
            self.store.save()
            t, kb = self.info_hub_view(u)
            return "🗑️ Tüm bilgilerin sıfırlandı. Aşağıdan yeni bilgilerini ekleyebilirsin:\n\n" + t, kb, "Bilgiler sıfırlandı"

        # Await prompts from sub-editors
        if data.startswith("aw:"):
            field = data.split(":", 1)[1]
            u["awaiting"] = field
            self.store.save()
            prompts = {
                "university": ("🏫 Mezun olduğun okul/üniversitenin adını yaz (ör: <code>Bayburt Üniversitesi</code>):", "ed:school"),
                "grad_date": ("📅 Mezuniyet tarihini yaz (ör: <code>03.11.2025</code>):", "ed:school"),
                "gpa": ("📈 Diploma notunu yaz (ör: <code>2.49 / 4</code> veya <code>78.6 / 100</code>):", "ed:school"),
                "score": (f"📊 {eng.score_type} puanını yaz (ör: <code>76.98</code>):", "ed:score"),
                "ranking": ("🏅 KPSS başarı sıralamanı yaz (ör: <code>142.500</code>):", "ed:score"),
                "home_city": ("🏠 Yaşadığın ili yaz (ör: <code>Hatay</code>):", "ed:cities"),
                "pref_cities": ("🗺️ Tercih etmek istediğin illeri virgülle ayırarak yaz (ör: <code>Hatay, Ankara, Adana, Mersin</code>):", "ed:cities"),
                "extra_cert": ("➕ Sahip olduğun 4 haneli özel koşul/sertifika kodunu yaz (ör: <code>7229</code>):", "ed:certs"),
            }
            pr, back_cb = prompts.get(field, ("Yeni değeri yaz:", "info_hub"))
            return pr, {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": back_cb}]]}, toast

        # Clear field actions
        if data.startswith("clr:"):
            target = data.split(":", 1)[1]
            if target == "name":
                p["full_name"] = ""
                u["awaiting"] = ""
                self.store.save()
                t, kb = self.info_hub_view(u)
                return t, kb, "Ad silindi"
            if target == "note":
                p["note"] = ""
                u["awaiting"] = ""
                self.store.save()
                t, kb = self.info_hub_view(u)
                return t, kb, "Not silindi"
            if target == "school":
                p["university"] = ""
                p["grad_date"] = ""
                p["gpa"] = ""
                self.store.save()
                t, kb = self.sub_editor_view(u, "school")
                return t, kb, "Okul bilgileri temizlendi"
            if target == "pref_cities":
                p["pref_cities"] = []
                p["only_pref_cities"] = False
                self.store.save()
                t, kb = self.sub_editor_view(u, "cities")
                return t, kb, "Tüm Türkiye seçildi"
            if target == "lic":
                p["licenses"] = []
                p["license_5yr"] = False
                self.store.save()
                t, kb = self.sub_editor_view(u, "lic")
                return t, kb, "Ehliyet temizlendi"
            if target == "extra_certs":
                p["extra_certs"] = []
                self.store.save()
                t, kb = self.sub_editor_view(u, "certs")
                return t, kb, "Ek kodlar silindi"

        if data.startswith("rmprog:"):
            c = data.split(":", 1)[1]
            self.set_cur_progs(u, [x for x in self.cur_progs(u) if x != c])
            self.store.save()
            t, kb = self.sub_editor_view(u, "progs")
            return t, kb, "Kaldırıldı"

        if data == "tbool_cityfilter":
            p["only_pref_cities"] = not bool(p.get("only_pref_cities"))
            self.store.save()
            t, kb = self.sub_editor_view(u, "cities")
            return t, kb, "İl filtresi güncellendi"

        if data.startswith("tbool_sub:"):
            _, key, sec = data.split(":")
            p[key] = not bool(p.get(key))
            self.store.save()
            t, kb = self.sub_editor_view(u, sec)
            return t, kb, "Güncellendi"

        if data.startswith("setogg:"):
            p["ogg"] = data.split(":")[1]
            self.store.save()
            t, kb = self.sub_editor_view(u, "certs")
            return t, kb, "ÖGG güncellendi"

        if data.startswith("setyds:"):
            p["yds_en"] = data.split(":")[1]
            self.store.save()
            t, kb = self.sub_editor_view(u, "ydsisg")
            return t, kb, "YDS güncellendi"

        if data.startswith("setisg:"):
            p["isg"] = data.split(":")[1]
            self.store.save()
            t, kb = self.sub_editor_view(u, "ydsisg")
            return t, kb, "İSG güncellendi"

        if data.startswith("setmil:"):
            p["military"] = data.split(":")[1]
            self.store.save()
            t, kb = self.sub_editor_view(u, "workmil")
            return t, kb, "Askerlik güncellendi"

        if data == "ask_prog":
            u["awaiting"] = "prog"
            self.store.save()
            if self.is_orta(u):
                presets = [
                    ("9008-0", "Anadolu/Fen/Düz/Açık Lise (2001)"),
                    ("6006-2", "Bilişim Tek. › Web Prog."),
                    ("6013-3", "Elektrik-Elektronik Tek."),
                    ("6033-1", "Makine Tek."),
                    ("6052-1", "Tesisat Tek. ve İklimlendirme"),
                    ("6045-1", "Raylı Sistemler Tek."),
                    ("6023-2", "Hasta ve Yaşlı Hizmetleri"),
                    ("6046-1", "Sağlık Hizmetleri › Hemşirelik"),
                    ("6026-0", "İmam Hatip Lisesi (2049)"),
                ]
                prompt_hdr = "🏫 <b>Mezun olduğun lise alanının/dalının adını veya 4 haneli alan kodunu sohbete yaz</b> (veya hızlı listeden seç):"
            else:
                presets = [
                    ("1121", "Bilgisayar Prog."),
                    ("8567", "Tapu Kadastro"),
                    ("1188", "Harita Kadastro"),
                    ("1249", "Muhasebe"),
                    ("1130", "Büro Yönetimi"),
                    ("1102", "Adalet"),
                ]
                prompt_hdr = "🎓 <b>Mezun olduğun ön lisans bölümünün adını veya kodunu sohbete yaz</b> (veya hızlı listeden seç):"
            rows = [[{"text": f"{n} ({c})", "callback_data": f"setp:{c}"}] for c, n in presets]
            rows.append([{"text": "⬅️ Bilgilerime Dön", "callback_data": "info_hub"}, {"text": "🏠 Menü", "callback_data": "menu"}])
            return prompt_hdr, {"inline_keyboard": rows}, toast

        if data == "ask_prog_add":
            u["awaiting"] = "prog_add"
            self.store.save()
            return "➕ <b>İkinci mezuniyet alanının/bölümünün adını veya kodunu sohbete yaz:</b>", {"inline_keyboard": [[{"text": "⬅️ Vazgeç", "callback_data": "ed:progs"}]]}, toast

        if data.startswith("setp:") or data.startswith("addp:"):
            code = data.split(":", 1)[1]
            if code in eng.programs:
                if data.startswith("setp:"):
                    self.set_cur_progs(u, [code])
                else:
                    cur_p = self.cur_progs(u)
                    if code not in cur_p:
                        self.set_cur_progs(u, cur_p + [code])
                if is_computer_prog_any(code):
                    p["cert_6225"] = True
                if self.is_orta(u) and code.startswith("6026-"):
                    u["orta_imam_hatip"] = True
                u["awaiting"] = ""
                u["city_filter"] = ""
                self.store.save()
                toast = f"Kaydedildi: {eng.programs[code]}"
            t, kb = self.info_hub_view(u)
            return t, kb, toast

        if data.startswith("setg:"):
            p["gender"] = data.split(":")[1]
            self.store.save()
            t, kb = self.sub_editor_view(u, "gender")
            return t, kb, "Cinsiyet kaydedildi"

        if data.startswith("tlic:"):
            lic = data.split(":")[1]
            cur = p.get("licenses") or []
            if lic in cur:
                cur.remove(lic)
            else:
                cur.append(lic)
            p["licenses"] = cur
            self.store.save()
            t, kb = self.sub_editor_view(u, "lic")
            return t, kb, "Ehliyet güncellendi"

        if data.startswith("elig:"):
            pg = int(data.split(":")[1])
            t, kb = self.eligible_page_view(u, pg)
            return t, kb, toast

        if data == "clearcity":
            u["city_filter"] = ""
            self.store.save()
            t, kb = self.eligible_page_view(u, 0)
            return t, kb, "İl filtresi kaldırıldı"

        if data.startswith("flt:"):
            u["filter_type"] = data.split(":")[1]
            self.store.save()
            t, kb = self.eligible_page_view(u, 0)
            return t, kb, "Filtre güncellendi"

        if data.startswith("srt:"):
            u["sort_mode"] = data.split(":")[1]
            self.store.save()
            t, kb = self.eligible_page_view(u, 0)
            return t, kb, "Sıralama güncellendi"

        if data.startswith("tb:"):
            _, pid, pg = data.split(":")
            bsk = self.cur_basket(u)
            if pid in bsk:
                bsk.remove(pid)
                toast = "Sepetten çıkarıldı"
            else:
                if len(bsk) >= 30:
                    toast = "Sepet dolu (Maks 30)!"
                else:
                    bsk.append(pid)
                    toast = f"Sepete eklendi ({len(bsk)}/30)"
            self.store.save()
            t, kb = self.eligible_page_view(u, int(pg))
            return t, kb, toast

        if data.startswith("tbd:"):
            pid = data.split(":")[1]
            target_bsk = u["orta_basket"] if pid.startswith("1020") else u["basket"]
            if pid in target_bsk:
                target_bsk.remove(pid)
                toast = "Sepetten çıkarıldı"
            elif len(target_bsk) < 30:
                target_bsk.append(pid)
                toast = f"Sepete eklendi ({len(target_bsk)}/30)"
            self.store.save()
            t, kb = self.position_detail_view(u, pid)
            return t, kb, toast

        if data.startswith("unlock:"):
            t, kb = self.unlock_view(u)
            return t, kb, toast

        if data == "autofill":
            items = self.get_filtered_eligible(u)
            items.sort(key=lambda x: -x["eval"]["chance"]["desirability"])
            selected = [x["pos"]["id"] for x in items[:30]]
            self.set_cur_basket(u, selected)
            self.store.save()
            t, kb = self.basket_view(u)
            return t, kb, f"{len(selected)} kadro strateji sırasıyla eklendi!"

        if data == "basket":
            t, kb = self.basket_view(u)
            return t, kb, toast

        if data.startswith("bsort:"):
            mode = data.split(":")[1]
            pos_map = self.cur_pos_map(u)
            bsk = self.cur_basket(u)
            sc_val = self.cur_score(u)
            def skey(pid):
                pos = pos_map.get(pid)
                if not pos:
                    return 0
                ch = eng.estimate_chance(pos, sc_val)
                return -ch["desirability"] if mode == "strategy" else ch["est_mid"]
            bsk.sort(key=skey)
            self.store.save()
            t, kb = self.basket_view(u)
            return t, kb, "Sepet sıralandı!"

        if data == "bcodes":
            bsk = self.cur_basket(u)
            codes = "\n".join(bsk)
            txt = (
                f"📋 <b>Sadece ÖSYM Kodları ({len(bsk)} Tercih)</b>\n"
                "Kod bloğuna dokunarak tamamını tek seferde kopyalayabilirsin:\n\n"
                f"<pre>{codes}</pre>"
            )
            kb = {"inline_keyboard": [
                [{"text": "📍 Sadece Tercih Yerlerini Al", "callback_data": "bplaces"}],
                [{"text": "⬅️ Sepete Dön", "callback_data": "basket"}, {"text": "🏠 Menü", "callback_data": "menu"}]
            ]}
            return txt, kb, toast

        if data == "bplaces":
            bsk = self.cur_basket(u)
            pos_map = self.cur_pos_map(u)
            place_lines = []
            for idx, pid in enumerate(bsk, 1):
                pos = pos_map.get(pid)
                if pos:
                    loc = f"{pos['city']} / {pos['district']}" if pos["district"] != "-" else pos["city"]
                    place_lines.append(f"{idx}. {pos['inst']} - {pos['title']} ({loc} | {pos['quota']} Kişi)")
            places_txt = "\n".join(place_lines)
            txt = (
                f"📍 <b>Sadece Tercih Yerleri — Kodsuz ({len(bsk)} Tercih)</b>\n"
                "Metin bloğuna dokunarak tüm tercih yerlerini kopyalayabilirsin:\n\n"
                f"<pre>{places_txt}</pre>"
            )
            kb = {"inline_keyboard": [
                [{"text": "📋 Sadece ÖSYM Kodlarını Al", "callback_data": "bcodes"}],
                [{"text": "⬅️ Sepete Dön", "callback_data": "basket"}, {"text": "🏠 Menü", "callback_data": "menu"}]
            ]}
            return txt, kb, toast

        if data == "bclear":
            self.set_cur_basket(u, [])
            self.store.save()
            t, kb = self.basket_view(u)
            return t, kb, "Sepet temizlendi"

        if data == "ask_search":
            u["awaiting"] = ""
            self.store.save()
            txt = (
                "🔍 <b>Arama Rehberi (Ön Lisans & Ortaöğretim)</b>\n\n"
                "Sohbete doğrudan şunlardan birini yazıp gönderebilirsin:\n"
                "• <b>Şehir adı:</b> <code>Ankara</code>, <code>Hatay</code>, <code>İzmir</code>\n"
                "• <b>9 haneli ÖSYM kodu:</b> <code>202012474</code> (Ön Lisans) veya <code>102010101</code> (Ortaöğretim)\n"
                "• <b>4 haneli nitelik kodu:</b> <code>3249</code>, <code>2001</code>, <code>2019</code>, <code>6225</code>, <code>7348</code>\n"
                "• <b>Bölüm veya Lise Alanı:</b> <code>Bilgisayar</code>, <code>Bilişim</code>, <code>6006</code>, <code>9008</code>"
            )
            return txt, {"inline_keyboard": [[{"text": "🏠 Ana Menü", "callback_data": "menu"}]]}, toast

        if data == "rules":
            txt = (
                "🛡️ <b>KPSS-2026/2 Kritik Kurallar & Puan Yanma Kalkanı</b>\n\n"
                "1️⃣ <b>B Grubu Puan Yanması:</b> Bu kılavuzdaki tüm kadrolara yerleşirsen (gitmesen bile) ilgili 2026 KPSS puanınla (KPSSP93 / KPSSP94) bir daha merkezi tercih yapamazsın.\n"
                "2️⃣ <b>Son Gün Belge Şartı:</b> Ehliyet, ÖGG kimlik kartı ve sertifikaların <b>24 Aralık 2026</b> itibarıyla elinde olması zorunludur.\n"
                "3️⃣ <b>6225 & Meslek Lisesi Muafiyetleri:</b> Okulda bilgisayar dersi alıp transkriptle belgeleyenler 6225'ten; Ortaöğretim 2117 mezunları 6205 Aşçılık'tan; 2111 mezunları 6251/6297 Kalorifer'den muaftır.\n"
                "4️⃣ <b>Üst Öğrenim Kuralı (Ortaöğretim):</b> Sınav başvuru tarihinde Ön Lisans (≤10.08.2026) veya Lisans (≤13.07.2026) mezunu olanlar KPSSP94 ile tercih yapamaz.\n"
                "5️⃣ <b>KİT 3 Yıl & 4/B 1 Yıl Kuralı:</b> 1/1/2024 sonrası KİT'e yerleşenler 3 yıl dolmadan; 4/B sözleşmeli çalışanlar ise aynı ünvanlı 4/B pozisyona atanamaz."
            )
            return txt, {"inline_keyboard": [[{"text": "🏠 Ana Menü", "callback_data": "menu"}]]}, toast

        return self.profile_summary_text(u), self.main_menu_kb(u), toast


class TelegramPoller:
    def __init__(self, token: str, handler: KPSSBotHandler):
        self.token = token.strip()
        self.base_url = f"https://api.telegram.org/bot{self.token}/"
        self.handler = handler

    def api(self, method: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = self.base_url + method
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers)
        with urllib.request.urlopen(req, timeout=40) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def run(self):
        me = self.api("getMe")["result"]
        try:
            self.api("setMyCommands", {
                "commands": [
                    {"command": "start", "description": "Ana menü ve profil özetim"},
                    {"command": "onlisans", "description": "Ön Lisans (Tablo-2 · KPSSP93) moduna geç"},
                    {"command": "ortaogretim", "description": "Ortaöğretim / Lise (Tablo-1 · KPSSP94) moduna geç"},
                    {"command": "bilgilerim", "description": "Bilgilerimi gör, ekle veya düzenle"},
                    {"command": "kurulum", "description": "Adım adım hızlı bilgi doldurma sihirbazı"},
                    {"command": "uygun", "description": "Bana uygun kadroları listele"},
                    {"command": "sepet", "description": "30'luk tercih sepetim (kod/yer kopyala)"},
                    {"command": "firsat", "description": "Belge alırsam açılacak kadrolar"},
                    {"command": "puan", "description": "KPSS puanımı güncelle"}
                ]
            })
            self.api("setMyShortDescription", {
                "short_description": "KPSS-2026/2 Ön Lisans (656 Kadro) & Ortaöğretim/Lise (184 Kadro) Akıllı Tercih Robotu"
            })
        except Exception as e:
            print("Komut menüsü ayarlanırken uyarı:", e, flush=True)

        print(f"\n✅ Telegram Botu Aktif: @{me.get('username')} (https://t.me/{me.get('username')})", flush=True)
        print("Ön Lisans (Tablo-2) + Ortaöğretim (Tablo-1) modları hazır!\n", flush=True)
        offset = 0
        while True:
            try:
                res = self.api("getUpdates", {"offset": offset, "timeout": 25})
                for upd in res.get("result", []):
                    offset = upd["update_id"] + 1
                    self.process_update(upd)
            except KeyboardInterrupt:
                print("\nBot durduruldu.")
                break
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="ignore")
                print("HTTP Hatası:", e.code, body, flush=True)
                time.sleep(3)
            except Exception as e:
                print("Bağlantı yenileniyor...", e, flush=True)
                time.sleep(3)

    def process_update(self, upd: Dict[str, Any]):
        if "message" in upd:
            msg = upd["message"]
            chat_id = msg["chat"]["id"]
            user_id = msg.get("from", {}).get("id", chat_id)

            if "web_app_data" in msg:
                try:
                    payload = json.loads(msg["web_app_data"]["data"])
                    u = self.handler.store.get(user_id)
                    if payload.get("level") in ("onlisans", "orta"):
                        u["level"] = payload["level"]
                    if payload.get("programs"):
                        self.handler.set_cur_progs(u, payload["programs"])
                    if payload.get("score"):
                        self.handler.set_cur_score(u, float(payload["score"]))
                    if isinstance(payload.get("basket"), list):
                        self.handler.set_cur_basket(u, payload["basket"][:30])
                    self.handler.store.save()
                    txt, kb = self.handler.basket_view(u)
                    self.api("sendMessage", {"chat_id": chat_id, "text": "✅ Mini App tercih listen senkronize edildi!\n\n" + txt, "parse_mode": "HTML", "reply_markup": kb})
                    return
                except Exception:
                    pass

            text = msg.get("text", "")
            if not text:
                return
            reply_txt, kb = self.handler.handle_text(user_id, text)
            self.api("sendMessage", {
                "chat_id": chat_id,
                "text": reply_txt,
                "parse_mode": "HTML",
                "reply_markup": kb
            })

        elif "callback_query" in upd:
            cq = upd["callback_query"]
            cq_id = cq["id"]
            user_id = cq["from"]["id"]
            msg = cq.get("message", {})
            chat_id = msg.get("chat", {}).get("id")
            msg_id = msg.get("message_id")
            data = cq.get("data", "")

            reply_txt, kb, toast = self.handler.handle_callback(user_id, data)
            try:
                self.api("answerCallbackQuery", {"callback_query_id": cq_id, "text": toast})
            except Exception:
                pass
            if chat_id and msg_id:
                try:
                    self.api("editMessageText", {
                        "chat_id": chat_id,
                        "message_id": msg_id,
                        "text": reply_txt,
                        "parse_mode": "HTML",
                        "reply_markup": kb
                    })
                except Exception:
                    self.api("sendMessage", {
                        "chat_id": chat_id,
                        "text": reply_txt,
                        "parse_mode": "HTML",
                        "reply_markup": kb
                    })


def load_or_ask_config() -> Dict[str, str]:
    cfg = {"bot_token": os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), "webapp_url": os.environ.get("WEBAPP_URL", "").strip()}
    if CONFIG_PATH.exists():
        try:
            saved = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            cfg["bot_token"] = cfg["bot_token"] or saved.get("bot_token", "").strip()
            cfg["webapp_url"] = cfg["webapp_url"] or saved.get("webapp_url", "").strip()
        except Exception:
            pass

    if not cfg["bot_token"]:
        print("=" * 62)
        print("🤖 KPSS-2026/2 TELEGRAM BOTU İLK KURULUM SİHİRBAZI")
        print("=" * 62)
        print("1. Telegram'da @BotFather hesabını aç ve /newbot yaz.")
        print("2. Botuna bir isim ve sonu 'bot' ile biten kullanıcı adı ver.")
        print("3. BotFather'ın verdiği HTTP API Token kodunu aşağıya yapıştır:\n")
        tok = input("Bot Token: ").strip()
        if not tok:
            print("Token girilmedi. Çıkılıyor.")
            sys.exit(1)
        cfg["bot_token"] = tok
        CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✅ Token '{CONFIG_PATH.name}' dosyasına kaydedildi! Bir daha sorulmayacak.")
    return cfg


def run_self_test():
    eng_on = KPSSEngine(level="onlisans")
    eng_orta = KPSSEngine(level="orta")
    test_store_path = BASE_DIR / "_test_users.json"
    if test_store_path.exists():
        test_store_path.unlink()
    store = UserStore(test_store_path, eng_on)
    h = KPSSBotHandler(eng_on, store, eng_orta=eng_orta)

    # 1. Start & Bilgilerim Hub (Ön Lisans)
    t1, kb1 = h.handle_text(999, "/bilgilerim")
    assert "Kayıtlı Bilgilerim & Düzenleme Merkezi" in t1

    # 2. Edit Name, Birth Date, Gender, University, Score
    h.handle_callback(999, "ed:name")
    t_nm, _ = h.handle_text(999, "Ahmet Kaan")
    assert "Ahmet Kaan" in t_nm

    h.handle_callback(999, "ed:birth")
    t_bd, _ = h.handle_text(999, "09.10.2004")
    assert "09.10.2004" in t_bd

    h.handle_callback(999, "setg:E")
    h.handle_callback(999, "setp:1121")
    h.handle_callback(999, "tlic:B")

    h.handle_callback(999, "aw:university")
    t_uni, _ = h.handle_text(999, "Bayburt Üniversitesi")
    assert "Bayburt Üniversitesi" in t_uni

    h.handle_text(999, "/puan 76.98")
    t_af, _, _ = h.handle_callback(999, "autofill")
    assert "15/30" in t_af

    # 3. Separate code vs places copy in Telegram (Ön Lisans)
    t_codes, _, _ = h.handle_callback(999, "bcodes")
    assert "<pre>2020" in t_codes
    t_places, _, _ = h.handle_callback(999, "bplaces")
    assert "Sadece Tercih Yerleri" in t_places

    # 4. Switch to Ortaöğretim (Tablo-1) & test Alan/Dal, İmam Hatip (2049), 1020xxxxx lookup & autofill
    t_orta, _, _ = h.handle_callback(999, "setlvl:orta")
    assert "KPSSP94" in t_orta and "9008-0" in t_orta

    h.handle_callback(999, "setp:6006-2")  # Bilişim › Web Programcılığı
    h.handle_text(999, "/puan 81.25")
    t_af_o, _, _ = h.handle_callback(999, "autofill")
    assert "30/30" in t_af_o
    t_codes_o, _, _ = h.handle_callback(999, "bcodes")
    assert "<pre>1020" in t_codes_o

    # Direct 1020xxxxx position detail lookup & duty badge verification
    t_pos_o, _ = h.handle_text(999, "102010101")
    assert "102010101" in t_pos_o and "Ortaöğretim" in t_pos_o

    # İmam Hatip 2049 toggle test
    h.handle_callback(999, "setp:9008-0")
    t_before_ih, _ = h.handle_text(999, "/uygun")
    h.handle_callback(999, "t_ih")
    t_after_ih, _ = h.handle_text(999, "/uygun")
    assert t_before_ih != t_after_ih

    # Ön Lisans basket must remain untouched after Ortaöğretim edits!
    h.handle_callback(999, "setlvl:onlisans")
    t_bsk_on, _, _ = h.handle_callback(999, "basket")
    assert "15/30" in t_bsk_on

    # 5. AİS auto-parser test (both YÖKSİS & e-Okul Alan/Dal)
    sample_ais = (
        "ADI: MEHMET\nSOYADI: YILMAZ\nDOĞUM TARİHİ: 15.05.2001\nCİNSİYETİ: ERKEK\n"
        "e-Okul\n6006 - BİLİŞİM TEKNOLOJİLERİ (Dal: 2 - WEB PROGRAMCILIĞI)\nMezun - 10.06.2019"
    )
    t_ais, _ = h.handle_text(888, sample_ais)
    assert "Mehmet Yılmaz" in t_ais and "6006-2" in t_ais

    if test_store_path.exists():
        test_store_path.unlink()
    print("SELF_TEST_OK: Dual-level (Ön Lisans + Ortaöğretim) bot, Alan/Dal, 2049 İmam Hatip, AİS parser, and baskets verified!")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_self_test()
        sys.exit(0)
    eng_on = KPSSEngine(level="onlisans")
    eng_orta = KPSSEngine(level="orta")
    store = UserStore(USERS_DB_PATH, eng_on)
    cfg = load_or_ask_config()
    handler = KPSSBotHandler(eng_on, store, webapp_url=cfg.get("webapp_url", ""), eng_orta=eng_orta)
    TelegramPoller(cfg["bot_token"], handler).run()
