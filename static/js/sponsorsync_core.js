/* SponsorSync Studio Core Frontend Helpers & A11y Modal Controller (Zero Host Identity Leak, UTF-8) */
(function () {
    "use strict";

    var _lastFocusedBeforeModal = null;

    function escapeHtml(str) {
        return String(str || "")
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

    function formatStatusLabel(status, lang) {
        var l = (lang === "en" || (localStorage.getItem("ss_lang") === "en")) ? "en" : "ro";
        var map = {
            waiting_upload: { ro: "Așteaptă clip", en: "Awaiting upload" },
            draft_checked: { ro: "Draft verificat", en: "Draft checked" },
            submitted_to_agency: { ro: "Pre-aprobare Agenție", en: "Agency pre-approval" },
            submitted_to_brand: { ro: "Trimis la Brand", en: "Sent to Brand" },
            changes_requested: { ro: "Ajustări cerute", en: "Changes requested" },
            approved: { ro: "Aprobat", en: "Approved" },
            manual_review_required: { ro: "Necesită verificare manuală", en: "Manual review required" },
            pending: { ro: "În evaluare", en: "Pending review" },
            selected: { ro: "Câștigat (Selectat)", en: "Selected" },
            rejected: { ro: "Neselectat", en: "Not selected" },
            active: { ro: "Activă", en: "Active" },
            completed: { ro: "Încheiată", en: "Completed" }
        };
        var key = String(status || "").trim();
        if (map[key]) return map[key][l];
        return key.replace(/_/g, " ");
    }

    function sanitizeCsvCell(v) {
        var s = String(v == null ? "" : v);
        if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
        return '"' + s.replace(/"/g, '""') + '"';
    }

    function downloadCsvSafe(filename, csvContent) {
        var blob = new Blob(["\uFEFF" + csvContent], { type: "text/csv;charset=utf-8;" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = filename || "export.csv";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () {
            try { URL.revokeObjectURL(url); } catch (e) {}
        }, 1200);
    }

    function copyTextSafe(text, onOk, onErr) {
        var str = String(text || "");
        var notifyOk = function () {
            if (typeof onOk === "function") onOk();
            else if (typeof onOk === "string" && typeof window.showToast === "function") window.showToast(onOk);
        };
        var notifyErr = function () {
            if (typeof onErr === "function") onErr();
            else if (typeof window.showToast === "function") {
                window.showToast("Copierea automat\u0103 a e\u0219uat. Copiaz\u0103 manual textul.", "error");
            }
        };
        function fallbackExecCopy() {
            try {
                var ta = document.createElement("textarea");
                ta.value = str;
                ta.setAttribute("readonly", "");
                ta.style.position = "fixed";
                ta.style.left = "-9999px";
                document.body.appendChild(ta);
                ta.select();
                var copied = document.execCommand && document.execCommand("copy");
                document.body.removeChild(ta);
                if (copied) notifyOk();
                else notifyErr();
            } catch (err) {
                notifyErr();
            }
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(str).then(function () {
                notifyOk();
            }).catch(function () {
                fallbackExecCopy();
            });
        } else {
            fallbackExecCopy();
        }
    }

    function syncHtmlLang(lang) {
        var l = (lang === "en") ? "en" : "ro";
        document.documentElement.lang = l;
        return l;
    }

    function getTheme() {
        try {
            return localStorage.getItem("ss_theme") === "dark" ? "dark" : "light";
        } catch (e) {
            return "light";
        }
    }

    function applyTheme(theme) {
        var t = (theme === "dark") ? "dark" : "light";
        document.documentElement.setAttribute("data-theme", t);
        try { localStorage.setItem("ss_theme", t); } catch (e) {}
        var metaTheme = document.querySelector('meta[name="theme-color"]');
        if (metaTheme) metaTheme.setAttribute("content", t === "dark" ? "#0B0B0E" : "#F7F3EC");
        return t;
    }

    function toggleTheme() {
        return applyTheme(getTheme() === "dark" ? "light" : "dark");
    }

    applyTheme(getTheme());

    function getFocusableInModal(modalEl) {
        return Array.prototype.slice.call(
            modalEl.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')
        ).filter(function (el) {
            return el.offsetParent !== null;
        });
    }

    function applyDialogSemantics() {
        var sheets = document.querySelectorAll(".ss-backdrop, #mk-mobile-drawer, .ss-mobile-drawer");
        var anyOpen = false;
        sheets.forEach(function (el) {
            if (!el.getAttribute("role")) el.setAttribute("role", "dialog");
            if (!el.getAttribute("aria-modal")) el.setAttribute("aria-modal", "true");
            var heading = el.querySelector("h2, h3");
            if (heading) {
                if (!heading.id) heading.id = "ss-dlg-title-" + Math.random().toString(36).slice(2, 8);
                if (!el.getAttribute("aria-labelledby")) el.setAttribute("aria-labelledby", heading.id);
            }
            if (el.classList.contains("open")) anyOpen = true;
        });
        var mainEl = document.querySelector("main");
        if (mainEl) {
            if (anyOpen) mainEl.setAttribute("inert", "");
            else mainEl.removeAttribute("inert");
        }
        return anyOpen;
    }

    function initAccessibilityEnhancements() {
        applyDialogSemantics();
        try {
            var obs = new MutationObserver(function (mutations) {
                var changed = false;
                mutations.forEach(function (m) {
                    if (m.attributeName === "class") {
                        var tgt = m.target;
                        if (tgt.classList && (tgt.classList.contains("ss-backdrop") || tgt.id === "mk-mobile-drawer" || tgt.classList.contains("ss-mobile-drawer"))) {
                            changed = true;
                            if (tgt.classList.contains("open")) {
                                _lastFocusedBeforeModal = document.activeElement;
                                var fEls = getFocusableInModal(tgt);
                                if (fEls.length) {
                                    setTimeout(function () {
                                        try { fEls[0].focus(); } catch (e) {}
                                    }, 30);
                                }
                            } else if (_lastFocusedBeforeModal && typeof _lastFocusedBeforeModal.focus === "function") {
                                try { _lastFocusedBeforeModal.focus(); } catch (e) {}
                                _lastFocusedBeforeModal = null;
                            }
                        }
                    }
                });
                if (changed) applyDialogSemantics();
            });
            document.querySelectorAll(".ss-backdrop, #mk-mobile-drawer").forEach(function (node) {
                obs.observe(node, { attributes: true, attributeFilter: ["class"] });
            });
        } catch (e) {}

        document.addEventListener("keydown", function (e) {
            var openSheet = document.querySelector(".ss-backdrop.open, #mk-mobile-drawer.open");
            if (!openSheet) return;
            if (e.key === "Escape") {
                document.querySelectorAll(".ss-backdrop.open, #mk-mobile-drawer.open").forEach(function (el) {
                    el.classList.remove("open");
                });
                var burger = document.querySelector("#mobile-menu-btn, #mk-burger");
                if (burger) burger.setAttribute("aria-expanded", "false");
                applyDialogSemantics();
                return;
            }
            if (e.key === "Tab") {
                var focusables = getFocusableInModal(openSheet);
                if (!focusables.length) return;
                var first = focusables[0];
                var last = focusables[focusables.length - 1];
                if (e.shiftKey && document.activeElement === first) {
                    e.preventDefault();
                    last.focus();
                } else if (!e.shiftKey && document.activeElement === last) {
                    e.preventDefault();
                    first.focus();
                }
            }
        });

        document.addEventListener("click", function (e) {
            var eyeBtn = e.target.closest(".ss-eye-btn");
            if (eyeBtn) {
                setTimeout(function () {
                    var wrap = eyeBtn.closest(".ss-field") || eyeBtn.parentElement;
                    var inp = wrap ? wrap.querySelector("input") : null;
                    if (inp) {
                        var shown = (inp.type === "text");
                        eyeBtn.setAttribute("aria-pressed", shown ? "true" : "false");
                    }
                }, 0);
            }
        });

        syncHtmlLang(localStorage.getItem("ss_lang") || "ro");
    }

    window.SponsorSyncCore = {
        escapeHtml: escapeHtml,
        safeHref: safeHref,
        formatStatusLabel: formatStatusLabel,
        sanitizeCsvCell: sanitizeCsvCell,
        downloadCsvSafe: downloadCsvSafe,
        copyTextSafe: copyTextSafe,
        syncHtmlLang: syncHtmlLang,
        getTheme: getTheme,
        applyTheme: applyTheme,
        toggleTheme: toggleTheme
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAccessibilityEnhancements);
    } else {
        initAccessibilityEnhancements();
    }
})();
