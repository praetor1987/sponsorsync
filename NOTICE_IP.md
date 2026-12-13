# Nota Juridica, Delimitare Proprietate Intelectuala & Licente Terte Parti

Document anexat repository-ului oficial de predare **SponsorSync Studio** (HACKSTAGE 2026, Tema #03 Parteneriate cu Branduri), redactat in conformitate cu **Art. 5.2, Art. 5.5, Art. 8.1-8.4, Art. 9.1-9.5 si Art. 10.2** din Regulamentul Oficial HACKSTAGE 2026 (Autentificare nr. 2301 / 03.12.2026, Organizator: SELLY MEDIA NETWORK S.R.L.).

---

## 1. Delimitare Proprietate Intelectuala (3 Categorii)

### Categoria A - Cod Original SponsorSync Studio (Eligibil Optiune IP Art. 8.4)
Cuprinde codul sursa Python Flask (`app.py`, `wsgi.py`, `sponsorsync_routes.py`, `utils/sponsorsync_service.py`, `utils/sponsorsync_enterprise.py`, `utils/hook_playbook.py`), logica de business (Brand Portal Smart Drop PDF/DOCX, Inbox Agentie cu Auto-Shortlist si conversie imutabila 1:1 `SELECT ... FOR UPDATE`, verificare `9:16` Safe-Zone + Chenar Rival 2D `v8vis:` + Hook Coach 0-3s cu 25 tipare pe 5 industrii, Offline Fallback Mode, semnare Brand 1-Click fara cont, audit trail, generare PDF `SHA-256`, Anexa Spark Ads DOCX, e-Factura XML UBL 2.1), schema SQL auto-bootstrap `"sponsorsync"` (22 tabele `bp_*`), sabloanele HTML/CSS/JS (inclusiv `templates/sponsorsync/sponsorsync_brand_briefs.html`), pitch deck-ul offline, materialele demo fictive (`static/samples/Brief_Contract_CitrusWave_2026.pdf`, `data/demo_clips/`) si identitatea vectoriala `static/images/logo.svg`, realizate pentru provocarea #03.

- **Titular initial:** Drepturile patrimoniale de autor apartin membrilor echipei **CRSS Team**. Drepturile morale raman autorilor.
- **Licenta de promovare (Art. 8.1):** Organizatorul si partenerii beneficiaza de licenta neexclusiva, gratuita, irevocabila pentru promovarea proiectului, demo-ului si pitch-ului.
- **Optiune IP 12 luni (Art. 8.4):** Organizatorul detine optiunea exclusiva timp de **12 luni** (pana la **13 Decembrie 2027**) de a achizitiona integral drepturile patrimoniale asupra Categoriei A pentru **1.000 EUR brut / proiect** in conditiile Regulamentului Oficial.
- **Disponibilitate Repository (Art. 5.5):** Prezentul repository (`https://github.com/praetor1987/sponsorsync`, branch `main`) ramane mentinut disponibil `read-only` pentru juriu si Organizator cel putin pana la **13 Decembrie 2027**.

### Categoria B - Componente Open-Source, Fonturi & Standarde Publice (Excluse din Cesiune)
Bibliotecile Open-Source Python listate in `requirements.txt` (`Flask`, `Werkzeug`, `Jinja2`, `gunicorn`, `psycopg2-binary`, `python-dotenv`, `reportlab`, `python-docx`, `qrcode`, `pillow`, `bcrypt`, `requests`, `openpyxl`, `defusedxml`, `pypdf`), fonturile locale din `static/fonts/` (`Space Grotesk`, `Inter`, `JetBrains Mono` sub SIL OFL 1.1; `DejaVu Sans`), precum si standardele publice (`UBL 2.1 / RO_CIUS`, `SHA-256`, `HTML5/CSS3`) raman supuse licentelor lor originale si sunt excluse expres din cesiunea exclusiva prevazuta la Art. 8.4.

### Categoria C - Infrastructura Gazda, Secrete & Unelte Locale (Excluse din Repository & Cesiune)
Serverele gazda, configuratiile Nginx/SSL/systemd, bazele de date live de productie, cheile API/SMTP/token-urile din `.env` si utilitarele locale de dezvoltare sau testare QA nu fac parte din acest repository si nu fac obiectul cesiunii IP.

---

## 2. Garantii Conformitate (Art. 9 & Art. 10.2)
1. **Zero Marci Comerciale Reale & Zero Date Personale Reale (Art. 9.1, 9.5):** Toate datele de seed, brandurile demo (`CitrusWave`, `FizzPop`, `SodaMax`, `NordicFizz`), conturile `.test` si clipul preview inclus sunt 100% sintetice/fictive.
2. **EU AI Act (Reg. UE 2024/1689) & Clauza Anti-Deepfake (Art. 9.2):** Toate evaluarile AI sunt marcate explicit in interfata si exporturi, iar declaratia anti-deepfake este impusa tehnic si contractual.
3. **GDPR Retentie Media 72h & Curatare Post-Eveniment (Art. 9.3):** Fisierele media temporare au expirare automata de maximum `72h` si curatare imediata din consola Admin; nicio cheie privata sau inregistrare de productie nu este inclusa in repository.
