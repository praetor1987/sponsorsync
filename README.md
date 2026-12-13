# SponsorSync Studio - HACKSTAGE 2026 (Tema #03 Brand Partnerships)

**SponsorSync Studio** este o platforma SaaS B2B pentru economia creatorilor (creator economy) construita de **CRSS Team** in cadrul **HACKSTAGE 2026** (12-13 Decembrie 2026, Bucuresti, Romania - Organizator: SELLY MEDIA NETWORK S.R.L.).

## Flux End-to-End (Faza 19 - 5 Pasi)
`Brand Portal Smart Drop PDF (AI 4/4) -> Inbox Agentie + Auto-Shortlist + Blocare 1:1 -> Creator Studio (Audit 9:16 + Chenar Rival 2D + Hook Coach 0-3s) -> Semnare Brand 1-Click QR (fara cont) -> Pachet Documente 100% Local (PDF SHA-256 + Anexa Spark Ads DOCX + e-Factura UBL 2.1 XML)`

- **Live Demo (Productie):** `https://cr-dev-2026.com/sponsorsync` (include `/sponsorsync/brand/briefs` si `/sponsorsync/request` fara cont)
- **Pitch Deck Offline (8 slide-uri 16:9):** `docs/pitch_deck_sponsorsync.html` (deschidere directa in browser, fonturi locale `../static/fonts/`, tema Editorial Luxury Dark/Light)
- **Clipuri Demo Pre-Incarcate (`data/demo_clips/`):** `clip_demo_v1_rival.mp4` (`FizzPop` la `00:04`) si `clip_demo_v2_clean.mp4` + contract PDF esantion `static/samples/Brief_Contract_CitrusWave_2026.pdf`
- **Nota Juridica, Licente & Transparenta AI:** `NOTICE_IP.md`, `THIRD_PARTY_NOTICES.md`, `AI_AND_OSS_DISCLOSURE.md`

---

## 1. Cele 4 Roluri & Offline Fallback Mode

| Rol | Cont obligatoriu | Capabilitati principale |
| :--- | :---: | :--- |
| **Agentie / Studio** | Da | Preia briefurile din **Inbox (`Cereri Branduri`)** cu **Auto-Shortlist** (top creatori in buget + blocare conflicte rivali) si **conversie imutabila 1:1** (`SELECT ... FOR UPDATE`), sau creeaza brief in 30s, genereaza link/QR si descarca pachetul final (PDF SHA-256, DOCX, XML). |
| **Creator** | Da | Acceseaza brief-ul, incarca clip vertical `9:16` (`.mp4`/`.mov` validat Magic Bytes, streaming `HTTP 206`) sau ruleaza 1-click clipurile demo din `data/demo_clips/`, inspecteaza **Chenarul Rival 2D** (`FizzPop` `00:04`), Safe-Zone si **Hook Coach 0-3s** (`utils/hook_playbook.py`, 25 tipare / 5 industrii), bifeaza declaratia obligatorie **anti-deepfake** si transparenta **EU AI Act**. |
| **Brand** | **Nu** (token / `/request`) | Poate initia briefuri prin **Smart Drop AI PDF/DOCX** (`/sponsorsync/brand/briefs` sau `/sponsorsync/request` fara cont) si acceseaza prin link/QR izolat (Anti-IDOR, fara parola) clipul `9:16` cu Chenar Rival, Hook Coach + delta V1->V2, aproba cu **1-click** si descarca instant pachetul de documente. |
| **Admin** | Da | Administreaza roluri si configuratii, comuta **AI Live vs. Offline Fallback Mode**, aplica politica de **retentie media GDPR 72h** si curatarea post-eveniment, verifica criptografic hash-urile `SHA-256` si monitorizeaza audit trail-ul. |

