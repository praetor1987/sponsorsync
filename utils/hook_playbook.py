"""
SponsorSync Studio - Short-Form 3-Second Hook Playbook & Retention Evaluator.
Provides curated high-retention 0-3s hook patterns (TikTok / Reels / Shorts) across
5 industries for RAG/few-shot grounding in Gemini Vision AND deterministic offline fallback.

Strict compliance:
- 7-bit ASCII source file (Romanian UI diacritics emitted via \\uXXXX escapes).
- Zero external API dependencies or real commercial trademarks (Hackstage Art. 9.1).
"""

from typing import Any, Dict, List, Optional


HOOK_PLAYBOOK: Dict[str, List[Dict[str, str]]] = {
    "bauturi": [
        {
            "id": "bev_sensory_pop",
            "pattern": "Sensory Close-Up + Sound Pop (0.5s)",
            "visual": "Cadru macro pe doza {brand} rece cu pic\u0103turi de condens; deschide doza chiar \u00een fa\u021ba microfonului \u00een prima secund\u0103.",
            "spoken": "Sunetul \u0103sta \u00eenseamn\u0103 un singur lucru: a \u00eenceput seara cu {brand}.",
            "why": "Sunetul crisp + mi\u0219carea rapid\u0103 opresc scroll-ul \u00een sub 0.8s.",
            "lift": "+26% reten\u021bie 3s",
        },
        {
            "id": "bev_pov_festival",
            "pattern": "POV Backstage / Crowd Reveal",
            "visual": "Mi\u0219care rapid\u0103 de camer\u0103 de la mul\u021bime / scen\u0103 direct pe doza {brand} ridicat\u0103 \u00een prim-plan \u00een zona central\u0103 9:16.",
            "spoken": "Ora 22:00 la festival \u0219i toat\u0103 lumea m\u0103 \u00eentreab\u0103 cum mai am energie \u2014 uite secretul: {brand}.",
            "why": "Contextul POV autentic scade senza\u021bia de reclam\u0103 clasic\u0103 \u0219i cre\u0219te timpul mediu de vizionare.",
            "lift": "+31% reten\u021bie 3s",
        },
        {
            "id": "bev_pattern_interrupt",
            "pattern": "Pattern Interrupt (Contrast Cald/Rece)",
            "visual": "Intrare brusc\u0103 cu ghea\u021b\u0103 sau schimbare de unghi \u00een secunda 1, cu eticheta {brand} perfect lizibil\u0103 \u00een centrul ecranului.",
            "spoken": "Dac\u0103 stai 8 ore \u00een picioare la concert, ai nevoie de o singur\u0103 chestie rece \u00een m\u00e2n\u0103{promo_tail}.",
            "why": "Adresarea direct\u0103 pe o problem\u0103 real\u0103 creeaz\u0103 identificare instantanee cu privitorul.",
            "lift": "+22% reten\u021bie 3s",
        },
        {
            "id": "bev_challenge_3s",
            "pattern": "Curiosity Gap + Test Rapid",
            "visual": "Creatorul prive\u0219te direct \u00een camer\u0103, arat\u0103 produsul {brand} \u0219i pune pe ecran un text scurt sus (deasupra Safe-Zone).",
            "spoken": "Am testat dac\u0103 {brand} chiar te \u021bine treaz p\u00e2n\u0103 la ultimul set \u2014 nu m\u0103 a\u0219teptam la asta.",
            "why": "Bucla de curiozitate oblig\u0103 privitorul s\u0103 r\u0103m\u00e2n\u0103 p\u00e2n\u0103 la final.",
            "lift": "+28% reten\u021bie 3s",
        },
        {
            "id": "bev_social_proof",
            "pattern": "Social Proof cu Prietenii",
            "visual": "Doi prieteni ciocnesc dozele {brand} spre camer\u0103 \u00een primele 2 secunde, lumin\u0103 cald\u0103 de apus.",
            "spoken": "Nu po\u021bi s\u0103 vii cu ga\u0219ca la festival f\u0103r\u0103 ritualul \u0103sta cu {brand}.",
            "why": "Emo\u021bia de grup genereaz\u0103 share-uri organice \u0219i comentarii.",
            "lift": "+24% reten\u021bie 3s",
        },
    ],
    "festival": [
        {
            "id": "fest_backstage_access",
            "pattern": "Exclusive Backstage Pass POV",
            "visual": "Panoramare rapid\u0103 din culise spre lumini \u0219i mul\u021bime, trec\u00e2nd br\u0103\u021bara/badge-ul {brand} prin fa\u021ba lentilei la 00:01.",
            "spoken": "Vino cu mine 15 secunde unde nu intr\u0103 aproape nimeni \u2014 backstage cu {brand}.",
            "why": "Accesul exclusiv declan\u0219eaz\u0103 instant curiozitatea FOMO.",
            "lift": "+34% reten\u021bie 3s",
        },
        {
            "id": "fest_countdown_drop",
            "pattern": "Audio Drop + Schimbare de Cadru",
            "visual": "Dou\u0103 t\u0103ieturi scurte pe beat (0.8s fiecare) din fa\u021ba scenei, apoi prim-plan clar pe creator + {brand}.",
            "spoken": "3 secunde p\u00e2n\u0103 la cel mai nebun moment al serii{promo_tail}!",
            "why": "T\u0103ieturile rapide sincronizate pe ritm cresc rata de watch-through.",
            "lift": "+29% reten\u021bie 3s",
        },
        {
            "id": "fest_insider_tip",
            "pattern": "Insider Hack de Festival",
            "visual": "Creatorul face semn s\u0103 te apropii de camer\u0103, fundal cu scena principal\u0103 luminat\u0103.",
            "spoken": "Dac\u0103 ajungi azi la festival, nu rata zona {brand} \u2014 uite ce prime\u0219ti gratuit.",
            "why": "Valoarea practic\u0103 imediat\u0103 determin\u0103 salv\u0103ri (Saves) masive.",
            "lift": "+27% reten\u021bie 3s",
        },
        {
            "id": "fest_crowd_question",
            "pattern": "Vox-Pop Rapid (Microfon \u00een Mul\u021bime)",
            "visual": "Cadru str\u00e2ns dinamic cu un participant real z\u00e2mbind, logo {brand} vizibil curat \u00een prim-plan.",
            "spoken": "Am \u00eentrebat 5 oameni din fa\u021ba scenei care a fost surpriza serii cu {brand}.",
            "why": "Reac\u021biile reale ale oamenilor cresc credibilitatea de 2x.",
            "lift": "+25% reten\u021bie 3s",
        },
        {
            "id": "fest_before_after",
            "pattern": "Contrast Zi vs. Noapte (Transition)",
            "visual": "Tranzi\u021bie snap cu m\u00e2na peste camer\u0103 de la preg\u0103tirea de dup\u0103-amiaz\u0103 la explozia de lumini de sear\u0103.",
            "spoken": "Cum a \u00eenceput ziua vs. cum ne-am trezit \u00een fa\u021ba scenei cu {brand}.",
            "why": "Tranzi\u021bia vizual\u0103 creeaz\u0103 un loop natural (re-watches).",
            "lift": "+30% reten\u021bie 3s",
        },
    ],
    "fintech": [
        {
            "id": "fin_speed_demo",
            "pattern": "Cronometru Live 2 Secunde",
            "visual": "Prim-plan clar pe telefon ating\u00e2nd POS-ul la stand cu interfa\u021ba {brand}, bifa verde de plat\u0103 instant.",
            "spoken": "C\u00e2t dureaz\u0103 s\u0103 pl\u0103te\u0219ti la coad\u0103 f\u0103r\u0103 portofel cu {brand}? Dou\u0103 secunde, uit\u0103-te!",
            "why": "Demonstra\u021bia vizual\u0103 instant elimin\u0103 ne\u00eencrederea \u00een aplica\u021biile financiare.",
            "lift": "+28% reten\u021bie 3s",
        },
        {
            "id": "fin_pain_point",
            "pattern": "Stop Gre\u0219eal\u0103 Costisitoare",
            "visual": "Creatorul opre\u0219te un prieten care scoate cash / card clasic, ar\u0103t\u00e2nd telefonul cu {brand}.",
            "spoken": "Stop! Nu mai pl\u0103ti comisioane inutile la festival c\u00e2nd ai {brand}{promo_tail}.",
            "why": "Aversiunea la pierdere financiar\u0103 capteaz\u0103 instant aten\u021bia.",
            "lift": "+32% reten\u021bie 3s",
        },
        {
            "id": "fin_split_bill",
            "pattern": "Situa\u021bie Relatable (Split Bill \u00een Ga\u0219c\u0103)",
            "visual": "Trei prieteni la teras\u0103, ecranul telefonului {brand} ridicat spre camer\u0103 cu suma \u00eemp\u0103r\u021bit\u0103 pe loc.",
            "spoken": "Cine a pl\u0103tit biletele \u0219i cine a uitat s\u0103 trimit\u0103 banii? Cu {brand} rezolvi \u00een 3 tap-uri.",
            "why": "Scenariul universal din grupuri genereaz\u0103 tag-uri \u00een comentarii.",
            "lift": "+24% reten\u021bie 3s",
        },
        {
            "id": "fin_cashback_reveal",
            "pattern": "Reveal Economie Concret\u0103 (Cifr\u0103 \u00een 1s)",
            "visual": "Text scurt curat \u00een zona superioar\u0103 Safe-Zone + creatorul ar\u0103t\u00e2nd notificarea de cashback {brand}.",
            "spoken": "Tocmai am recuperat bani din prima plat\u0103 pe ziua de azi \u2014 uite cum func\u021bioneaz\u0103 {brand}.",
            "why": "Cifrele concrete \u00een primele 2 secunde cresc CTR-ul pe cod promo.",
            "lift": "+27% reten\u021bie 3s",
        },
        {
            "id": "fin_myth_buster",
            "pattern": "Demontare Mit Rapid",
            "visual": "Mi\u0219care energic\u0103 spre camer\u0103 cu telefonul \u00een m\u00e2n\u0103, iluminare curat\u0103.",
            "spoken": "Toat\u0103 lumea crede c\u0103 \u00ee\u021bi ia 3 zile s\u0103 deschizi cont \u2014 cu {brand} mi-a luat 90 de secunde.",
            "why": "Contrasteaz\u0103 o convingere comun\u0103 \u0219i men\u021bine aten\u021bia.",
            "lift": "+23% reten\u021bie 3s",
        },
    ],
    "beauty": [
        {
            "id": "bty_texture_macro",
            "pattern": "Texture & Glow Close-Up (ASMR Vizual)",
            "visual": "Cadru luminos de aproape pe aplicarea produsului {brand} \u00een lumin\u0103 natural\u0103 cald\u0103 (f\u0103r\u0103 oglindire etichet\u0103).",
            "spoken": "Textura asta de la {brand} chiar rezist\u0103 10 ore de dans f\u0103r\u0103 retu\u0219?",
            "why": "Macro-urile curate de textur\u0103 au cea mai mare rat\u0103 de reten\u021bie pe Beauty.",
            "lift": "+31% reten\u021bie 3s",
        },
        {
            "id": "bty_grwm_countdown",
            "pattern": "GRWM 60s sub Presiune de Timp",
            "visual": "Creatorul se preg\u0103te\u0219te rapid \u00een fa\u021ba camerei \u0219i ridic\u0103 produsul {brand} \u00een secunda 2.",
            "spoken": "Am 5 minute s\u0103 fiu gata de concert \u2014 singurul produs pe care m\u0103 bazez e {brand}.",
            "why": "Urgen\u021ba natural\u0103 face ritmul alert din prima secund\u0103.",
            "lift": "+28% reten\u021bie 3s",
        },
        {
            "id": "bty_half_face",
            "pattern": "Split Test / Rezultat Instant",
            "visual": "Arat\u0103 diferen\u021ba imediat\u0103 \u00een lumin\u0103 natural\u0103 cu ambalajul {brand} clar \u00een m\u00e2n\u0103.",
            "spoken": "Uite diferen\u021ba dup\u0103 o singur\u0103 aplicare cu {brand}{promo_tail}.",
            "why": "Dovada vizual\u0103 direct\u0103 cre\u0219te inten\u021bia de cump\u0103rare.",
            "lift": "+29% reten\u021bie 3s",
        },
        {
            "id": "bty_bag_essential",
            "pattern": "What's In My Festival Bag (1 Item)",
            "visual": "Scoate {brand} direct dintr-o geant\u0103 mic\u0103 spre obiectiv \u00een primele 1.5s.",
            "spoken": "Dac\u0103 ai loc pentru un singur produs \u00een geant\u0103 disear\u0103, ia {brand}.",
            "why": "Simplificarea alegerii creeaz\u0103 dorin\u021b\u0103 imediat\u0103.",
            "lift": "+24% reten\u021bie 3s",
        },
        {
            "id": "bty_honest_review",
            "pattern": "Verdict Sincer dup\u0103 7 Zile",
            "visual": "Prim-plan autentic, contact vizual direct, eticheta {brand} orientat\u0103 corect spre camer\u0103.",
            "spoken": "Am folosit {brand} toat\u0103 s\u0103pt\u0103m\u00e2na \u0219i \u00ee\u021bi spun sincer dac\u0103 merit\u0103 hype-ul.",
            "why": "Tonul onest bate scripturile promo\u021bionale rigide.",
            "lift": "+26% reten\u021bie 3s",
        },
    ],
    "general": [
        {
            "id": "gen_motion_open",
            "pattern": "Action-First Opening (Mi\u0219care \u00een 0.5s)",
            "visual": "\u00cencepe direct \u00een mi\u0219care (ridic\u00e2nd {brand} \u00een centrul cadrului 9:16), f\u0103r\u0103 pauz\u0103 static\u0103 sau 'Salutare tuturor'.",
            "spoken": "Cel mai simplu mod s\u0103 scapi de stresul \u0103sta azi: uit\u0103-te ce face {brand}.",
            "why": "Eliminarea salutului clasic salveaz\u0103 p\u00e2n\u0103 la 35% din audien\u021b\u0103 \u00een primele 3s.",
            "lift": "+27% reten\u021bie 3s",
        },
        {
            "id": "gen_curiosity_secret",
            "pattern": "Curiosity Hook (Promisiune Clar\u0103)",
            "visual": "Cadru luminos dinamic, produsul {brand} clar vizibil \u00een zona sigur\u0103 (deasupra zonei de descriere).",
            "spoken": "Am descoperit un truc cu {brand} pe care aproape nimeni nu-l folose\u0219te \u00eenc\u0103{promo_tail}.",
            "why": "Curiozitatea pozitiv\u0103 men\u021bine privitorul peste pragul critic de 3 secunde.",
            "lift": "+25% reten\u021bie 3s",
        },
        {
            "id": "gen_before_after",
            "pattern": "Contrast Instant \u00cenainte / Dup\u0103",
            "visual": "Arat\u0103 rezultatul final cu {brand} chiar din secunda 1, apoi explic\u0103 rapid cum ai ajuns acolo.",
            "spoken": "Rezultatul \u0103sta mi-a luat 2 minute cu {brand} \u2014 uite exact cum.",
            "why": "Inversarea pove\u0219tii (rezultatul la \u00eenceput) cre\u0219te dramatic reten\u021bia.",
            "lift": "+30% reten\u021bie 3s",
        },
        {
            "id": "gen_pov_story",
            "pattern": "Mini-Poveste POV Autentic\u0103",
            "visual": "Camer\u0103 din m\u00e2n\u0103, lumin\u0103 natural\u0103, integrare organic\u0103 a produsului {brand} \u00een primele 2s.",
            "spoken": "Nu credeam c\u0103 o s\u0103 recomand {brand}, p\u00e2n\u0103 c\u00e2nd l-am pus la test azi.",
            "why": "Tensiunea narativ\u0103 scurt\u0103 umanizeaz\u0103 integrarea comercial\u0103.",
            "lift": "+24% reten\u021bie 3s",
        },
        {
            "id": "gen_three_reasons",
            "pattern": "Listicle Rapid (10 Secunde)",
            "visual": "Trei t\u0103ieturi dinamice cu produsul {brand} \u00een prim-plan, ritm alert.",
            "spoken": "Singurul motiv pentru care {brand} e mereu cu mine \u00een deplas\u0103ri{promo_tail}.",
            "why": "Structura clar\u0103 d\u0103 privitorului o promisiune scurt\u0103 \u0219i u\u0219or de urm\u0103rit.",
            "lift": "+21% reten\u021bie 3s",
        },
    ],
}


