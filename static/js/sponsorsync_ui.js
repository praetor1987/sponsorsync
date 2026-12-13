/**
 * SponsorSync Studio Shared UI Module:
 * 1. Header Icon Utility Controls (Book Guide, Bell + Counter, User Profile, Log in/out, RO/US SVG Flags).
 * 2. Floating Glassmorphism Field Tooltips (hover/focus/tap, Escape close - Global Rule 6).
 * 3. Hermetic "Log out" action returning strictly to /sponsorsync Login (Zero Host Identity Leak).
 * UTF-8 Romanian diacritics UI compliance.
 */
(function () {
    "use strict";

    var ICON_BOOK = "<svg width='17' height='17' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z'></path><path d='M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z'></path></svg>";
    var ICON_BELL = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.1' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9'></path><path d='M13.73 21a2 2 0 0 1-3.46 0'></path></svg>";
    var ICON_USER = "<svg width='17' height='17' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2'></path><circle cx='12' cy='7' r='4'></circle></svg>";
    var ICON_SUN = "<svg width='17' height='17' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><circle cx='12' cy='12' r='4'></circle><line x1='12' y1='2' x2='12' y2='4'></line><line x1='12' y1='20' x2='12' y2='22'></line><line x1='4.93' y1='4.93' x2='6.34' y2='6.34'></line><line x1='17.66' y1='17.66' x2='19.07' y2='19.07'></line><line x1='2' y1='12' x2='4' y2='12'></line><line x1='20' y1='12' x2='22' y2='12'></line><line x1='6.34' y1='17.66' x2='4.93' y2='19.07'></line><line x1='19.07' y1='4.93' x2='17.66' y2='6.34'></line></svg>";
    var ICON_MOON = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z'></path></svg>";
    var ICON_SYNC_PLAY = "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' aria-hidden='true'><path d='M5.5 7.5A8 8 0 0 1 18.5 7.5' stroke='currentColor' stroke-width='2' stroke-linecap='round' opacity='0.72'/><path d='M18.5 16.5A8 8 0 0 1 5.5 16.5' stroke='currentColor' stroke-width='2' stroke-linecap='round' opacity='0.72'/><polygon points='10,8.2 16.8,12 10,15.8' fill='currentColor'/></svg>";
    var FLAG_RO_SVG = "<svg class='ss-flag-svg' viewBox='0 0 24 16' aria-hidden='true'><rect x='0' y='0' width='8' height='16' fill='#002B7F'/><rect x='8' y='0' width='8' height='16' fill='#FCD116'/><rect x='16' y='0' width='8' height='16' fill='#CE1126'/></svg>";
    var FLAG_US_SVG = "<svg class='ss-flag-svg' viewBox='0 0 24 16' aria-hidden='true'><rect x='0' y='0' width='24' height='16' fill='#FFFFFF'/><rect y='0' width='24' height='2.2' fill='#B22234'/><rect y='4.4' width='24' height='2.2' fill='#B22234'/><rect y='8.8' width='24' height='2.2' fill='#B22234'/><rect y='13.2' width='24' height='2.8' fill='#B22234'/><rect x='0' y='0' width='11' height='8.8' fill='#3C3B6E'/><circle cx='2.5' cy='2.2' r='0.65' fill='#FFFFFF'/><circle cx='5.5' cy='2.2' r='0.65' fill='#FFFFFF'/><circle cx='8.5' cy='2.2' r='0.65' fill='#FFFFFF'/><circle cx='4' cy='4.4' r='0.65' fill='#FFFFFF'/><circle cx='7' cy='4.4' r='0.65' fill='#FFFFFF'/><circle cx='2.5' cy='6.6' r='0.65' fill='#FFFFFF'/><circle cx='5.5' cy='6.6' r='0.65' fill='#FFFFFF'/><circle cx='8.5' cy='6.6' r='0.65' fill='#FFFFFF'/></svg>";

    var FIELD_TIPS = {
        "login-email-input": {
            ro: "Adresa de email a contului SponsorSync. Apasă „Alege” pe unul dintre cele 4 conturi din dreapta pentru completare automată.",
            en: "SponsorSync account email. Click 'Choose' on any of the 4 preset cards on the right to auto-fill."
        },
        "login-pass-input": {
            ro: "Parola contului selectat. Poți apăsa iconița ochi din dreapta pentru a afișa sau ascunde caracterele.",
            en: "Password for the selected role. Use the eye icon on the right to show or hide characters."
        },
        "rec-email-input": {
            ro: "Introdu una dintre adresele înregistrate (*.test) pentru a genera codul de recuperare în inbox-ul securizat de test.",
            en: "Enter a registered (*.test) address to send a 6-digit recovery code to the authorized sandbox inbox."
        },
        "rec-code-input": {
            ro: "Codul numeric din 6 cifre primit pe email (valabil 15 minute).",
            en: "The 6-digit numeric verification code (valid for 15 minutes)."
        },
        "rec-pass-input": {
            ro: "Noua parolă a contului (minimum 10 caractere).",
            en: "New account password (at least 10 characters)."
        },
        "camp-title": {
            ro: "Denumirea campaniei afișată creatorilor și pe Fișa PDF de conformitate.",
            en: "Campaign title displayed on creator briefs and on the final Compliance PDF."
        },
        "camp-brand": {
            ro: "Numele oficial al brandului sponsor (folosit la verificarea video/audio și auto-excluderea rivalilor).",
            en: "Official sponsor brand name verified in video/audio and used to filter rival brands."
        },
        "camp-industry": {
            ro: "Selectarea industriei populează automat lista brandurilor concurente interzise în cadru.",
            en: "Selecting an industry automatically populates direct competitor brands to avoid on camera."
        },
        "camp-format": {
            ro: "Formatul tehnic așteptat (ex: vertical 9:16 pt. TikTok / Reels). Avertizează dacă se încarcă 16:9.",
            en: "Expected aspect ratio and placement (e.g. vertical 9:16). Flags accidental horizontal 16:9 uploads."
        },
        "camp-budget": {
            ro: "Plafonul total de buget în EUR alocat campaniei. Depășirile sunt semnalate automat în timp real.",
            en: "Total campaign budget cap in EUR. Over-allocations are highlighted automatically."
        },
        "camp-deadline": {
            ro: "Data limită până la care creatorii trebuie să încarce și să trimită clipul spre aprobare.",
            en: "Target delivery date shown as a friendly countdown on each creator's mobile link."
        },
        "camp-promo": {
            ro: "Cod de reducere opțional (ex: WAVE20) verificat automat în descrierea postării.",
            en: "Optional promo code (e.g. WAVE20) verified automatically inside the post caption."
        },
        "camp-brief-text": {
            ro: "Rezumatul liber al campaniei. Apasă „Extrage cerințele în etichete” pentru a genera regulile vizuale și audio.",
            en: "Free-form brief summary. Click 'Extract rules into tags' to populate visual and audio checks."
        },
        "camp-require-ad": {
            ro: "Verifică prezența marcajului legal (#ad, #publicitate, #parteneriatplătit) în descrierea postării.",
            en: "Requires mandatory commercial disclosure (#ad, #paidpartnership) in the creator's caption."
        },
        "new-cr-name": {
            ro: "Numele complet al artistului sau creatorului de conținut.",
            en: "Creator or talent's full name."
        },
        "new-cr-handle": {
            ro: "Contul social principal (ex: @nume.creator) înscris pe anexă și fișa PDF.",
            en: "Primary social handle (e.g. @creator) printed on the PDF certificate and DOCX annex."
        },
        "new-cr-niche": {
            ro: "Categoria principală de conținut pentru filtrare rapidă în catalog.",
            en: "Primary content niche for quick roster filtering."
        },
        "new-cr-fee": {
            ro: "Onorariul orientativ net în EUR pentru un livrabil video.",
            en: "Standard net fee in EUR per video deliverable."
        },
        "new-cr-brands": {
            ro: "Branduri promovate recent (separate prin virgulă) pentru detecția automată a conflictelor de exclusivitate.",
            en: "Recently promoted brands (comma-separated) for automatic exclusivity conflict alerts."
        },
        "creator-caption-input": {
            ro: "Textul postării și hashtag-urile. Poți apăsa „Reverifică doar descrierea” pentru re-evaluare în 0.2s fără re-upload video.",
            en: "Post caption and hashtags. Use 'Recheck caption only' for a 0.2s check without re-uploading video."
        },
        "creator-note-input": {
            ro: "Mesaj scurt opțional către echipa Brandului (ex: detalii despre lumină sau cadru).",
            en: "Optional short note shown to the Brand reviewer alongside your video cut."
        },
        "approve-name": {
            ro: "Numele persoanei care semnează digital recepția livrabilului pe Fișa PDF și Anexa DOCX.",
            en: "Full name of the Brand representative signing off on the Compliance PDF and Annex."
        },
        "approve-role": {
            ro: "Funcția oficială a semnatarului (ex: Brand Manager).",
            en: "Official title/role of the approver (e.g. Brand Manager)."
        },
        "changes-feedback": {
            ro: "Explicație colegială pentru creator; secunda curentă din player este atașată automat la începutul notei.",
            en: "Constructive adjustment note for the creator; the current player timestamp is pre-filled automatically."
        },
        "changes-reviewer": {
            ro: "Numele persoanei din echipa Brandului care transmite sugestia (opțional).",
            en: "Name of the reviewer sending the adjustment note (optional)."
        },
        "ss-prof-email": {
            ro: "Adresa de email de identificare a contului (câmp protejat, non-editabil).",
            en: "Account login email address (protected, read-only field)."
        },
        "ss-prof-name": {
            ro: "Numele afișat în platformă și pe documentele de recepție.",
            en: "Full name displayed across the workspace and acceptance records."
        },
        "ss-prof-phone": {
            ro: "Număr de telefon de contact pentru coordonarea livrărilor urgente.",
            en: "Contact phone number for campaign coordination."
        },
        "ss-prof-billing": {
            ro: "Adresa completă de facturare utilizată pe anexele contractuale.",
            en: "Billing address used for campaign settlement records."
        },
        "ss-prof-shipping": {
            ro: "Adresa fizică unde brandul trimite mostrele sau kit-ul de filmare.",
            en: "Delivery address where product samples or press kits are shipped."
        },
        "pf-email": {
            ro: "Adresa de email a contului (câmp protejat, non-editabil).",
            en: "Account email address (protected, non-editable field)."
        },
        "pf-name": {
            ro: "Numele complet afișat pe profil, notificări și documente.",
            en: "Full name displayed across your profile and campaign records."
        },
        "pf-phone": {
            ro: "Telefon de contact pentru coordonarea livrabilelor și mostrelor.",
            en: "Contact phone number for campaign coordination."
        },
        "pf-billing": {
            ro: "Adresa completă de facturare utilizată în deconturi.",
            en: "Full billing address used in settlement documents."
        },
        "pf-shipping": {
            ro: "Adresa fizică pentru livrarea produselor sau kit-urilor de filmare.",
            en: "Physical address for sample and product kit deliveries."
        },
        "ag-name": {
            ro: "Denumirea oficială a agenției sau studioului partener.",
            en: "Official name of the partner agency or studio."
        },
        "nu-email": {
            ro: "Adresa de email unică pentru autentificarea noului cont.",
            en: "Unique email address for the new user account."
        },
        "cr-fee": {
            ro: "Onorariu orientativ net per livrabil video în EUR.",
            en: "Indicative net fee per video deliverable in EUR."
        },
        "bb-title": {
            ro: "Titlul campaniei așa cum va apărea agențiilor, creatorilor și pe documentele oficiale PDF/DOCX.",
            en: "Campaign title shown to agencies, creators, and official PDF/DOCX documents."
        },
        "bb-brand": {
            ro: "Numele brandului sponsor — AI-ul va verifica automat prezența acestui brand și absența rivalilor în clip.",
            en: "Sponsor brand name — AI checks brand presence and rival absence automatically."
        },
        "bb-budget": {
            ro: "Buget total maxim în EUR; agenția va primi automat un Auto-Shortlist de creatori care se încadrează în buget.",
            en: "Maximum total budget in EUR; agencies receive an automatic in-budget creator shortlist."
        },
        "bb-deadline": {
            ro: "Termenul limită până la care vrei clipul final aprobat.",
            en: "Target deadline for final approved video delivery."
        },
        "bb-spark-days": {
            ro: "Durata drepturilor de promovare plătită (Spark Ads / Whitelisting) în zile (0 = doar postare organică).",
            en: "Paid amplification rights duration (Spark Ads / Whitelisting) in days (0 = organic only)."
        },
        "bb-promo": {
            ro: "Cod promoțional verificat automat în descrierea și graficele clipului.",
            en: "Optional promo code automatically verified in caption and on-screen graphics."
        },
        "bb-brief-text": {
            ro: "Lipește textul brief-ului sau încarcă un PDF/DOCX mai sus — AI extrage instant toate regulile.",
            en: "Paste your campaign brief or upload a PDF/DOCX above — AI extracts all rules instantly."
        }
    };

    function getLang() {
        return (localStorage.getItem("ss_lang") === "en") ? "en" : "ro";
    }

    function isGuideOn() {
        return localStorage.getItem("ss_tooltips_on") === "1";
    }

    function upgradeBrandMarks() {
        document.querySelectorAll(".ss-mark, .ss-brand-mark").forEach(function (el) {
            if (el.getAttribute("data-syncplay-mounted") === "1") return;
            var txt = (el.textContent || "").trim();
            if (txt === "SS" || !el.querySelector("svg")) {
                el.innerHTML = ICON_SYNC_PLAY;
                el.setAttribute("aria-hidden", "true");
                el.setAttribute("data-syncplay-mounted", "1");
            }
        });
    }

    function injectSharedStyles() {
        if (document.getElementById("ss-shared-ui-styles")) return;
        var st = document.createElement("style");
        st.id = "ss-shared-ui-styles";
        st.textContent = "@layer components {\n" + [
            ".ss-hdr-tools { display: inline-flex; align-items: center; gap: 7px; flex-wrap: wrap; }",
            ".ss-guide-pill-btn {",
            "  min-height: 36px; padding: 5px 12px; border-radius: 8px;",
            "  border: 1px solid #DDD5C9; background: #FFFFFF; color: #141312;",
            "  font-family: inherit; font-size: 12px; font-weight: 700; cursor: pointer;",
            "  display: inline-flex; align-items: center; gap: 5px; transition: all 0.16s ease;",
            "}",
            ".ss-guide-pill-btn:hover { background: #EFE9DF; border-color: #B5441C; }",
            ".ss-guide-pill-btn.active { background: #141312; color: #FFFFFF; border-color: #141312; }",
            ".ss-acct-btn {",
            "  min-height: 36px; padding: 5px 12px; border-radius: 8px;",
            "  border: 1px solid #DDD5C9; background: #FFFFFF; color: #141312;",
            "  font-family: inherit; font-size: 12px; font-weight: 700; cursor: pointer;",
            "  display: inline-flex; align-items: center; gap: 5px; text-decoration: none;",
            "}",
            ".ss-acct-btn:hover { background: #EFE9DF; border-color: #B5441C; }",
            ".ss-logout-btn {",
            "  min-height: 36px; padding: 5px 12px; border-radius: 8px;",
            "  border: 1px solid #B5441C; background: #F4EEEA; color: #B5441C;",
            "  font-family: inherit; font-size: 12px; font-weight: 700; cursor: pointer;",
            "  display: inline-flex; align-items: center; gap: 5px; text-decoration: none;",
            "}",
            ".ss-logout-btn:hover { background: #B5441C; color: #FFFFFF; border-color: #B5441C; }",
            ".ss-field-tip-dot {",
            "  display: none; width: 20px; height: 20px; border-radius: 9999px;",
            "  border: 1px solid #B5441C; background: #F2EFE8; color: #B5441C;",
            "  font-size: 11px; font-weight: 800; line-height: 1; cursor: pointer;",
            "  align-items: center; justify-content: center; padding: 0; margin-left: 6px;",
            "  vertical-align: middle; flex-shrink: 0;",
            "}",
            ".ss-field .ss-field-tip-dot {",
            "  position: absolute; right: 10px; top: -10px; z-index: 6; margin-left: 0;",
            "  box-shadow: 0 2px 6px rgba(20, 19, 18, 0.12);",
            "}",
            ".ss-field:has(.ss-eye-btn) .ss-field-tip-dot { right: 48px; }",
            "body.ss-guide-on .ss-field-tip-dot { display: inline-flex; }",
            "/* Floating UI Glassmorphism Tooltip (Global Rule 6.1 - 6.7) */",
            "#ss-floating-glass-tip {",
            "  display: none; position: fixed; z-index: 220; width: 268px; max-width: calc(100vw - 24px);",
            "  padding: 11px 14px; border-radius: 14px;",
            "  border: 1.5px solid #FFFFFF;",
            "  background: radial-gradient(circle at center, rgba(255, 255, 255, 0.94) 0%, rgba(247, 243, 236, 0.98) 100%);",
            "  backdrop-filter: blur(18px) saturate(165%); -webkit-backdrop-filter: blur(18px) saturate(165%);",
            "  box-shadow: 0 14px 34px rgba(20, 19, 18, 0.16), 0 0 0 1px rgba(156, 146, 132, 0.35);",
            "  color: #141312; font-size: 12.5px; line-height: 1.48; font-weight: 500;",
            "}",
            "#ss-floating-glass-tip.visible { display: block; }",
            "/* Consecutive Stepper & Greyed-Out Prerequisite Gate System (WCAG 2.1 AA Certified) */",
            ".ss-stepper-bar {",
            "  display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 10px;",
            "  margin-bottom: 16px;",
            "}",
            ".ss-step-node {",
            "  display: flex; align-items: center; gap: 10px; padding: 10px 13px; border-radius: 12px;",
            "  border: 1px solid #DDD5C9; background: #FFFFFF; color: #141312; text-align: left;",
            "  font-family: inherit; transition: all 0.18s ease;",
            "}",
            ".ss-step-node-num {",
            "  width: 28px; height: 28px; border-radius: 9999px; display: inline-flex;",
            "  align-items: center; justify-content: center; font-size: 12px; font-weight: 800; flex-shrink: 0;",
            "  background: #5C564E; color: #FFFFFF;",
            "}",
            ".ss-step-node-meta { display: flex; flex-direction: column; gap: 1px; min-width: 0; }",
            ".ss-step-node-kicker { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em; }",
            ".ss-step-node-title { font-size: 13px; font-weight: 700; line-height: 1.25; }",
            ".ss-step-node.is-done { background: #F2EFE8; border-color: #166534; cursor: pointer; }",
            ".ss-step-node.is-done .ss-step-node-num { background: #166534; color: #FFFFFF; }",
            ".ss-step-node.is-done .ss-step-node-kicker { color: #166534; }",
            ".ss-step-node.is-active { background: #FFFFFF; border: 1.5px solid #141312; box-shadow: 0 6px 18px rgba(20,19,18,0.08); }",
            ".ss-step-node.is-active .ss-step-node-num { background: #141312; color: #FFFFFF; }",
            ".ss-step-node.is-active .ss-step-node-kicker { color: #B5441C; }",
            ".ss-step-node.is-locked { background: #EFE9DF; border: 1px dashed #9C9284; color: #5C564E; opacity: 1; cursor: pointer; }",
            ".ss-step-node.is-locked .ss-step-node-num { background: #5C564E; color: #FFFFFF; }",
            ".ss-step-node.is-locked .ss-step-node-kicker { color: #5C564E; }",
            ".ss-step-gate-wrap { position: relative; transition: all 0.2s ease; border-radius: 14px; }",
            ".ss-step-gate-wrap.is-locked {",
            "  background: #EFE9DF; border: 1.5px dashed #9C9284; cursor: pointer;",
            "}",
            ".ss-step-lock-banner {",
            "  display: none; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;",
            "  padding: 12px 15px; margin-bottom: 14px; border-radius: 8px;",
            "  background: #F4EFE6; border: 1px solid #DFD8CC; border-left: 3px solid #92400E; color: #92400E;",
            "  font-size: 13px; font-weight: 600; line-height: 1.45;",
            "}",
            ".ss-step-gate-wrap.is-locked > .ss-step-lock-banner { display: flex; }",
            ".ss-step-lock-pill {",
            "  display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: 9999px;",
            "  background: #92400E; color: #FFFFFF; font-size: 11px; font-weight: 800; text-transform: uppercase;",
            "  letter-spacing: 0.04em; margin-right: 6px; flex-shrink: 0;",
            "}",
            ".ss-step-lock-jump {",
            "  padding: 6px 12px; border-radius: 8px; border: 1.5px solid #92400E; background: #FFFFFF;",
            "  color: #92400E; font-family: inherit; font-size: 12px; font-weight: 700; cursor: pointer;",
            "}",
            ".ss-step-lock-jump:hover { background: #92400E; color: #FFFFFF; }",
            ".ss-step-gate-wrap.is-locked .ss-step-gate-body {",
            "  opacity: 1; filter: none; background: #FAF8F4; color: #5C564E; pointer-events: none; user-select: none;",
            "}",
            ".ss-btn-locked {",
            "  background: #EFE9DF; color: #5C564E; border: 1.5px dashed #9C9284;",
            "  cursor: not-allowed; box-shadow: none; transition: none;",
            "}",
            "@keyframes ssStepHighlightPulse {",
            "  0% { box-shadow: 0 0 0 0 rgba(181, 68, 28, 0.42); }",
            "  60% { box-shadow: 0 0 0 8px rgba(181, 68, 28, 0.14); }",
            "  100% { box-shadow: 0 0 0 0 rgba(181, 68, 28, 0); }",
            "}",
            ".ss-step-focus-pulse { animation: ssStepHighlightPulse 1.1s ease-out 1; }",
            "/* Header Notifications Bell & Unread Dropdown (Global Rule 4.2 - 4.5) */",
            ".ss-notif-wrap { position: relative; display: inline-flex; align-items: center; }",
            ".ss-notif-bell-btn {",
            "  position: relative; min-width: 38px; min-height: 36px; padding: 5px 10px;",
            "  border-radius: 8px; border: 1px solid #DDD5C9; background: #FFFFFF; color: #141312;",
            "  display: inline-flex; align-items: center; justify-content: center; gap: 5px; cursor: pointer;",
            "}",
            ".ss-notif-bell-btn:hover { background: #EFE9DF; border-color: #B5441C; }",
            ".ss-notif-badge {",
            "  display: none; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9999px;",
            "  background: #B5441C; color: #FFFFFF; font-size: 11px; font-weight: 800;",
            "  align-items: center; justify-content: center; line-height: 1;",
            "}",
            ".ss-notif-badge.visible { display: inline-flex; }",
            "#ss-notif-dropdown {",
            "  display: none; position: fixed; z-index: 210; width: 340px; max-width: calc(100vw - 24px);",
            "  background: #FFFFFF; border: 1px solid #DDD5C9; border-radius: 14px; padding: 14px;",
            "  box-shadow: 0 18px 44px rgba(20, 19, 18, 0.16); color: #141312;",
            "  overflow-x: hidden; box-sizing: border-box;",
            "}",
            "#ss-notif-dropdown.open { display: block; }",
            ".ss-notif-dd-item {",
            "  padding: 10px 11px; border-radius: 10px; background: #FAF8F4; border: 1px solid #EAE3D8;",
            "  display: flex; flex-direction: column; gap: 4px;",
            "  min-width: 0; max-width: 100%; box-sizing: border-box; overflow-wrap: anywhere; word-break: break-word;",
            "}"
        ].join("\n") + "\n}";
        document.head.appendChild(st);
    }

    var tipEl = null;
    var activeTrigger = null;
    var tipPinnedByClick = false;
    var hideTimer = null;

    function ensureFloatingTip() {
        if (tipEl) return tipEl;
        tipEl = document.createElement("div");
        tipEl.id = "ss-floating-glass-tip";
        tipEl.setAttribute("role", "tooltip");
        tipEl.addEventListener("mouseenter", function () {
            clearTimeout(hideTimer);
        });
        tipEl.addEventListener("mouseleave", function () {
            if (!tipPinnedByClick) scheduleHideTip();
        });
        document.body.appendChild(tipEl);
        return tipEl;
    }

    function showTipForTrigger(btn) {
        if (!btn) return;
        clearTimeout(hideTimer);
        activeTrigger = btn;
        var pop = ensureFloatingTip();
        var lang = getLang();
        var msg = btn.getAttribute(lang === "en" ? "data-tip-en" : "data-tip-ro") || btn.getAttribute("data-tip-ro") || "";
        if (!msg) return;

        var hintEsc = lang === "en" ? "Press Escape to close." : "Apasă Escape pentru închidere.";
        pop.innerHTML = "<div style='font-weight:800;color:var(--ss-terra,#4F46E5);font-size:11px;margin-bottom:3px;text-transform:uppercase;letter-spacing:0.04em;'>SponsorSync Ghid</div>" +
            "<div></div><div style='margin-top:5px;font-size:10.5px;color:var(--ss-muted,#475569);'>" + hintEsc + "</div>";
        pop.children[1].textContent = msg;
        pop.classList.add("visible");

        var rect = btn.getBoundingClientRect();
        var pw = pop.offsetWidth || 260;
        var ph = pop.offsetHeight || 84;
        var left = rect.left + (rect.width / 2) - (pw / 2);
        left = Math.max(12, Math.min(window.innerWidth - pw - 12, left));
        var top = rect.top - ph - 10;
        if (top < 12) {
            top = rect.bottom + 10;
        }
        pop.style.left = Math.round(left) + "px";
        pop.style.top = Math.round(top) + "px";
    }

    function hideTipNow() {
        clearTimeout(hideTimer);
        activeTrigger = null;
        tipPinnedByClick = false;
        if (tipEl) tipEl.classList.remove("visible");
    }

    function scheduleHideTip() {
        clearTimeout(hideTimer);
        hideTimer = setTimeout(hideTipNow, 180);
    }

    function attachDotEvents(dot) {
        dot.addEventListener("mouseenter", function () { showTipForTrigger(dot); });
        dot.addEventListener("mouseleave", function () {
            if (!(tipPinnedByClick && activeTrigger === dot)) scheduleHideTip();
        });
        dot.addEventListener("focus", function () { showTipForTrigger(dot); });
        dot.addEventListener("blur", function () {
            if (!(tipPinnedByClick && activeTrigger === dot)) hideTipNow();
        });
        dot.addEventListener("click", function (ev) {
            ev.preventDefault();
            ev.stopPropagation();
            if (tipPinnedByClick && activeTrigger === dot && tipEl && tipEl.classList.contains("visible")) {
                hideTipNow();
            } else {
                tipPinnedByClick = true;
                showTipForTrigger(dot);
            }
        });
    }

    function scanAndMountFieldTooltips() {
        // 1. Auto-attach to every .ss-field container (skipping tables with captions per Rule 6.3)
        var fields = document.querySelectorAll(".ss-field");
        fields.forEach(function (wrap) {
            if (wrap.querySelector(".ss-field-tip-dot")) return;
            var tbl = wrap.closest("table");
            if (tbl && tbl.querySelector("caption")) return;

            var ctrl = wrap.querySelector("input, select, textarea");
            if (!ctrl) return;
            var id = ctrl.id || "";
            var lblEl = wrap.querySelector("label");
            var lblText = lblEl ? lblEl.textContent.trim() : "";

            var entry = FIELD_TIPS[id];
            var roTxt = entry ? entry.ro : (lblText ? ("Câmp pentru: " + lblText + ". Completează valoarea corespunzătoare campaniei.") : "Câmp interactiv SponsorSync.");
            var enTxt = entry ? entry.en : (lblText ? ("Input field for: " + lblText + ".") : "Interactive SponsorSync field.");

            var dot = document.createElement("button");
            dot.type = "button";
            dot.className = "ss-field-tip-dot";
            dot.textContent = "?";
            dot.setAttribute("aria-label", "Informații câmp");
            dot.setAttribute("data-tip-ro", roTxt);
            dot.setAttribute("data-tip-en", enTxt);
            attachDotEvents(dot);
            wrap.appendChild(dot);
        });

        // 2. Attach to any explicit [data-ss-tip-ro] elements
        var explicitNodes = document.querySelectorAll("[data-ss-tip-ro]");
        explicitNodes.forEach(function (node) {
            if (node.getAttribute("data-ss-tip-mounted") === "1") return;
            var tbl = node.closest("table");
            if (tbl && tbl.querySelector("caption")) return;

            node.setAttribute("data-ss-tip-mounted", "1");
            var dot = document.createElement("button");
            dot.type = "button";
            dot.className = "ss-field-tip-dot";
            dot.textContent = "?";
            dot.setAttribute("aria-label", "Explicație");
            dot.setAttribute("data-tip-ro", node.getAttribute("data-ss-tip-ro") || "");
            dot.setAttribute("data-tip-en", node.getAttribute("data-ss-tip-en") || node.getAttribute("data-ss-tip-ro") || "");
            attachDotEvents(dot);
            node.appendChild(dot);
        });
    }

    function syncGuideStateUI() {
        var on = isGuideOn();
        document.body.classList.toggle("ss-guide-on", on);
        if (!on) hideTipNow();
        var lang = getLang();
        var lbl = on
            ? (lang === "en" ? "Guide active" : "Ghid activ")
            : (lang === "en" ? "Guide" : "Ghid");
        document.querySelectorAll(".ss-guide-toggle-instance").forEach(function (b) {
            b.classList.toggle("active", on);
            b.setAttribute("aria-pressed", on ? "true" : "false");
            b.setAttribute("aria-label", lbl);
            b.setAttribute("title", lbl);
            if (b.classList.contains("ss-icon-btn")) {
                b.innerHTML = ICON_BOOK + "<span class='ss-sr-only'>" + escapeBasic(lbl) + "</span>";
            } else {
                b.innerHTML = ICON_BOOK + "<span>" + escapeBasic(lbl) + "</span>";
            }
        });
    }

    function toggleGuideMode() {
        var next = !isGuideOn();
        localStorage.setItem("ss_tooltips_on", next ? "1" : "0");
        scanAndMountFieldTooltips();
        syncGuideStateUI();
        if (typeof window.showToast === "function") {
            var lang = getLang();
            window.showToast(
                next
                    ? (lang === "en" ? "Field guide active: hover or tap any info badge" : "Ghid câmpuri activat: atinge sau ține cursorul pe iconițele informative")
                    : (lang === "en" ? "Field guide hidden" : "Ghid câmpuri ascuns")
            );
        }
    }

    var notifDropEl = null;
    var notifPollTimer = null;

    function ensureNotifDropdown() {
        if (notifDropEl) return notifDropEl;
        notifDropEl = document.createElement("div");
        notifDropEl.id = "ss-notif-dropdown";
        notifDropEl.setAttribute("role", "dialog");
        notifDropEl.setAttribute("aria-label", "Notificări necitite");
        document.body.appendChild(notifDropEl);
        return notifDropEl;
    }

    function escapeBasic(s) {
        return String(s || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function safeHref(url, allowRelative) {
        var s = String(url || "").trim();
        if (!s) return "#";
        if (/^https?:\/\//i.test(s)) return s;
        if (allowRelative && s.charAt(0) === "/" && s.charAt(1) !== "/") return s;
        return "#";
    }

    async function refreshNotificationsBadge() {
        var usr = window.SS_CURRENT_USER;
        if (!usr) return;
        try {
            var res = await fetch("/api/sponsorsync/notifications?unread_only=1");
            if (!res.ok) return;
            var data = await res.json();
            if (!data.success) return;
            var cnt = parseInt(data.unread_count || 0, 10);
            document.querySelectorAll(".ss-notif-badge").forEach(function (b) {
                b.textContent = cnt > 99 ? "99+" : String(cnt);
                b.classList.toggle("visible", cnt > 0);
            });
            window._ssLatestUnreadNotifs = data.items || [];
            if (notifDropEl && notifDropEl.classList.contains("open")) {
                renderNotifDropdownBody();
            }
        } catch (e) { }
    }

    function renderNotifDropdownBody() {
        var dd = ensureNotifDropdown();
        var lang = getLang();
        var items = window._ssLatestUnreadNotifs || [];
        var hdr = "<div style='display:flex;align-items:center;justify-content:space-between;gap:8px;padding-bottom:8px;border-bottom:1px solid var(--ss-divider);margin-bottom:10px;'>" +
            "<strong style='font-size:13.5px;color:var(--ss-text);'>" + (lang === "en" ? "Unread Notifications" : "Notificări Necitite") + "</strong>" +
            "<button type='button' id='ss-dd-mark-all' style='border:none;background:transparent;color:var(--ss-terra);font-size:12px;font-weight:700;cursor:pointer;'>" +
            (lang === "en" ? "Mark all read" : "Marchează toate") + "</button></div>";

        var listHtml = items.length ? ("<div style='display:flex;flex-direction:column;gap:8px;max-height:280px;overflow-y:auto;overflow-x:hidden;padding-right:2px;'>" +
            items.slice(0, 8).map(function (n) {
                var safeNotifUrl = escapeBasic(safeHref(n.link_url, true));
                var openLbl = (lang === "en") ? "Open &rarr;" : "Deschide &rarr;";
                var openLink = n.link_url ? ('<a href="' + safeNotifUrl + '" style="color:var(--ss-terra);font-size:11.5px;font-weight:700;text-decoration:none;">' + openLbl + '</a>') : "";
                return "<div class='ss-notif-dd-item'>" +
                    "<div style='display:flex;justify-content:space-between;gap:6px;align-items:flex-start;min-width:0;'>" +
                    "<strong style='font-size:12.5px;color:var(--ss-text);min-width:0;overflow-wrap:anywhere;'>" + escapeBasic(n.title) + "</strong>" +
                    "<span style='font-size:10.5px;color:var(--ss-muted);white-space:nowrap;flex-shrink:0;'>" + escapeBasic(n.created_display) + "</span>" +
                    "</div>" +
                    "<div style='font-size:12px;color:var(--ss-muted);overflow-wrap:anywhere;'>" + escapeBasic(n.body) + "</div>" +
                    "<div style='display:flex;justify-content:space-between;align-items:center;margin-top:3px;gap:6px;'>" + openLink +
                    "<button type='button' data-read-id='" + (parseInt(n.id, 10) || 0) + "' class='ss-dd-read-one' style='border:none;background:transparent;color:var(--ss-olive);font-size:11.5px;font-weight:700;cursor:pointer;white-space:nowrap;'>" +
                    (lang === "en" ? "Mark read" : "Marchează citit") + "</button></div>" +
                    "</div>";
            }).join("") + "</div>")
            : ("<div style='padding:16px 8px;text-align:center;font-size:13px;color:var(--ss-muted);'>" + (lang === "en" ? "No unread notifications." : "Nicio notificare necitită.") + "</div>");

        var ftr = "<div style='padding-top:10px;margin-top:10px;border-top:1px solid var(--ss-divider);text-align:center;'>" +
            "<a href='/sponsorsync/notificari' style='color:var(--ss-terra);font-size:12.5px;font-weight:700;text-decoration:none;'>" +
            (lang === "en" ? "View all notifications history &rarr;" : "Vezi toate notificările &rarr;") + "</a></div>";

        dd.innerHTML = hdr + listHtml + ftr;

        var markAllBtn = document.getElementById("ss-dd-mark-all");
        if (markAllBtn) {
            markAllBtn.onclick = async function () {
                try {
                    await fetch("/api/sponsorsync/notifications/read", {
                        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ all: true })
                    });
                    await refreshNotificationsBadge();
                } catch (_err) {
                    /* ignore network error */
                }
            };
        }
        dd.querySelectorAll(".ss-dd-read-one").forEach(function (btn) {
            btn.onclick = async function () {
                var nid = parseInt(btn.getAttribute("data-read-id"), 10);
                if (!nid || nid <= 0) return;
                try {
                    await fetch("/api/sponsorsync/notifications/read", {
                        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ notification_id: nid })
                    });
                    await refreshNotificationsBadge();
                } catch (_err) {
                    /* ignore network error */
                }
            };
        });
    }

    var activeNotifTrigger = null;
    var acctDropEl = null;
    var activeAcctTrigger = null;

    function closeAcctDropdown() {
        if (acctDropEl) acctDropEl.classList.remove("open");
        if (activeAcctTrigger) activeAcctTrigger.setAttribute("aria-expanded", "false");
        activeAcctTrigger = null;
    }

    function positionAcctDropdown() {
        if (!acctDropEl || !acctDropEl.classList.contains("open") || !activeAcctTrigger) return;
        var rect = activeAcctTrigger.getBoundingClientRect();
        var dw = acctDropEl.offsetWidth || 256;
        var left = Math.max(12, Math.min(window.innerWidth - dw - 12, rect.right - dw));
        var top = Math.max(12, Math.min(window.innerHeight - 160, rect.bottom + 8));
        acctDropEl.style.left = Math.round(left) + "px";
        acctDropEl.style.top = Math.round(top) + "px";
    }

    function switchAnyPageLang(code) {
        var next = code === "en" ? "en" : "ro";
        var fns = [
            "setStudioLang",
            "setAdminLang",
            "setDashLang",
            "setCreatorLang",
            "setBrandLang",
            "setAboutLang",
            "setLegalLang",
            "setBriefsLang"
        ];
        var handled = false;
        for (var i = 0; i < fns.length; i += 1) {
            if (typeof window[fns[i]] === "function") {
                try {
                    window[fns[i]](next);
                    handled = true;
                } catch (e) {}
                break;
            }
        }
        if (!handled) {
            setGlobalLang(next);
        } else if (acctDropEl) {
            acctDropEl.querySelectorAll(".ss-acct-dd-lang-btn").forEach(function (b) {
                b.classList.toggle("active", b.getAttribute("data-acct-lang") === next);
            });
        }
    }

    function ensureAcctDropdown(usr, lang) {
        if (!acctDropEl) {
            acctDropEl = document.createElement("div");
            acctDropEl.id = "ss-acct-dropdown";
            acctDropEl.className = "ss-acct-dropdown";
            acctDropEl.setAttribute("role", "menu");
            document.body.appendChild(acctDropEl);
        }
        var role = (usr && usr.role) ? String(usr.role).toLowerCase() : "";
        var fullName = (usr && usr.full_name) ? usr.full_name : (usr && usr.role_label ? usr.role_label : "Cont");
        var email = (usr && usr.email) ? usr.email : "";
        var roleLinksHtml = "";
        if (role === "brand") {
            roleLinksHtml = "<a href='/sponsorsync/brand/briefs' class='ss-acct-dd-item' role='menuitem'>" +
                (lang === "en" ? "Brand Briefs Portal" : "Portal Brief-uri Brand") + "</a>";
        } else if (role === "agency") {
            roleLinksHtml = "<a href='/sponsorsync/studio#cereri' class='ss-acct-dd-item' role='menuitem'>" +
                (lang === "en" ? "Brand Requests Inbox" : "Cereri Branduri") + "</a>" +
                "<a href='/sponsorsync/studio#campanii' class='ss-acct-dd-item' role='menuitem'>" +
                (lang === "en" ? "Active Campaigns" : "Campanii Active") + "</a>";
        } else if (role === "creator") {
            roleLinksHtml = "<a href='/sponsorsync/creator-dashboard' class='ss-acct-dd-item' role='menuitem'>" +
                (lang === "en" ? "Creator Dashboard" : "Dashboard Creator") + "</a>";
        } else if (role === "admin") {
            roleLinksHtml = "<a href='/sponsorsync/admin' class='ss-acct-dd-item' role='menuitem'>" +
                (lang === "en" ? "Admin Console" : "Consolă Admin") + "</a>";
        }
        acctDropEl.innerHTML =
            "<div class='ss-acct-dd-head'>" +
                "<div class='ss-acct-dd-name'>" + escapeBasic(fullName) + "</div>" +
                (email ? "<div class='ss-acct-dd-email'>" + escapeBasic(email) + "</div>" : "") +
            "</div>" +
            "<div class='ss-acct-dd-group'>" +
                roleLinksHtml +
                "<a href='/sponsorsync/profil' class='ss-acct-dd-item' role='menuitem'>" + ICON_USER + "<span>" + (lang === "en" ? "Profile & Account" : "Profil & Cont") + "</span></a>" +
                "<button type='button' class='ss-acct-dd-item ss-guide-toggle-instance' role='menuitem'></button>" +
            "</div>" +
            "<div class='ss-acct-dd-sep'></div>" +
            "<div class='ss-acct-dd-group'>" +
                "<a href='/sponsorsync/despre' class='ss-acct-dd-item' role='menuitem'>" + (lang === "en" ? "About & ROI" : "Despre & ROI") + "</a>" +
                "<a href='/sponsorsync/legal' class='ss-acct-dd-item' role='menuitem'>" + (lang === "en" ? "Terms & GDPR" : "Termeni & GDPR") + "</a>" +
                "<div class='ss-acct-dd-lang-row' role='group' aria-label='" + (lang === "en" ? "Language" : "Limbă") + "'>" +
                    "<span class='ss-acct-dd-lang-lbl'>" + (lang === "en" ? "Language" : "Limbă") + "</span>" +
                    "<div class='ss-acct-dd-lang-btns'>" +
                        "<button type='button' class='ss-acct-dd-lang-btn" + (lang === "ro" ? " active" : "") + "' data-acct-lang='ro'>RO</button>" +
                        "<button type='button' class='ss-acct-dd-lang-btn" + (lang === "en" ? " active" : "") + "' data-acct-lang='en'>EN</button>" +
                    "</div>" +
                "</div>" +
            "</div>" +
            "<div class='ss-acct-dd-sep'></div>" +
            "<div class='ss-acct-dd-group'>" +
                "<button type='button' class='ss-acct-dd-item ss-acct-dd-danger ss-logout-btn' role='menuitem'>" + (lang === "en" ? "Log out" : "Deconectare") + "</button>" +
            "</div>";

        var gItem = acctDropEl.querySelector(".ss-guide-toggle-instance");
        if (gItem) {
            gItem.addEventListener("click", function () {
                toggleGuideMode();
                closeAcctDropdown();
            });
        }
        var outItem = acctDropEl.querySelector(".ss-logout-btn");
        if (outItem) {
            outItem.addEventListener("click", function () {
                closeAcctDropdown();
                performSponsorSyncLogout();
            });
        }
        acctDropEl.querySelectorAll(".ss-acct-dd-lang-btn").forEach(function (lBtn) {
            lBtn.addEventListener("click", function (ev) {
                ev.stopPropagation();
                var code = lBtn.getAttribute("data-acct-lang") || "ro";
                switchAnyPageLang(code);
            });
        });
        return acctDropEl;
    }

    function toggleAcctDropdown(triggerBtn, usr, lang) {
        var dd = ensureAcctDropdown(usr, lang);
        if (dd.classList.contains("open")) {
            closeAcctDropdown();
            return;
        }
        if (notifDropEl) {
            notifDropEl.classList.remove("open");
            var bell = document.getElementById("ss-notif-bell-btn");
            if (bell) bell.setAttribute("aria-expanded", "false");
        }
        activeAcctTrigger = triggerBtn;
        dd.classList.add("open");
        if (triggerBtn) triggerBtn.setAttribute("aria-expanded", "true");
        syncGuideStateUI();
        positionAcctDropdown();
    }

    function positionNotifDropdown() {
        if (!notifDropEl || !notifDropEl.classList.contains("open") || !activeNotifTrigger) return;
        var rect = activeNotifTrigger.getBoundingClientRect();
        var dw = notifDropEl.offsetWidth || 340;
        var left = Math.max(12, Math.min(window.innerWidth - dw - 12, rect.right - dw));
        var top = Math.max(12, Math.min(window.innerHeight - 120, rect.bottom + 8));
        notifDropEl.style.left = Math.round(left) + "px";
        notifDropEl.style.top = Math.round(top) + "px";
    }

    window.addEventListener("scroll", positionNotifDropdown, { passive: true });
    window.addEventListener("resize", positionNotifDropdown, { passive: true });
    window.addEventListener("scroll", positionAcctDropdown, { passive: true });
    window.addEventListener("resize", positionAcctDropdown, { passive: true });

    async function toggleNotifDropdown(triggerBtn) {
        closeAcctDropdown();
        var dd = ensureNotifDropdown();
        if (dd.classList.contains("open")) {
            dd.classList.remove("open");
            activeNotifTrigger = null;
            if (triggerBtn) triggerBtn.setAttribute("aria-expanded", "false");
            return;
        }
        activeNotifTrigger = triggerBtn || document.getElementById("ss-notif-bell-btn");
        renderNotifDropdownBody();
        dd.classList.add("open");
        if (triggerBtn) triggerBtn.setAttribute("aria-expanded", "true");
        positionNotifDropdown();
        await refreshNotificationsBadge();
        renderNotifDropdownBody();
        positionNotifDropdown();
    }

    function openProfileModal() {
        if (!window.SS_CURRENT_USER) return;
        window.location.href = "/sponsorsync/profil";
    }

    async function performSponsorSyncLogout() {
        try {
            await fetch("/api/sponsorsync/logout-studio", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({})
            });
        } catch (e) { }
        window.location.href = "/sponsorsync";
    }

    var HDR_I18N_MAP = {
        ro: {
            backPanel: "Înapoi la Panou",
            navAbout: "Despre",
            navLegal: "Termeni & GDPR",
            navStudio: "Panou Studio",
            navLogin: "Autentificare",
            copyKit: "Copiază Link Media Kit",
            roleProfile: "Profil Cont",
            roleNotifications: "Centru Notificări",
            roleMediakit: "Creator Media Kit Oficial",
            roleAbout: "Despre Platformă",
            roleLegal: "Legal & GDPR"
        },
        en: {
            backPanel: "Back to Panel",
            navAbout: "About",
            navLegal: "Terms & GDPR",
            navStudio: "Studio Panel",
            navLogin: "Sign In",
            copyKit: "Copy Media Kit Link",
            roleProfile: "Account Profile",
            roleNotifications: "Notifications Center",
            roleMediakit: "Official Creator Media Kit",
            roleAbout: "About Platform",
            roleLegal: "Legal & GDPR"
        }
    };

    function applySharedHeaderLabels(lang) {
        var dict = HDR_I18N_MAP[lang === "en" ? "en" : "ro"];
        document.querySelectorAll("[data-ss-hdr-i18n]").forEach(function (el) {
            var k = el.getAttribute("data-ss-hdr-i18n");
            if (dict && dict[k]) {
                el.textContent = dict[k];
            }
        });
    }

    function enhanceFlagSwitches() {
        var lang = getLang();
        document.querySelectorAll(".ss-flag-btn[data-flag]").forEach(function (btn) {
            var code = btn.getAttribute("data-flag") === "en" ? "en" : "ro";
            var isEn = code === "en";
            btn.classList.toggle("active", lang === code);
            btn.setAttribute("aria-pressed", lang === code ? "true" : "false");
            btn.setAttribute("title", isEn ? "English" : "Română");
            btn.setAttribute("aria-label", isEn ? "English (EN)" : "Română (RO)");
            btn.innerHTML = (isEn ? FLAG_US_SVG : FLAG_RO_SVG) + "<span class='ss-sr-only'>" + (isEn ? "EN" : "RO") + "</span>";
        });
    }

    function setGlobalLang(lang) {
        var next = lang === "en" ? "en" : "ro";
        localStorage.setItem("ss_lang", next);
        if (window.SponsorSyncCore && typeof window.SponsorSyncCore.syncHtmlLang === "function") {
            window.SponsorSyncCore.syncHtmlLang(next);
        } else {
            document.documentElement.lang = next;
        }
        var pfLangSel = document.getElementById("pf-lang");
        if (pfLangSel) {
            pfLangSel.value = next;
        }
        applySharedHeaderLabels(next);
        enhanceFlagSwitches();
        mountHeaderControls();
        scanAndMountFieldTooltips();
        syncGuideStateUI();
        syncThemeToggleUI();
    }

    function getCurrentTheme() {
        if (window.SponsorSyncCore && typeof window.SponsorSyncCore.getTheme === "function") {
            return window.SponsorSyncCore.getTheme();
        }
        return (localStorage.getItem("ss_theme") === "dark") ? "dark" : "light";
    }

    function syncThemeToggleUI() {
        var t = getCurrentTheme();
        var lang = getLang();
        var isDark = (t === "dark");
        var lbl = isDark
            ? (lang === "en" ? "Switch to Light mode" : "Comută în modul Light")
            : (lang === "en" ? "Switch to Dark mode" : "Comută în modul Dark");
        document.querySelectorAll(".ss-theme-toggle-btn").forEach(function (b) {
            b.setAttribute("aria-pressed", isDark ? "true" : "false");
            b.setAttribute("aria-label", lbl);
            b.setAttribute("title", lbl);
            b.innerHTML = (isDark ? ICON_SUN : ICON_MOON) + "<span class='ss-sr-only'>" + escapeBasic(lbl) + "</span>";
        });
    }

    function handleThemeToggle() {
        var next = (getCurrentTheme() === "dark") ? "light" : "dark";
        if (window.SponsorSyncCore && typeof window.SponsorSyncCore.applyTheme === "function") {
            window.SponsorSyncCore.applyTheme(next);
        } else {
            document.documentElement.setAttribute("data-theme", next);
            try { localStorage.setItem("ss_theme", next); } catch (e) {}
        }
        syncThemeToggleUI();
        if (typeof window.onSponsorSyncThemeChange === "function") {
            try { window.onSponsorSyncThemeChange(next); } catch (e) {}
        }
    }

    function mountHeaderControls() {
        var slot = document.getElementById("ss-header-tools-slot");
        var mobBellSlot = document.getElementById("ss-mobile-bell-slot");
        var mobSlot = document.getElementById("ss-mobile-tools-slot");
        var usr = window.SS_CURRENT_USER || null;
        var isLoginGate = !!document.getElementById("ss-login-gate-marker");
        var lang = getLang();
        if (document.body) {
            document.body.classList.toggle("ss-has-acct-menu", !!(usr && !isLoginGate));
        }

        if (slot) {
            slot.innerHTML = "";
            var tBtn = document.createElement("button");
            tBtn.type = "button";
            tBtn.id = "ss-theme-toggle-btn";
            tBtn.className = "ss-icon-btn ss-theme-toggle-btn";
            tBtn.addEventListener("click", handleThemeToggle);
            slot.appendChild(tBtn);

            if (!isLoginGate) {
                if (usr) {
                    var bellWrap = document.createElement("span");
                    bellWrap.className = "ss-notif-wrap";
                    var bellBtn = document.createElement("button");
                    bellBtn.type = "button";
                    bellBtn.id = "ss-notif-bell-btn";
                    bellBtn.className = "ss-notif-bell-btn";
                    bellBtn.setAttribute("aria-expanded", "false");
                    bellBtn.setAttribute("aria-controls", "ss-notif-dropdown");
                    var bellLbl = lang === "en" ? "Unread notifications" : "Notificări necitite";
                    bellBtn.setAttribute("aria-label", bellLbl);
                    bellBtn.setAttribute("title", lang === "en" ? "Notifications" : "Notificări");
                    bellBtn.innerHTML = ICON_BELL + "<span class='ss-notif-badge'>0</span>";
                    bellBtn.addEventListener("click", function (ev) {
                        ev.stopPropagation();
                        toggleNotifDropdown(bellBtn);
                    });
                    bellWrap.appendChild(bellBtn);
                    slot.appendChild(bellWrap);

                    // Consolidated sleek Account Dropdown (Profile, Role Shortcuts, Guide, About, Legal, Log out)
                    ensureAcctDropdown(usr, lang);
                    var firstName = (usr.full_name && usr.full_name.trim()) ? usr.full_name.trim().split(" ")[0] : (usr.role_label || "Cont");
                    var acctBtn = document.createElement("button");
                    acctBtn.type = "button";
                    acctBtn.id = "ss-acct-menu-btn";
                    acctBtn.className = "ss-acct-menu-btn";
                    acctBtn.setAttribute("aria-expanded", "false");
                    acctBtn.setAttribute("aria-haspopup", "menu");
                    acctBtn.setAttribute("aria-controls", "ss-acct-dropdown");
                    acctBtn.setAttribute("title", (lang === "en" ? "Account menu: " : "Meniu cont: ") + firstName);
                    acctBtn.innerHTML = ICON_USER + "<span class='ss-acct-menu-name'>" + escapeBasic(firstName) + "</span><span class='ss-acct-menu-caret' aria-hidden='true'>&#9662;</span>";
                    acctBtn.addEventListener("click", function (ev) {
                        ev.stopPropagation();
                        toggleAcctDropdown(acctBtn, usr, lang);
                    });
                    slot.appendChild(acctBtn);
                } else {
                    var gBtn = document.createElement("button");
                    gBtn.type = "button";
                    gBtn.className = "ss-guide-pill-btn ss-guide-toggle-instance ss-icon-btn";
                    gBtn.addEventListener("click", toggleGuideMode);
                    slot.appendChild(gBtn);

                    var swLink = document.createElement("a");
                    swLink.href = "/sponsorsync";
                    swLink.className = "ss-login-btn";
                    swLink.textContent = "Log in";
                    slot.appendChild(swLink);
                }
            }
        }

        if (mobBellSlot) {
            mobBellSlot.innerHTML = "";
            if (!isLoginGate && usr) {
                var mbBtn = document.createElement("button");
                mbBtn.type = "button";
                mbBtn.id = "ss-mobile-notif-bell-btn";
                mbBtn.className = "ss-mob-bell-btn has-user";
                mbBtn.setAttribute("aria-label", lang === "en" ? "Unread notifications" : "Notificări necitite");
                mbBtn.setAttribute("title", lang === "en" ? "Notifications" : "Notificări");
                mbBtn.innerHTML = ICON_BELL + "<span class='ss-notif-badge'>0</span>";
                mbBtn.addEventListener("click", function (ev) {
                    ev.stopPropagation();
                    toggleNotifDropdown(mbBtn);
                });
                mobBellSlot.appendChild(mbBtn);
            }
        }

        if (mobSlot) {
            mobSlot.innerHTML = "";
            var mtBtn = document.createElement("button");
            mtBtn.type = "button";
            mtBtn.className = "ss-acct-btn ss-theme-toggle-btn";
            mtBtn.style.width = "100%";
            mtBtn.style.minHeight = "46px";
            mtBtn.style.justifyContent = "center";
            mtBtn.addEventListener("click", handleThemeToggle);
            mobSlot.appendChild(mtBtn);

            var mgBtn = document.createElement("button");
            mgBtn.type = "button";
            mgBtn.className = "ss-guide-pill-btn ss-guide-toggle-instance";
            mgBtn.style.width = "100%";
            mgBtn.style.minHeight = "46px";
            mgBtn.style.justifyContent = "center";
            mgBtn.addEventListener("click", toggleGuideMode);
            mobSlot.appendChild(mgBtn);

            if (!isLoginGate) {
                if (usr) {
                    var mnLink = document.createElement("a");
                    mnLink.href = "/sponsorsync/notificari";
                    mnLink.className = "ss-acct-btn";
                    mnLink.style.width = "100%";
                    mnLink.style.minHeight = "46px";
                    mnLink.style.justifyContent = "center";
                    mnLink.innerHTML = ICON_BELL + "<span>" + (lang === "en" ? "Notifications" : "Notificări") + "</span><span class='ss-notif-badge' style='margin-left:6px;'>0</span>";
                    mobSlot.appendChild(mnLink);

                    var mpLink = document.createElement("a");
                    mpLink.href = "/sponsorsync/profil";
                    mpLink.className = "ss-acct-btn";
                    mpLink.style.width = "100%";
                    mpLink.style.minHeight = "46px";
                    mpLink.style.justifyContent = "center";
                    mpLink.innerHTML = ICON_USER + "<span>" + escapeBasic((lang === "en" ? "Profile: " : "Profil: ") + (usr.email || "")) + "</span>";
                    mobSlot.appendChild(mpLink);

                    var moBtn = document.createElement("button");
                    moBtn.type = "button";
                    moBtn.className = "ss-logout-btn";
                    moBtn.style.width = "100%";
                    moBtn.style.minHeight = "46px";
                    moBtn.style.justifyContent = "center";
                    moBtn.textContent = "Log out";
                    moBtn.addEventListener("click", performSponsorSyncLogout);
                    mobSlot.appendChild(moBtn);
                } else {
                    var mLink = document.createElement("a");
                    mLink.href = "/sponsorsync";
                    mLink.className = "ss-login-btn";
                    mLink.style.width = "100%";
                    mLink.style.minHeight = "46px";
                    mLink.style.justifyContent = "center";
                    mLink.textContent = "Log in";
                    mobSlot.appendChild(mLink);
                }
            }
        }

        applySharedHeaderLabels(lang);
        enhanceFlagSwitches();
        syncGuideStateUI();
        syncThemeToggleUI();
        if (usr && !isLoginGate) {
            refreshNotificationsBadge();
            if (!notifPollTimer) {
                notifPollTimer = setInterval(function () {
                    if (!document.hidden) refreshNotificationsBadge();
                }, 15000);
            }
        }
    }

    function closeAllSearchDropdowns(restoreFocus) {
        document.querySelectorAll(".ss-sdd.open").forEach(function (el) {
            el.classList.remove("open");
            var trig = el.querySelector(".ss-sdd-trigger");
            if (trig) {
                trig.setAttribute("aria-expanded", "false");
                if (restoreFocus && el.contains(document.activeElement)) {
                    trig.focus();
                }
            }
        });
    }

    function mountSearchDropdown(container, opts) {
        if (!container) return;
        opts = opts || {};
        var items = Array.isArray(opts.items) ? opts.items : [];
        if (!items.length) {
            container.innerHTML = "";
            return;
        }
        var label = opts.label || "";
        var placeholder = opts.placeholder || "Alege o opțiune...";
        var searchPlaceholder = opts.searchPlaceholder || "Caută...";
        var emptyText = opts.emptyText || "Niciun rezultat găsit.";
        var fullWidth = !!opts.fullWidth;
        var readOnlyList = !!opts.readOnlyList;
        var selectedVal = opts.selectedValue !== undefined && opts.selectedValue !== null ? opts.selectedValue : "";
        var matched = null;
        if (selectedVal !== "") {
            for (var i = 0; i < items.length; i++) {
                if (String(items[i].value) === String(selectedVal)) {
                    matched = items[i];
                    break;
                }
            }
        }
        var triggerLabel = opts.selectedLabel || (matched ? matched.title : placeholder);

        container.innerHTML = "";
        var row = document.createElement("div");
        row.className = "ss-sdd-row";

        if (label) {
            var lblEl = document.createElement("span");
            lblEl.className = "ss-sdd-label";
            lblEl.textContent = label;
            row.appendChild(lblEl);
        }

        var wrap = document.createElement("div");
        wrap.className = "ss-sdd" + (fullWidth ? " ss-sdd-full" : "");

        var trig = document.createElement("button");
        trig.type = "button";
        trig.className = "ss-sdd-trigger";
        trig.setAttribute("aria-expanded", "false");
        trig.setAttribute("aria-haspopup", "listbox");
        trig.innerHTML = "<span class='ss-sdd-trigger-text'>" + escapeBasic(triggerLabel) + "</span>" +
            "<span class='ss-sdd-count'>" + items.length + "</span>" +
            "<svg class='ss-sdd-caret' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><polyline points='6 9 12 15 18 9'></polyline></svg>";

        var panel = document.createElement("div");
        panel.className = "ss-sdd-panel";

        var searchWrap = document.createElement("div");
        searchWrap.className = "ss-sdd-search-wrap";
        searchWrap.innerHTML = "<svg class='ss-sdd-search-ico' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.1' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><circle cx='11' cy='11' r='8'></circle><line x1='21' y1='21' x2='16.65' y2='16.65'></line></svg>";

        var searchInput = document.createElement("input");
        searchInput.type = "search";
        searchInput.className = "ss-sdd-search";
        searchInput.placeholder = searchPlaceholder;
        searchInput.setAttribute("aria-label", searchPlaceholder);
        searchWrap.appendChild(searchInput);

        var listEl = document.createElement("div");
        listEl.className = "ss-sdd-list";
        listEl.setAttribute("role", "listbox");

        function renderFiltered(query) {
            var q = String(query || "").trim().toLowerCase();
            listEl.innerHTML = "";
            var shown = 0;
            items.forEach(function (it) {
                var hay = [it.title, it.subtitle, it.badge, it.searchText].join(" ").toLowerCase();
                if (q && hay.indexOf(q) === -1) return;
                shown++;
                var isSel = selectedVal !== "" && String(it.value) === String(selectedVal);
                var itemEl = document.createElement(readOnlyList && !opts.onSelect ? "div" : "button");
                if (itemEl.tagName === "BUTTON") itemEl.type = "button";
                itemEl.className = "ss-sdd-item" + (isSel ? " is-selected" : "");
                itemEl.setAttribute("role", "option");
                itemEl.setAttribute("aria-selected", isSel ? "true" : "false");

                var main = document.createElement("span");
                main.className = "ss-sdd-item-main";
                var tSpan = document.createElement("span");
                tSpan.className = "ss-sdd-item-title";
                tSpan.textContent = it.title || "";
                main.appendChild(tSpan);
                if (it.subtitle) {
                    var sSpan = document.createElement("span");
                    sSpan.className = "ss-sdd-item-sub";
                    sSpan.textContent = it.subtitle;
                    main.appendChild(sSpan);
                }
                itemEl.appendChild(main);

                if (it.badge) {
                    var bSpan = document.createElement("span");
                    bSpan.className = it.badgeTone === "warn" ? "ss-sdd-badge-warn" : "ss-sdd-badge-ok";
                    bSpan.textContent = it.badge;
                    itemEl.appendChild(bSpan);
                }

                if (typeof opts.onSelect === "function") {
                    itemEl.addEventListener("click", function () {
                        selectedVal = it.value;
                        var txtEl = trig.querySelector(".ss-sdd-trigger-text");
                        if (txtEl) txtEl.textContent = it.title || placeholder;
                        wrap.classList.remove("open");
                        trig.setAttribute("aria-expanded", "false");
                        opts.onSelect(it);
                    });
                }
                listEl.appendChild(itemEl);
            });
            if (!shown) {
                var emptyEl = document.createElement("div");
                emptyEl.className = "ss-sdd-empty";
                emptyEl.textContent = emptyText;
                listEl.appendChild(emptyEl);
            }
        }

        trig.addEventListener("click", function (ev) {
            ev.stopPropagation();
            var willOpen = !wrap.classList.contains("open");
            closeAllSearchDropdowns(false);
            if (willOpen) {
                searchInput.value = "";
                renderFiltered("");
                wrap.classList.add("open");
                trig.setAttribute("aria-expanded", "true");
                setTimeout(function () { searchInput.focus(); }, 20);
            }
        });

        panel.addEventListener("click", function (ev) {
            ev.stopPropagation();
        });

        searchInput.addEventListener("input", function () {
            renderFiltered(searchInput.value);
        });

        searchInput.addEventListener("keydown", function (ev) {
            if (ev.key === "ArrowDown") {
                var firstBtn = listEl.querySelector("button.ss-sdd-item");
                if (firstBtn) {
                    ev.preventDefault();
                    firstBtn.focus();
                }
            }
        });

        renderFiltered("");
        panel.appendChild(searchWrap);
        panel.appendChild(listEl);
        wrap.appendChild(trig);
        wrap.appendChild(panel);
        row.appendChild(wrap);
        container.appendChild(row);
    }

    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape") {
            hideTipNow();
            closeAllSearchDropdowns(true);
            closeAcctDropdown();
            if (notifDropEl) notifDropEl.classList.remove("open");
            var bell = document.getElementById("ss-notif-bell-btn");
            if (bell) bell.setAttribute("aria-expanded", "false");
        }
    });

    document.addEventListener("click", function (e) {
        if (!e.target.closest(".ss-sdd")) {
            closeAllSearchDropdowns(false);
        }
        if (acctDropEl && acctDropEl.classList.contains("open")) {
            if (!e.target.closest("#ss-acct-dropdown") && !e.target.closest("#ss-acct-menu-btn")) {
                closeAcctDropdown();
            }
        }
        if (tipEl && tipEl.classList.contains("visible")) {
            if (!e.target.closest("#ss-floating-glass-tip") && !e.target.closest(".ss-field-tip-dot")) {
                hideTipNow();
            }
        }
        if (notifDropEl && notifDropEl.classList.contains("open")) {
            if (!e.target.closest("#ss-notif-dropdown") && !e.target.closest("#ss-notif-bell-btn") && !e.target.closest("#ss-mobile-notif-bell-btn")) {
                notifDropEl.classList.remove("open");
                var bell = document.getElementById("ss-notif-bell-btn");
                if (bell) bell.setAttribute("aria-expanded", "false");
            }
        }
    });

    function nudgeLockedStep(targetId, warningMsg, focusInputId) {
        if (warningMsg && typeof window.showToast === "function") {
            window.showToast(warningMsg);
        }
        if (targetId) {
            var el = document.getElementById(targetId);
            if (el) {
                el.scrollIntoView({ behavior: "smooth", block: "center" });
                el.classList.remove("ss-step-focus-pulse");
                void el.offsetWidth;
                el.classList.add("ss-step-focus-pulse");
            }
        }
        if (focusInputId) {
            setTimeout(function () {
                var inp = document.getElementById(focusInputId);
                if (inp && typeof inp.focus === "function") inp.focus();
            }, 260);
        }
    }

    var _dynHeaderRaf = 0;
    var _dynHeaderResizeObs = null;
    var _dynHeaderMutObs = null;

    function syncDynamicHeaderLayout() {
        var headers = document.querySelectorAll(".ss-header.ss-header-2row");
        if (!headers.length) return;
        var isMobile = window.innerWidth <= 860;
        headers.forEach(function (hdr) {
            var nav = hdr.querySelector(".ss-header-nav");
            var visNav = [];
            if (nav) {
                Array.prototype.forEach.call(nav.children, function (ch) {
                    var csCh = window.getComputedStyle(ch);
                    if (csCh.display !== "none" && csCh.visibility !== "hidden" && !ch.hidden) {
                        visNav.push(ch);
                    }
                });
                nav.classList.toggle("ss-nav-empty", visNav.length === 0);
            }
            if (isMobile) {
                hdr.classList.remove("ss-header-single-row");
                return;
            }
            var csHdr = window.getComputedStyle(hdr);
            var padL = parseFloat(csHdr.paddingLeft) || 0;
            var padR = parseFloat(csHdr.paddingRight) || 0;
            var innerW = hdr.clientWidth - padL - padR;
            var brand = hdr.querySelector(".ss-brand");
            var utils = hdr.querySelector(".ss-header-utils");
            var brandW = brand ? Math.ceil(brand.getBoundingClientRect().width) : 0;
            var utilsW = utils ? Math.ceil(utils.getBoundingClientRect().width) : 0;
            var navW = 0;
            if (visNav.length > 0) {
                visNav.forEach(function (el) {
                    navW += Math.ceil(el.getBoundingClientRect().width);
                });
                navW += (visNav.length - 1) * 4 + 12;
            }
            var wasSingle = hdr.classList.contains("ss-header-single-row");
            var minGaps = navW > 0 ? 64 : 32;
            var hyst = wasSingle ? -8 : 8;
            var neededW = brandW + navW + utilsW + minGaps + hyst;
            var shouldSingle = innerW >= neededW;
            if (shouldSingle !== wasSingle) {
                hdr.classList.toggle("ss-header-single-row", shouldSingle);
            }
        });
    }

    function scheduleDynamicHeaderSync() {
        if (_dynHeaderRaf) return;
        _dynHeaderRaf = window.requestAnimationFrame(function () {
            _dynHeaderRaf = 0;
            syncDynamicHeaderLayout();
        });
    }

    function bindDynamicHeaderObserver() {
        var headers = document.querySelectorAll(".ss-header.ss-header-2row");
        if (!headers.length) return;
        if (!window._ssDynHeaderGlobalBound) {
            window._ssDynHeaderGlobalBound = true;
            window.addEventListener("resize", scheduleDynamicHeaderSync);
            if (document.fonts && document.fonts.ready) {
                document.fonts.ready.then(scheduleDynamicHeaderSync).catch(function () {});
            }
        }
        if (window.ResizeObserver && !_dynHeaderResizeObs) {
            _dynHeaderResizeObs = new window.ResizeObserver(scheduleDynamicHeaderSync);
        }
        if (window.MutationObserver && !_dynHeaderMutObs) {
            _dynHeaderMutObs = new window.MutationObserver(scheduleDynamicHeaderSync);
        }
        headers.forEach(function (hdr) {
            if (hdr.getAttribute("data-dyn-hdr-bound") === "1") return;
            hdr.setAttribute("data-dyn-hdr-bound", "1");
            if (_dynHeaderResizeObs) _dynHeaderResizeObs.observe(hdr);
            if (_dynHeaderMutObs) {
                var u = hdr.querySelector(".ss-header-utils");
                var n = hdr.querySelector(".ss-header-nav");
                if (u) _dynHeaderMutObs.observe(u, { childList: true, subtree: true, characterData: true });
                if (n) _dynHeaderMutObs.observe(n, { childList: true, subtree: true, characterData: true });
            }
        });
    }

    window.SponsorSyncUI = {
        refresh: function () {
            injectSharedStyles();
            upgradeBrandMarks();
            mountHeaderControls();
            scanAndMountFieldTooltips();
            syncGuideStateUI();
            syncThemeToggleUI();
            bindDynamicHeaderObserver();
            syncDynamicHeaderLayout();
        },
        syncDynamicHeaderLayout: syncDynamicHeaderLayout,
        toggleTheme: handleThemeToggle,
        syncThemeToggleUI: syncThemeToggleUI,
        logout: performSponsorSyncLogout,
        openProfile: openProfileModal,
        toggleGuide: toggleGuideMode,
        nudgeLockedStep: nudgeLockedStep,
        refreshNotifications: refreshNotificationsBadge,
        safeHref: safeHref,
        setGlobalLang: setGlobalLang,
        enhanceFlagSwitches: enhanceFlagSwitches,
        mountSearchDropdown: mountSearchDropdown,
        FLAG_RO_SVG: FLAG_RO_SVG,
        FLAG_US_SVG: FLAG_US_SVG
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", window.SponsorSyncUI.refresh);
    } else {
        window.SponsorSyncUI.refresh();
    }
})();