### Offline Fallback Mode (Rezilienta Art. 12.2)
Daca conexiunea la internet sau API-ul AI extern (`GEMINI_API_KEY`) nu este disponibil, aplicatia comuta automat (la timeout/eroare) sau manual din panoul Admin in **Offline Fallback Mode**:
- Toate fonturile (`Space Grotesk`, `Inter`, `JetBrains Mono`, `DejaVu Sans`) sunt gazduite **100% local** in `static/fonts/` (0 cereri catre CDN extern).
- Auditul video `9:16` + Safe-Zone ruleaza local determinist, iar generarea **PDF SHA-256**, **Anexa Spark Ads DOCX** si **e-Factura UBL 2.1 XML** functioneaza complet offline.

---

## 2. Rulare Locala in 60 de Secunde

### Cerinte
- Python `3.11+`
- PostgreSQL `14+` (orice baza goala, ex. `sponsorsync_db`; aplicatia creeaza automat schema dedicata `"sponsorsync"`, toate cele `22` de tabele `"sponsorsync".bp_*` si datele demo 100% fictive la prima pornire sub `pg_advisory_lock`).
- `ffmpeg` / `ffprobe` (optional, recomandat pentru extragerea rapida a cadrelor cheie `9:16` si detectia locala `volumedetect`; cand lipseste, aplicatia comuta automat pe fallback).

### Pasi de instalare
```bash
git clone https://github.com/praetor1987/sponsorsync.git
cd sponsorsync
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Completati in `.env` conexiunea PostgreSQL (`DATABASE_URL` sau `DB_HOST`/`DB_PORT`/`DB_NAME`/`DB_USER`/`DB_PASSWORD`) si `SECRET_KEY` (`GEMINI_API_KEY` este optional - cand lipseste, platforma ruleaza automat in **Offline Fallback Mode**).

Pornire server local (port `5012`):
```bash
python app.py
```
Deschideti in browser: `http://127.0.0.1:5012/sponsorsync` (verificare sanatate sistem: `http://127.0.0.1:5012/health`).

### Schema PostgreSQL Auto-Bootstrap (`"sponsorsync"`)
La pornire, `bootstrap_sponsorsync_db()` / `ensure_sponsorsync_tables()` creeaza idempotent (fara DDL destructiv) cele `22` de tabele din schema `"sponsorsync"`:
`bp_agencies`, `bp_analysis_cache`, `bp_audit_logs`, `bp_background_jobs`, `bp_brand_brief_dispatches`, `bp_brand_briefs`, `bp_brief_templates`, `bp_campaign_applications`, `bp_campaigns`, `bp_consents`, `bp_creator_oauth_tokens`, `bp_creator_socials`, `bp_creators`, `bp_deliverable_messages`, `bp_deliverables`, `bp_notification_settings`, `bp_notifications`, `bp_push_subscriptions`, `bp_rate_limits`, `bp_social_verifications`, `bp_system_config`, `bp_users`.

---

## 3. Transparenta Open-Source, Fonturi, Date & AI (Art. 5.2 & EU AI Act)

### 3.1 Biblioteci Open-Source (`requirements.txt`)
| Pachet | Rol Tehnic | Licenta Oficiala |
| :--- | :--- | :--- |
| `Flask` (`>=3.0,<4.0`) | Framework web & rutare API/SSR | BSD-3-Clause |
| `Werkzeug` (`>=3.0,<4.0`) | WSGI utilities, `ProxyFix`, `secure_filename` | BSD-3-Clause |
| `Jinja2` (`>=3.1.4,<4.0`) | Motor sabloane HTML cu auto-escaping | BSD-3-Clause |
| `gunicorn` (`>=22.0,<24.0`) | Server WSGI de productie | MIT |
| `psycopg2-binary` (`>=2.9.9,<3.0`) | Driver PostgreSQL cu interogari parametrizate `%s` | LGPL-3.0 |
| `python-dotenv` (`>=1.0.1,<2.0`) | Incarcare variabile `.env` prin cale absoluta | BSD-3-Clause |
| `reportlab` (`>=4.2.2,<5.0`) | Generare PDF conformitate cu amprenta `SHA-256` | BSD-3-Clause |
| `python-docx` (`>=1.1.2,<2.0`) | Generare Anexa contractuala Spark Ads `.docx` | MIT |
| `qrcode` (`>=7.4.2,<9.0`) | Generare QR SVG/PNG locala pentru Brand 1-Click | BSD-3-Clause |
| `pillow` (`>=10.4.0,<12.0`) | Procesare imagini & inspectie geometrica | HPND / MIT-CMU |
| `bcrypt` (`>=4.2.0,<5.0`) | Hashing criptografic parole | Apache-2.0 |
| `requests` (`>=2.32.3,<3.0`) | Client HTTP defensiv cu timeout | Apache-2.0 |
| `defusedxml` (`>=0.7.1,<1.0`) | Protectie Anti-XXE pentru e-Factura XML | PSF-2.0 |
| `pypdf` (`>=4.0.0,<6.0`) | Parsare in-RAM brief-uri PDF | BSD-3-Clause |