def get_playbook_patterns_for_industry(industry_category: str = "general") -> List[Dict[str, str]]:
    """Returns curated high-retention 0-3s hook patterns for the target industry."""
    cat = (industry_category or "general").strip().lower()
    if cat in HOOK_PLAYBOOK:
        return list(HOOK_PLAYBOOK[cat])
    return list(HOOK_PLAYBOOK["general"])


def format_playbook_for_gemini_prompt(
    industry_category: str,
    brand_name: str,
    promo_code: str = "",
) -> str:
    """Formats top 4 industry hook patterns for compact RAG grounding inside Gemini Vision prompt."""
    patterns = get_playbook_patterns_for_industry(industry_category)[:4]
    brand_clean = (brand_name or "Brand").strip()
    promo_tail = f" (cod {promo_code.strip()})" if (promo_code or "").strip() else ""
    lines: List[str] = []
    for idx, p in enumerate(patterns, 1):
        vis = p["visual"].format(brand=brand_clean, promo_tail=promo_tail)
        spk = p["spoken"].format(brand=brand_clean, promo_tail=promo_tail)
        lines.append(
            f"  H{idx} [{p['pattern']} | {p['lift']}]: Visual=\"{vis}\" | Spoken=\"{spk}\""
        )
    return "\n".join(lines)


