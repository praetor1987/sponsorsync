# SponsorSync Studio - HACKSTAGE 2026 (Tema #03 Brand Partnerships)

**SponsorSync Studio** este o platforma SaaS B2B pentru economia creatorilor (creator economy) construita de **CRSS Team** in cadrul **HACKSTAGE 2026** (12-13 Decembrie 2026, Bucuresti, Romania - Organizator: SELLY MEDIA NETWORK S.R.L.).

## Flux End-to-End (Core Pipeline)
`Brief in 30s -> Verificare AI video 9:16 cu Safe-Zone -> Semnare brand 1-click (fara cont) -> Pachet documente 100% local (PDF SHA-256 + Anexa Spark Ads DOCX + e-Factura UBL 2.1 XML)`

- **Live Demo (Productie):** `https://cr-dev-2026.com/sponsorsync`
- **Pitch Deck Offline (6 slide-uri 16:9):** `docs/pitch_deck_sponsorsync.html` (deschidere directa in browser, fara dependente externe)
- **Nota Juridica & Delimitare IP (Art. 8.4):** `NOTICE_IP.md`

---

## 1. Cele 4 Roluri & Offline Fallback Mode

| Rol | Cont obligatoriu | Capabilitati principale |
| :--- | :---: | :--- |
| **Agentie / Studio** | Da | Creeaza brief-ul in 30s din template-uri de industrie, defineste buget (`NUMERIC`), exclusivitate si branduri interzise, asigneaza creatorul, urmareste statusurile si descarca pachetul final (PDF SHA-256, DOCX, XML). |
| **Creator** | Da | Acceseaza brief-ul, incarca clip vertical `9:16` (`.mp4`/`.mov` validat Magic Bytes, streaming `HTTP 206`), inspecteaza overlay-ul Safe-Zone (TikTok / Reels / Shorts) si verdictul AI, bifeaza declaratia obligatorie **anti-deepfake** si transparenta **EU AI Act**. |
| **Brand** | **Nu** (token) | Acceseaza prin link/QR cu token criptografic izolat (Anti-IDOR, fara inregistrare sau parola), vizioneaza clipul `9:16` cu Safe-Zone si raportul AI, aproba cu **1-click** sau cere revizii cu timestamp salvat in audit log, descarca instant pachetul de documente. |
| **Admin** | Da | Administreaza roluri si configuratii, comuta **AI Live vs. Offline Fallback Mode**, aplica politica de **retentie media GDPR 72h** si curatarea post-eveniment, verifica criptografic hash-urile `SHA-256` si monitorizeaza audit trail-ul. |

### Offline Fallback Mode (Rezilienta Art. 12.2)
Daca conexiunea la internet sau API-ul AI extern (`GEMINI_API_KEY`) nu este disponibil, aplicatia comuta automat (la timeout/eroare) sau manual din panoul Admin in **Offline Fallback Mode**:
- Toate fonturile (`Space Grotesk`, `Inter`, `JetBrains Mono`, `DejaVu Sans`) sunt gazduite **100% local** in `static/fonts/` (0 cereri catre CDN extern).
- Auditul video `9:16` + Safe-Zone ruleaza local determinist, iar generarea **PDF SHA-256**, **Anexa Spark Ads DOCX** si **e-Factura UBL 2.1 XML** functioneaza complet offline.

---

## 2. Rulare Locala in 60 de Secunde

### Cerinte
- Python `3.11+`
- PostgreSQL `14+` (orice baza goala, ex. `sponsorsync_db`; aplicatia creeaza automat schema dedicata `"sponsorsync"`, toate cele `20` de tabele `"sponsorsync".bp_*` si datele demo 100% fictive la prima pornire sub `pg_advisory_lock`).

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
La pornire, `bootstrap_sponsorsync_db()` / `ensure_sponsorsync_tables()` creeaza idempotent (fara DDL destructiv) cele `20` de tabele din schema `"sponsorsync"`:
`bp_agencies`, `bp_analysis_cache`, `bp_audit_logs`, `bp_background_jobs`, `bp_brief_templates`, `bp_campaign_applications`, `bp_campaigns`, `bp_consents`, `bp_creator_oauth_tokens`, `bp_creator_socials`, `bp_creators`, `bp_deliverable_messages`, `bp_deliverables`, `bp_notification_settings`, `bp_notifications`, `bp_push_subscriptions`, `bp_rate_limits`, `bp_social_verifications`, `bp_system_config`, `bp_users`.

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
| `openpyxl` (`>=3.1.5,<4.0`) | Export rapoarte structurate `.xlsx` | MIT |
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