### 3.2 Fonturi Gazduite 100% Local (`static/fonts/`)
| Familie Font | Fisiere Locale | Licenta | Utilizare |
| :--- | :--- | :--- | :--- |
| **Space Grotesk** | `space-grotesk-latin.woff2`, `space-grotesk-latin-ext.woff2` | SIL OFL 1.1 | Titluri, display UI |
| **Inter** | `inter-latin.woff2`, `inter-latin-ext.woff2` | SIL OFL 1.1 | Interfata, tabele, formulare |
| **JetBrains Mono** | `jetbrains-mono-latin.woff2`, `jetbrains-mono-latin-ext.woff2` | SIL OFL 1.1 | Hash `SHA-256`, timestamp audit, XML |
| **DejaVu Sans** | `DejaVuSans*.ttf` (Regular, Bold, Oblique, BoldOblique) | Bitstream Vera / Arev | Generare PDF ReportLab cu diacritice RO autentice |

### 3.3 Seturi de Date 100% Fictive (Art. 9.1 & Art. 9.5)
- Toate brandurile, campaniile, creatorii, CUI-urile, IBAN-urile, adresele si clipul preview (`static/media/login_preview_9x16.mp4`) sunt **100% fictive / sintetice** (ex. `CitrusWave`, `FizzPop`, `SodaMax`, `NordicFizz`, conturi `.test`).
- **Zero marci comerciale reale** si **zero date personale ale unor persoane reale** nu sunt incluse in repository sau trimise catre servicii AI externe.

### 3.4 Instrumente AI & Conformitate EU AI Act (Reg. UE 2024/1689)
- **Asistenta AI la dezvoltare:** Structurarea proiectului, asistenta la scrierea/auditul codului si validarea WCAG/securitate au utilizat asistentul AI **Antigravity (Gemini)** sub coordonarea, decizia si verificarea integrala a echipei CRSS Team.
- **Transparenta AI in produs:** Orice analiza video, rezumat sau recomandare generata/asistata de AI (atat prin Google Gemini API in modul Live, cat si prin motorul euristic local in **Offline Fallback Mode**) este etichetata explicit in UI, in rapoartele PDF `SHA-256` si in metadatele de audit.

---

## 4. Securitate, GDPR 72h & Anti-Deepfake
- **OWASP:** Interogari SQL exclusiv parametrizate (`%s`), cookie-uri `HttpOnly` + `SameSite=Lax` + `Secure` (in productie), validare Magic Bytes pe upload (`.mp4`/`.mov`, limita `25 MB`), protectie Anti-IDOR pe tokenul Brand 1-Click, protectie Anti-XXE (`defusedxml`) pe e-Factura XML si CSP restrictiv `'self'`.
- **Single-Sink Email (Mediu Demo/Audit):** In modul sandbox (`SPONSORSYNC_EMAIL_SANDBOX_MODE=true`), 100% din emailurile emise de aplicatie sunt redirectionate exclusiv catre adresa configurata in `EMAIL_SANDBOX_SINK` (`praetor19876@gmail.com`).
- **GDPR Retentie Media 72h:** Clipurile incarcate au durata de viata maxima de `72h` cu stergere automata + buton de curatare imediata post-eveniment in consola Admin.
- **Clauza Anti-Deepfake (Art. 9.2):** Bifa obligatorie la upload Creator si clauza contractuala inserata automat in PDF-ul `SHA-256` si in Anexa Spark Ads `.docx`.
