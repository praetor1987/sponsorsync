# AI Transparency & Open-Source Disclosure - SponsorSync Studio

Conformity statement under **Regulation (EU) 2024/1689 (EU AI Act)** and **HACKSTAGE 2026 Rules (Art. 5.2, Art. 9.1-9.5)**.

## 1. AI Assistance During Development
- Software architecture drafting, code assistance, UI/WCAG contrast checks, and security review benefited from AI coding assistance (**Antigravity / Gemini**) under the full supervision, decision-making, and verification of **CRSS Team**.

## 2. AI Usage Inside the Product Runtime
- **Brief Extraction & Video Compliance Audit:** Uses Google Gemini REST API (`GEMINI_API_KEY`, optional) to extract structured campaign rules from PDF/DOCX/text briefs and inspect vertical `9:16` keyframes for sponsor visibility and forbidden competitor brands.
- **Offline Fallback Mode (Art. 12.2):** Whenever `GEMINI_API_KEY` is absent, unreachable, or disabled by Admin, the platform switches transparently to a deterministic local fallback engine.
- **Explicit Labeling & Human-in-the-Loop:** Every AI-assisted verdict is explicitly labeled in the web UI (`Gemini AI Live` vs. `Fallback Local`), in exported `SHA-256` Compliance PDFs, and in audit trails. Final legal approval always belongs to the human Brand signer.

## 3. Data Privacy, GDPR 72h & Synthetic Demo Data
- All seeded brands, creators, invoices, emails (`.test`), and demo videos (`data/demo_clips/`, `static/media/login_preview_9x16.mp4`) are 100% synthetic/fictional (zero real trademarks, zero real personal data).
- PII redaction (`_redact_pii_before_ai`) masks emails, Romanian CNPs, and phone numbers prior to any external AI call.
- Uploaded creator videos are subject to a 72-hour retention policy with automated cleanup and one-click post-event purge in Admin.
- Mandatory creator anti-deepfake and rights confirmation is enforced before upload and embedded in Compliance PDFs and Spark Ads `.docx` annexes.