def build_tailored_hook_suggestions(
    industry_category: str,
    brand_name: str,
    promo_code: str = "",
    limit: int = 3,
) -> List[Dict[str, str]]:
    """Generates tailored ready-to-film 3-second hook cards grounded in the curated playbook."""
    patterns = get_playbook_patterns_for_industry(industry_category)[:max(1, min(4, int(limit)))]
    brand_clean = (brand_name or "Brand").strip()
    promo_tail = f" cu codul {promo_code.strip()}" if (promo_code or "").strip() else ""
    out: List[Dict[str, str]] = []
    for p in patterns:
        out.append({
            "pattern": p["pattern"],
            "visual_action": p["visual"].format(brand=brand_clean, promo_tail=promo_tail),
            "spoken_line": p["spoken"].format(brand=brand_clean, promo_tail=promo_tail),
            "why": p["why"],
            "estimated_lift": p["lift"],
        })
    return out


def normalize_hook_analysis(
    raw_hook: Optional[Dict[str, Any]],
    industry_category: str,
    brand_name: str,
    promo_code: str = "",
    is_offline: bool = False,
    first_3s_visual_ok: bool = True,
    is_muted: bool = False,
    is_vertical: bool = True,
) -> Dict[str, Any]:
    """
    Normalizes Gemini hook evaluation OR computes a deterministic offline playbook analysis.
    Guarantees consistent schema for Creator Studio UI, Brand View badge, and PDF export.
    """
    fallback_suggestions = build_tailored_hook_suggestions(
        industry_category=industry_category,
        brand_name=brand_name,
        promo_code=promo_code,
        limit=3,
    )

    if isinstance(raw_hook, dict) and raw_hook.get("score") is not None:
        try:
            score = int(round(float(raw_hook.get("score"))))
        except Exception:
            score = 72
        score = max(15, min(99, score))
        status = "strong" if score >= 75 else ("medium" if score >= 55 else "weak")
        status_label = (
            "Hook puternic" if status == "strong"
            else ("Hook mediu \u2014 poate fi \u00eembun\u0103t\u0103\u021bit" if status == "medium" else "Hook slab \u2014 risc ridicat de scroll")
        )
        diagnosis = str(raw_hook.get("diagnosis") or "").strip()
        if not diagnosis:
            diagnosis = (
                "Primele 3 secunde capteaz\u0103 clar aten\u021bia \u0219i integreaz\u0103 produsul natural \u00een cadru."
                if status == "strong"
                else "Primele 3 secunde pot pierde privitori; adaug\u0103 mi\u0219care rapid\u0103 \u0219i un prim-plan clar pe produs."
            )
        weak_reasons = [
            str(x).strip()
            for x in (raw_hook.get("weak_reasons") or [])
            if str(x).strip()
        ][:4]

        raw_sugs = raw_hook.get("suggested_hooks") or []
        parsed_sugs: List[Dict[str, str]] = []
        for s in raw_sugs:
            if not isinstance(s, dict):
                continue
            vis = str(s.get("visual_action") or s.get("visual") or "").strip()
            spk = str(s.get("spoken_line") or s.get("spoken") or "").strip()
            pat = str(s.get("pattern") or "Tipar reten\u021bie 3s").strip()
            why = str(s.get("why") or "Cre\u0219te reten\u021bia \u00een primele 3 secunde pe TikTok/Reels.").strip()
            lift = str(s.get("estimated_lift") or s.get("lift") or "+24% reten\u021bie 3s").strip()
            if vis or spk:
                parsed_sugs.append({
                    "pattern": pat[:80],
                    "visual_action": vis[:220],
                    "spoken_line": spk[:220],
                    "why": why[:160],
                    "estimated_lift": lift[:40],
                })
        if len(parsed_sugs) < 2:
            for fb in fallback_suggestions:
                if len(parsed_sugs) >= 3:
                    break
                parsed_sugs.append(fb)

        return {
            "score": score,
            "status": status,
            "status_label": status_label,
            "needs_improvement": bool(score < 75),
            "diagnosis": diagnosis[:240],
            "weak_reasons": weak_reasons,
            "suggested_hooks": parsed_sugs[:3],
            "playbook_industry": (industry_category or "general").strip().lower(),
            "playbook_size": sum(len(v) for v in HOOK_PLAYBOOK.values()),
            "source": "gemini_live_playbook",
        }

    # Deterministic local fallback evaluation (Offline Mode / no Gemini response)
    score = 84
    weak_reasons = []
    if not first_3s_visual_ok:
        score -= 30
        weak_reasons.append("Produsul sponsorului nu domin\u0103 primele 3 secunde din cadru.")
    if is_muted:
        score -= 18
        weak_reasons.append("Lips\u0103 energie audio / voiceover \u00een deschiderea clipului.")
    if not is_vertical:
        score -= 16
        weak_reasons.append("Format orizontal (16:9) \u2014 scade reten\u021bia pe feed-ul vertical 9:16.")

    score = max(28, min(92, score))
    status = "strong" if score >= 75 else ("medium" if score >= 55 else "weak")
    status_label = (
        "Hook puternic" if status == "strong"
        else ("Hook mediu \u2014 poate fi \u00eembun\u0103t\u0103\u021bit" if status == "medium" else "Hook slab \u2014 risc ridicat de scroll")
    )
    diagnosis = (
        "Deschidere energic\u0103 \u00een format 9:16 cu produsul prezent rapid \u00een primele 3 secunde \u2014 reten\u021bie estimat\u0103 ridicat\u0103."
        if status == "strong"
        else (
            "Deschiderea respect\u0103 formatul vertical \u0219i semnalele de baz\u0103; po\u021bi testa una dintre variantele de mai jos pentru reten\u021bie maxim\u0103."
            if status == "medium"
            else "Deschiderea are semnale de pierdere de aten\u021bie \u00een primele 3s \u2014 aplic\u0103 unul dintre hook-urile validate de mai jos."
        )
    )
    return {
        "score": score,
        "status": status,
        "status_label": status_label,
        "needs_improvement": bool(score < 75),
        "diagnosis": diagnosis,
        "weak_reasons": weak_reasons,
        "suggested_hooks": fallback_suggestions[:3],
        "playbook_industry": (industry_category or "general").strip().lower(),
        "playbook_size": sum(len(v) for v in HOOK_PLAYBOOK.values()),
        "source": "offline_playbook",
    }
