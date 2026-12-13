"""Main Flask entrypoint for SponsorSync Studio (cr-dev-2026.com, port 5012)."""

import logging
import os
import secrets
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

os.environ.setdefault("SPONSORSYNC_DEMO_MODE", "true")
os.environ.setdefault("SPONSORSYNC_EMAIL_SANDBOX_MODE", "true")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
LOGGER = logging.getLogger("sponsorsync.app")

_DB_INIT_LOCK_KEY = 20260512


def _wants_json_error() -> bool:
    """Return True if the request targets an API endpoint or prefers JSON."""
    if request.path.startswith("/api/"):
        return True
    accept = request.headers.get("Accept", "")
    return "application/json" in accept and "text/html" not in accept


def bootstrap_sponsorsync_db(get_db_connection) -> bool:
    """Initialize schema 'sponsorsync' (20 bp_* tables) safely across multiple workers."""
    conn = get_db_connection()
    if not conn:
        LOGGER.warning("PostgreSQL unreachable during startup bootstrap; check DB_* / DATABASE_URL in .env.")
        return False
    try:
        cur = conn.cursor()
        try:
            cur.execute("SELECT pg_advisory_lock(%s);", (_DB_INIT_LOCK_KEY,))
            conn.commit()
        finally:
            cur.close()

        from utils.sponsorsync_service import ensure_sponsorsync_tables
        ensure_sponsorsync_tables(conn)
        return True
    except Exception as exc:
        LOGGER.warning("SponsorSync DB bootstrap warning: %s", exc)
        try:
            conn.rollback()
        except Exception:
            pass
        return False
    finally:
        try:
            cur_u = conn.cursor()
            cur_u.execute("SELECT pg_advisory_unlock(%s);", (_DB_INIT_LOCK_KEY,))
            conn.commit()
            cur_u.close()
        except Exception:
            pass
        conn.close()


def create_app() -> Flask:
    """Application factory configured for Gunicorn behind Nginx SSL on port 5012."""
    is_prod = (os.environ.get("APP_ENV") or "").strip().lower() == "production"
    port = int(os.environ.get("PORT") or "5012")

    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
        static_url_path="/static",
    )
    app.url_map.strict_slashes = False
    secret_val = (
        os.environ.get("SECRET_KEY")
        or os.environ.get("FLASK_SECRET_KEY")
        or ""
    ).strip()
    if is_prod and not secret_val:
        raise RuntimeError("SECRET_KEY obligatoriu in mediul de productie.")
    app.secret_key = secret_val or secrets.token_hex(32)
    app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
    app.config["PORT"] = port
    app.config["IS_PRODUCTION"] = is_prod
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = is_prod

    os.makedirs(os.path.join(BASE_DIR, "data", "sponsorsync_media", "videos"), exist_ok=True)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    from sponsorsync_routes import get_db_connection, sponsorsync_bp
    app.register_blueprint(sponsorsync_bp)

    bootstrap_sponsorsync_db(get_db_connection)

    @app.route("/")
    def root_entry():
        return redirect("/sponsorsync", code=302)

    @app.route("/login")
    def alias_login():
        return redirect("/sponsorsync/login", code=302)

    @app.route("/despre")
    def alias_despre():
        return redirect("/sponsorsync/despre", code=302)

    @app.route("/legal")
    def alias_legal():
        return redirect("/sponsorsync/legal", code=302)

    @app.route("/studio")
    def alias_studio():
        return redirect("/sponsorsync", code=302)

    @app.route("/admin")
    def alias_admin():
        return redirect("/sponsorsync/admin", code=302)

    @app.route("/creator-dashboard")
    def alias_creator_dashboard():
        return redirect("/sponsorsync/creator-dashboard", code=302)

    @app.route("/health")
    def health():
        db_ok = False
        conn = get_db_connection()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute("SELECT 1;")
                cur.fetchone()
                cur.close()
                db_ok = True
            except Exception:
                db_ok = False
            finally:
                conn.close()
        status_code = 200 if db_ok else 503
        return jsonify({
            "ok": db_ok,
            "service": "SponsorSync Studio",
            "status": "ok" if db_ok else "degraded",
            "db_ok": db_ok,
        }), status_code

    @app.errorhandler(404)
    def handle_404(_err):
        if _wants_json_error():
            return jsonify({"success": False, "ok": False, "error": "Resursa solicitata nu a fost gasita."}), 404
        return render_template("sponsorsync/sponsorsync_404.html", ss_asset_ver="20261213b"), 404

    @app.errorhandler(413)
    def handle_413(_err):
        if _wants_json_error():
            return jsonify({"success": False, "ok": False, "message": "Fisierul depaseste limita maxima de 25 MB."}), 413
        return "Fisierul depaseste limita de 25 MB (SponsorSync Studio).", 413

    @app.errorhandler(500)
    def handle_500(_err):
        if _wants_json_error():
            return jsonify({"success": False, "ok": False, "message": "Eroare interna a serverului."}), 500
        return render_template("sponsorsync/sponsorsync_404.html", ss_asset_ver="20261213b"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app_port = int(app.config.get("PORT", 5012))
    LOGGER.info("Pornire locala SponsorSync Studio pe http://127.0.0.1:%s", app_port)
    app.run(host="127.0.0.1", port=app_port, debug=False)
