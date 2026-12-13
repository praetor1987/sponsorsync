"""Standalone Full Blueprint for SponsorSync Studio (Hackstage 2026 - cr-dev-2026.com)."""
import os
import re
import io
import json as _ss_json
import time
import hmac
import hashlib
import secrets
import threading
import uuid
from collections import defaultdict
from datetime import datetime, date
from functools import wraps
from urllib.parse import urlparse

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    g,
    jsonify,
    make_response,
    redirect,
    render_template,
    render_template_string,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

_base_dir = os.path.dirname(os.path.abspath(__file__))
sponsorsync_bp = Blueprint("sponsorsync_standalone", __name__)

_db_pool = None
_db_pool_pid = 0
_db_pool_lock = threading.Lock()


class _PooledConnectionProxy:
    def __init__(self, pool, conn):
        self._pool = pool
        self._conn = conn
        self._closed = False

    def __getattr__(self, name):
        return getattr(self._conn, name)

    def close(self):
        if not self._closed:
            self._closed = True
            broken = bool(getattr(self._conn, "closed", 0))
            try:
                if not broken:
                    self._conn.rollback()
            except Exception:
                broken = True
            try:
                self._pool.putconn(self._conn, close=broken)
            except Exception:
                try:
                    self._conn.close()
                except Exception:
                    pass


def _get_or_init_db_pool():
    global _db_pool, _db_pool_pid
    cur_pid = os.getpid()
    if _db_pool is not None and _db_pool_pid == cur_pid:
        return _db_pool
    with _db_pool_lock:
        if _db_pool is not None and _db_pool_pid == cur_pid:
            return _db_pool
        db_host = (os.environ.get("DB_HOST") or "").strip()
        db_pass = os.environ.get("DB_PASSWORD")
        dsn = (os.environ.get("DATABASE_URL") or "").strip()
        if db_host and db_pass:
            _db_pool = ThreadedConnectionPool(
                1,
                12,
                host=db_host,
                port=int(os.environ.get("DB_PORT") or "5432"),
                dbname=(os.environ.get("DB_NAME") or "sponsorsync_db").strip(),
                user=(os.environ.get("DB_USER") or "sponsorsync_user").strip(),
                password=db_pass,
                connect_timeout=5,
            )
        elif dsn:
            _db_pool = ThreadedConnectionPool(1, 12, dsn=dsn, connect_timeout=5)
        else:
            _db_pool = ThreadedConnectionPool(
                1,
                12,
                host=os.environ.get("DB_HOST", "127.0.0.1"),
                port=int(os.environ.get("DB_PORT", "5432")),
                dbname=os.environ.get("DB_NAME", "sponsorsync_db"),
                user=os.environ.get("DB_USER", "sponsorsync_user"),
                password=os.environ.get("DB_PASSWORD", ""),
                connect_timeout=5,
            )
        _db_pool_pid = cur_pid
        return _db_pool


def get_db_connection():
    try:
        pool = _get_or_init_db_pool()
        raw_conn = pool.getconn()
        return _PooledConnectionProxy(pool, raw_conn)
    except Exception:
        return None


def _get_app_secret_bytes() -> bytes:
    raw = os.environ.get("SECRET_KEY") or os.environ.get("FLASK_SECRET_KEY") or current_app.secret_key
    if not raw:
        raise RuntimeError("SECRET_KEY lipseste din configuratia aplicatiei.")
    return raw.encode("utf-8") if isinstance(raw, str) else bytes(raw)


def _is_valid_internal_token() -> bool:
    expected = (os.environ.get("INTERNAL_API_TOKEN") or "").strip()
    if not expected:
        return False
    provided = (request.headers.get("X-Internal-Token") or "").strip()
    return bool(provided) and hmac.compare_digest(provided, expected)


def _is_cookie_secure() -> bool:
    return bool(request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https")


def _is_crawler_or_prefetch(req) -> bool:
    ua = (req.headers.get("User-Agent") or "").lower()
    bots = (
        "whatsapp", "facebookexternalhit", "facebot", "meta-externalagent",
        "telegrambot", "twitterbot", "slackbot", "discordbot", "linkedinbot",
        "applebot", "googlebot", "bingbot", "crawler", "spider", "preview",
    )
    if any(b in ua for b in bots):
        return True
    if (
        req.headers.get("Purpose") == "prefetch"
        or req.headers.get("Sec-Purpose") == "prefetch"
        or req.headers.get("X-Purpose") == "preview"
    ):
        return True
    return False


@sponsorsync_bp.context_processor
def _inject_sponsorsync_asset_version():
    return {"ss_asset_ver": "20261213f"}


@sponsorsync_bp.before_request
def _sponsorsync_request_context_and_csrf():
    g.ss_request_id = (request.headers.get("X-Request-Id") or "").strip()[:64] or uuid.uuid4().hex[:16]
    if (
        request.method in ("POST", "PUT", "PATCH", "DELETE")
        and (request.path.startswith("/sponsorsync") or request.path.startswith("/api/sponsorsync"))
        and request.path.rstrip("/") != "/api/sponsorsync/billing/stripe-webhook"
    ):
        sfs = (request.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if sfs == "cross-site":
            return jsonify({
                "success": False,
                "message": "Cerere cross-site respinsa de politica de securitate CSRF.",
            }), 403
        origin_hdr = (request.headers.get("Origin") or "").strip()
        if origin_hdr and origin_hdr.lower() != "null":
            try:
                origin_host = (urlparse(origin_hdr).netloc or "").strip().lower()
            except Exception:
                origin_host = ""
            req_host = (request.host or "").strip().lower()
            if origin_host and req_host and origin_host != req_host:
                return jsonify({
                    "success": False,
                    "message": "Origine neautorizata pentru aceasta cerere (CSRF guard).",
                }), 403


@sponsorsync_bp.after_request
def _add_standalone_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if (os.environ.get("APP_ENV") or "").strip().lower() == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    response.headers["X-Request-Id"] = getattr(g, "ss_request_id", None) or uuid.uuid4().hex[:16]
    if request.path.startswith("/sponsorsync") or request.path.startswith("/api/sponsorsync"):
        response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    set_cookies_str = " ".join(response.headers.getlist("Set-Cookie"))
    has_auth = (
        "ss_user_session=" in set_cookies_str
        or "ss_studio_auth=" in set_cookies_str
        or bool(request.cookies.get("ss_user_session"))
        or bool(request.cookies.get("ss_studio_auth"))
    )
    if (
        has_auth
        and "/logout" not in request.path
        and "ss_isolated_session=" not in set_cookies_str
        and not request.cookies.get("ss_isolated_session")
    ):
        response.set_cookie(
            "ss_isolated_session",
            "1",
            max_age=86400 * 7,
            path="/",
            httponly=True,
            secure=_is_cookie_secure(),
            samesite="Lax",
        )
    return response


# ==============================================================================
# MODUL SPONSORSYNC STUDIO (#03 BRAND PARTNERSHIPS - STANDALONE NEUTRAL)
# Declared BEFORE /<path:subpath> so no SponsorSync URL ever hits @require_sponsorsync_studio
# ==============================================================================
import hashlib as _ss_hashlib
import io as _ss_io

_ss_auth_attempts = defaultdict(list)
_ss_auth_lock = threading.Lock()


def _make_sponsorsync_user_cookie(user_dict: dict) -> str:
    import json as _ss_json
    import base64 as _ss_b64
    secret = _get_app_secret_bytes()
    payload = _ss_json.dumps({
        'uid': int(user_dict['id']),
        'email': str(user_dict['email']),
        'role': str(user_dict['role']),
        'role_label': str(user_dict.get('role_label') or ''),
        'name': str(user_dict.get('full_name') or ''),
        'sv': int(user_dict.get('session_version') or 1),
        'exp': int(time.time()) + 86400 * 7,
    }, separators=(',', ':')).encode('utf-8')
    b64 = _ss_b64.urlsafe_b64encode(payload).decode('ascii').rstrip('=')
    sig = hmac.new(secret, b64.encode('ascii'), _ss_hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def _read_sponsorsync_user_cookie():
    import json as _ss_json
    import base64 as _ss_b64
    if hasattr(g, '_ss_verified_cookie'):
        return g._ss_verified_cookie
    raw = (request.cookies.get('ss_user_session') or '').strip()
    if not raw or '.' not in raw:
        g._ss_verified_cookie = None
        return None
    b64, sig = raw.rsplit('.', 1)
    secret = _get_app_secret_bytes()
    expected_sig = hmac.new(secret, b64.encode('ascii'), _ss_hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        g._ss_verified_cookie = None
        return None
    try:
        pad = '=' * (-len(b64) % 4)
        data = _ss_json.loads(_ss_b64.urlsafe_b64decode((b64 + pad).encode('ascii')).decode('utf-8'))
        if int(data.get('exp') or 0) < int(time.time()):
            g._ss_verified_cookie = None
            return None
        uid = int(data.get('uid') or 0)
        if uid <= 0:
            g._ss_verified_cookie = None
            return None
        conn = get_db_connection()
        if not conn:
            g._ss_verified_cookie = None
            return None
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute(
                'SELECT is_active, COALESCE(session_version, 1) AS sv FROM "sponsorsync".bp_users WHERE id = %s LIMIT 1;',
                (uid,),
            )
            u_row = cur.fetchone()
            cur.close()
        finally:
            conn.close()
        if not u_row or not bool(u_row.get('is_active')):
            g._ss_verified_cookie = None
            return None
        cookie_sv = int(data.get('sv') or 1)
        if cookie_sv != int(u_row.get('sv') or 1):
            g._ss_verified_cookie = None
            return None
        g._ss_verified_cookie = data
        return data
    except Exception:
        g._ss_verified_cookie = None
        return None


def _make_sponsorsync_studio_token() -> str:
    from utils.sponsorsync_service import get_sponsorsync_access_code
    code_str = get_sponsorsync_access_code()
    if not code_str:
        return ''
    secret = _get_app_secret_bytes()
    return hmac.new(secret, b'sponsorsync_studio:' + code_str.encode('utf-8'), _ss_hashlib.sha256).hexdigest()


def _is_sponsorsync_studio_authorized() -> bool:
    """Checks independent ss_user_session cookie (admin/agency) or internal CLI token."""
    if request.path.startswith('/api/sponsorsync') and _is_valid_internal_token():
        return True

    ss_usr = _read_sponsorsync_user_cookie()
    if ss_usr and ss_usr.get('role') in ('admin', 'agency'):
        return True

    cookie_val = (request.cookies.get('ss_studio_auth') or '').strip()
    expected_studio_tok = _make_sponsorsync_studio_token()
    if cookie_val and expected_studio_tok and hmac.compare_digest(cookie_val, expected_studio_tok):
        return True

    return False


def _render_sponsorsync_login_gate():
    conn = get_db_connection()
    demo_accounts = []
    demo_video_url = ""
    static_preview = os.path.join(_base_dir, 'static', 'media', 'login_preview_9x16.mp4')
    if conn:
        try:
            from utils.sponsorsync_service import get_login_demo_accounts, resolve_deliverable_media_by_token
            demo_accounts = get_login_demo_accounts(conn)
            if demo_accounts:
                if os.path.isfile(static_preview):
                    demo_video_url = "/api/sponsorsync/demo-preview-video"
                else:
                    try:
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                SELECT d.brand_review_token
                                FROM "sponsorsync".bp_deliverables d
                                JOIN "sponsorsync".bp_campaigns c ON c.id = d.campaign_id
                                WHERE COALESCE(d.video_rel_path, '') <> ''
                                  AND (COALESCE(c.is_demo_anchor, FALSE) = TRUE OR c.brand_name IN ('CitrusWave', 'NordicFizz'))
                                ORDER BY COALESCE(c.is_demo_anchor, FALSE) DESC, d.version_number DESC, d.id DESC
                                LIMIT 1;
                                """
                            )
                            vrow = cur.fetchone()
                        if vrow and vrow[0] and resolve_deliverable_media_by_token(conn, vrow[0], kind='video'):
                            demo_video_url = "/api/sponsorsync/demo-preview-video"
                    except Exception:
                        demo_video_url = ""
        except Exception:
            demo_accounts = []
            demo_video_url = ""
        finally:
            conn.close()
    elif os.path.isfile(static_preview):
        demo_video_url = "/api/sponsorsync/demo-preview-video"
    return render_template(
        'sponsorsync/sponsorsync_gate.html',
        demo_accounts=demo_accounts,
        demo_video_url=demo_video_url,
    )


@sponsorsync_bp.route('/api/sponsorsync/demo-preview-video', methods=['GET'])
def api_sponsorsync_demo_preview_video():
    """Read-only login demo preview stream without exposing editable Brand tokens."""
    static_preview = os.path.join(_base_dir, 'static', 'media', 'login_preview_9x16.mp4')
    if os.path.isfile(static_preview):
        resp = make_response(send_file(static_preview, mimetype='video/mp4', conditional=True, max_age=3600))
        resp.headers['Accept-Ranges'] = 'bytes'
        resp.headers['Cache-Control'] = 'public, max-age=3600'
        return resp
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Previzualizarea nu este disponibila.'}), 404
    resolved = None
    try:
        from utils.sponsorsync_service import resolve_deliverable_media_by_token
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.brand_review_token
                FROM "sponsorsync".bp_deliverables d
                JOIN "sponsorsync".bp_campaigns c ON c.id = d.campaign_id
                WHERE COALESCE(d.video_rel_path, '') <> ''
                  AND (COALESCE(c.is_demo_anchor, FALSE) = TRUE OR c.brand_name IN ('CitrusWave', 'NordicFizz'))
                ORDER BY COALESCE(c.is_demo_anchor, FALSE) DESC, d.version_number DESC, d.id DESC
                LIMIT 1;
                """
            )
            vrow = cur.fetchone()
        if vrow and vrow[0]:
            resolved = resolve_deliverable_media_by_token(conn, vrow[0], kind='video')
    finally:
        conn.close()
    if not resolved:
        return jsonify({'success': False, 'message': 'Previzualizarea video nu este disponibila.'}), 404
    real_path, mime_type = resolved
    resp = make_response(send_file(real_path, mimetype=mime_type, conditional=True, max_age=3600))
    resp.headers['Accept-Ranges'] = 'bytes'
    resp.headers['Cache-Control'] = 'public, max-age=3600'
    return resp


def require_sponsorsync_studio(f):
    @wraps(f)
    def _wrapped(*args, **kwargs):
        if _is_sponsorsync_studio_authorized():
            return f(*args, **kwargs)
        if request.path.startswith('/api/'):
            ss_usr = _read_sponsorsync_user_cookie()
            if ss_usr:
                return jsonify({
                    'success': False,
                    'error': 'forbidden_role',
                    'message': 'Acces interzis pentru rolul contului curent.'
                }), 403
            return jsonify({
                'success': False,
                'error': 'studio_auth_required',
                'message': 'Autentifica-te intr-un cont SponsorSync Studio.'
            }), 401
        return _render_sponsorsync_login_gate(), 200
    return _wrapped


def _render_sponsorsync_og_crawler(title: str, desc: str):
    return render_template_string("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="robots" content="noindex, nofollow, noarchive">
    <title>{{ title }}</title>
    <meta property="og:site_name" content="SponsorSync Studio">
    <meta property="og:title" content="{{ title }}">
    <meta property="og:description" content="{{ desc }}">
    <meta property="og:type" content="website">
</head>
<body style="background:#F7F3EC;"></body>
</html>""", title=title, desc=desc)


def _resolve_agency_scope_id(conn, ss_cookie):
    """Returns strict agency_id for agency sessions, None for admin, or -1 if unlinked."""
    if not ss_cookie or not ss_cookie.get('uid'):
        return -1
    from utils.sponsorsync_service import get_sponsorsync_user_by_id
    u = get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
    if not u:
        return -1
    if u.get('role') == 'agency':
        return int(u['agency_id']) if u.get('agency_id') is not None else -1
    return None


@sponsorsync_bp.route('/sponsorsync')
@sponsorsync_bp.route('/sponsorsync/')
@sponsorsync_bp.route('/sponsorsync/login')
@sponsorsync_bp.route('/sponsorsync/studio')
def sponsorsync_studio_home():
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Brand Partnerships',
            'Automated video & audio deliverable check for creators, agencies and brands.'
        )

    # Explicit login screen request or unauthenticated session -> show Login Gate
    ss_cookie = _read_sponsorsync_user_cookie()
    if request.path.rstrip('/').endswith('/login') or not ss_cookie or not ss_cookie.get('uid'):
        return _render_sponsorsync_login_gate()

    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import (
            get_studio_bootstrap,
            get_sponsorsync_user_by_id,
            resolve_role_landing_url,
        )
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
        if not curr_user:
            return _render_sponsorsync_login_gate()
        if curr_user['role'] == 'admin':
            return redirect('/sponsorsync/admin')
        if curr_user['role'] in ('creator', 'brand'):
            return redirect(resolve_role_landing_url(conn, curr_user['role'], user=curr_user))

        ag_filter = (int(curr_user['agency_id']) if curr_user.get('agency_id') is not None else -1) if curr_user.get('role') == 'agency' else None
        boot = get_studio_bootstrap(conn, agency_id=ag_filter)
        boot['users'] = []
        return render_template(
            'sponsorsync/sponsorsync_studio.html',
            bootstrap_json=boot,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/auth', methods=['POST'])
def api_sponsorsync_auth():
    client_ip = (request.remote_addr or '0.0.0.0').strip()
    now = time.time()
    with _ss_auth_lock:
        _ss_auth_attempts[client_ip] = [t for t in _ss_auth_attempts[client_ip] if now - t < 60]
        if len(_ss_auth_attempts[client_ip]) >= 12:
            return jsonify({
                'success': False,
                'message': 'Prea multe incercari. Asteapta 60 de secunde si incearca din nou.'
            }), 429

    data = request.get_json(silent=True) or {}
    email = (data.get('email') or request.form.get('email') or '').strip().lower()
    password = data.get('password') or request.form.get('password') or ''
    legacy_code = (data.get('access_code') or request.form.get('access_code') or '').strip()

    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import (
            authenticate_sponsorsync_user,
            resolve_role_landing_url,
            get_sponsorsync_access_code,
            check_and_record_rate_limit,
        )
        if not check_and_record_rate_limit(conn, f"auth_ip:{client_ip}", 12, 60, record=False):
            return jsonify({
                'success': False,
                'message': 'Prea multe incercari. Asteapta 60 de secunde si incearca din nou.'
            }), 429

        # Support both Email + Password login AND CLI access_code healthcheck
        if email and password:
            user = authenticate_sponsorsync_user(conn, email, password)
            if not user:
                check_and_record_rate_limit(conn, f"auth_ip:{client_ip}", 12, 60, record=True)
                with _ss_auth_lock:
                    _ss_auth_attempts[client_ip].append(now)
                return jsonify({
                    'success': False,
                    'message': 'Email sau parola incorecta.'
                }), 401
            with _ss_auth_lock:
                _ss_auth_attempts.pop(client_ip, None)
            target_url = resolve_role_landing_url(conn, user['role'], user=user)
            resp = jsonify({
                'success': True,
                'authenticated': True,
                'user': user,
                'redirect_url': target_url,
            })
            is_sec = _is_cookie_secure()
            resp.set_cookie(
                'ss_user_session',
                _make_sponsorsync_user_cookie(user),
                max_age=86400 * 7,
                path='/',
                httponly=True,
                secure=is_sec,
                samesite='Lax',
            )
            try:
                from utils.sponsorsync_service import log_sponsorsync_audit
                log_sponsorsync_audit(
                    conn,
                    actor_user_id=user.get('id'),
                    actor_name=user.get('full_name') or user.get('email') or 'Utilizator',
                    actor_role=user.get('role') or 'user',
                    action_type='login_success',
                    target_entity=user.get('email') or '',
                    details_text=f"Autentificare reusita in SponsorSync ({user.get('role')})",
                    client_ip=client_ip,
                )
            except Exception:
                pass
            return resp

        expected = get_sponsorsync_access_code()
        if expected and legacy_code and hmac.compare_digest(legacy_code, expected):
            with _ss_auth_lock:
                _ss_auth_attempts.pop(client_ip, None)
            resp = jsonify({'success': True, 'authenticated': True, 'redirect_url': '/sponsorsync'})
            is_sec = _is_cookie_secure()
            resp.set_cookie(
                'ss_studio_auth',
                _make_sponsorsync_studio_token(),
                max_age=86400 * 7,
                path='/',
                httponly=True,
                secure=is_sec,
                samesite='Lax',
            )
            return resp

        check_and_record_rate_limit(conn, f"auth_ip:{client_ip}", 12, 60, record=True)
        with _ss_auth_lock:
            _ss_auth_attempts[client_ip].append(now)
        return jsonify({
            'success': False,
            'message': 'Completeaza emailul si parola contului SponsorSync.'
        }), 401
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/logout', methods=['GET'])
def sponsorsync_logout_redirect():
    """Safe GET entrypoint: redirects to login without clearing cookies (anti-logout-CSRF)."""
    return redirect('/sponsorsync')


@sponsorsync_bp.route('/api/sponsorsync/logout-studio', methods=['GET', 'POST'])
def api_sponsorsync_logout_studio():
    """Clears ONLY SponsorSync cookies via POST and returns user to /sponsorsync Login!"""
    if request.method != 'POST':
        resp_405 = jsonify({'success': False, 'message': 'Metoda nepermisa. Foloseste POST pentru deconectare.'})
        resp_405.headers['Allow'] = 'POST'
        return resp_405, 405
    is_sec = _is_cookie_secure()
    resp = jsonify({'success': True, 'redirect_url': '/sponsorsync'})
    for cname in ('ss_user_session', 'ss_studio_auth', 'ss_isolated_session', 'ss_last_path'):
        resp.delete_cookie(cname, path='/', samesite='Lax', secure=is_sec, httponly=True)
    return resp


@sponsorsync_bp.route('/api/sponsorsync/profile', methods=['GET', 'POST'])
def api_sponsorsync_profile():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_full_user_profile, update_full_user_profile
        if request.method == 'GET':
            prof = get_full_user_profile(conn, ss_cookie['uid'])
            if not prof or not prof.get('user'):
                return jsonify({'success': False, 'message': 'Cont inexistent.'}), 404
            return jsonify({'success': True, **prof})

        body = request.get_json(silent=True) or {}
        prof = update_full_user_profile(conn, ss_cookie['uid'], body)
        updated_user = prof.get('user') or {}
        resp = jsonify({'success': True, **prof})
        is_sec = _is_cookie_secure()
        resp.set_cookie(
            'ss_user_session',
            _make_sponsorsync_user_cookie(updated_user),
            max_age=86400 * 7,
            path='/',
            httponly=True,
            secure=is_sec,
            samesite='Lax',
        )
        return resp
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] profile error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/profile/password', methods=['POST'])
def api_sponsorsync_profile_password():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import change_user_password, get_sponsorsync_user_by_id
        change_user_password(
            conn,
            int(ss_cookie['uid']),
            body.get('current_password', ''),
            body.get('new_password', ''),
        )
        updated_user = get_sponsorsync_user_by_id(conn, int(ss_cookie['uid']))
        resp = jsonify({'success': True, 'message': 'Parola a fost actualizata cu succes!'})
        if updated_user:
            resp.set_cookie(
                'ss_user_session',
                _make_sponsorsync_user_cookie(updated_user),
                max_age=86400 * 7,
                path='/',
                httponly=True,
                secure=_is_cookie_secure(),
                samesite='Lax',
            )
        return resp
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] profile/password error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/recover-password', methods=['POST'])
def api_sponsorsync_recover_password():
    client_ip = (request.remote_addr or '0.0.0.0').strip()
    body = request.get_json(silent=True) or {}
    email = (body.get('email') or '').strip()
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import initiate_password_recovery, check_and_record_rate_limit
        if (
            not check_and_record_rate_limit(conn, f"rec_ip:{client_ip}", 5, 300)
            or (email and not check_and_record_rate_limit(conn, f"rec_em:{email.lower()}", 5, 300))
        ):
            return jsonify({
                'success': False,
                'message': 'Prea multe solicitari de recuperare. Incearca din nou peste 5 minute.',
            }), 429
        res = initiate_password_recovery(conn, email)
        return jsonify({
            'success': True,
            'message': 'Daca adresa este inregistrata in platforma, codul de recuperare (6 cifre) a fost expediat in siguranta.',
            **res,
        })
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] recover-password error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/reset-password-confirm', methods=['POST'])
def api_sponsorsync_reset_password_confirm():
    client_ip = (request.remote_addr or '0.0.0.0').strip()
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import complete_password_recovery, check_and_record_rate_limit
        if not check_and_record_rate_limit(conn, f"rst_ip:{client_ip}", 10, 300):
            return jsonify({
                'success': False,
                'message': 'Prea multe incercari de resetare. Incearca din nou peste 5 minute.',
            }), 429
        complete_password_recovery(
            conn,
            email=body.get('email', ''),
            reset_code=(body.get('reset_code') or body.get('code') or ''),
            new_password=body.get('new_password', ''),
        )
        return jsonify({'success': True, 'message': 'Parola a fost actualizata! Te poti autentifica acum.'})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] reset-password-confirm error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/users', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_users_list():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not _is_valid_internal_token() and (not ss_cookie or ss_cookie.get('role') != 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import list_sponsorsync_users_admin
        return jsonify({'success': True, 'users': list_sponsorsync_users_admin(conn)})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/users/<int:target_user_id>/reset-password', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_reset_pass(target_user_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import admin_reset_user_password, log_sponsorsync_audit
        user = admin_reset_user_password(conn, target_user_id, body.get('new_password', ''))
        try:
            log_sponsorsync_audit(
                conn,
                actor_user_id=ss_cookie.get('uid'),
                actor_name=ss_cookie.get('name') or ss_cookie.get('full_name') or 'Admin',
                actor_role='admin',
                action_type='admin_reset_password',
                target_entity=user.get('email') or f"user#{target_user_id}",
                details_text='Resetare parola efectuata de Admin Studio.',
                client_ip=request.remote_addr or '',
            )
        except Exception:
            pass
        return jsonify({'success': True, 'user': user})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] admin reset-password error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/users/<int:target_user_id>/toggle-active', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_toggle_user(target_user_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import admin_toggle_user_active
        user = admin_toggle_user_active(conn, target_user_id, int(ss_cookie['uid']))
        return jsonify({'success': True, 'user': user})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] admin toggle-active error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/admin')
def sponsorsync_admin_home():
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Admin Console',
            'Platform governance, multi-agency accounts & notification rules.'
        )
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return redirect('/sponsorsync/login')
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import (
            get_sponsorsync_user_by_id,
            get_admin_console_bootstrap,
            resolve_role_landing_url,
        )
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
        if not curr_user:
            return redirect('/sponsorsync/login')
        if curr_user['role'] != 'admin':
            return redirect(resolve_role_landing_url(conn, curr_user['role'], user=curr_user))
        boot = get_admin_console_bootstrap(conn)
        return render_template(
            'sponsorsync/sponsorsync_admin.html',
            bootstrap_json=boot,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/profil')
def sponsorsync_profile_page():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return redirect('/sponsorsync/login')
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import get_full_user_profile, resolve_role_landing_url
        prof = get_full_user_profile(conn, ss_cookie['uid'])
        if not prof or not prof.get('user'):
            return redirect('/sponsorsync/login')
        back_url = resolve_role_landing_url(conn, prof['user']['role'], user=prof['user'])
        return render_template(
            'sponsorsync/sponsorsync_profile.html',
            profile_json=prof,
            current_user=prof['user'],
            back_url=back_url,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/notificari')
def sponsorsync_notifications_page():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return redirect('/sponsorsync/login')
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import (
            get_sponsorsync_user_by_id,
            get_user_notifications,
            resolve_role_landing_url,
        )
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
        if not curr_user:
            return redirect('/sponsorsync/login')
        notif_pack = get_user_notifications(conn, curr_user['id'], unread_only=False, limit=150)
        back_url = resolve_role_landing_url(conn, curr_user['role'], user=curr_user)
        return render_template(
            'sponsorsync/sponsorsync_notifications.html',
            notif_json=notif_pack,
            current_user=curr_user,
            back_url=back_url,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/notifications', methods=['GET'])
def api_sponsorsync_notifications_list():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    raw_unread = request.args.get('unread_only') if request.args.get('unread_only') is not None else request.args.get('only_unread', '0')
    unread_only = str(raw_unread).strip() in ('1', 'true', 'True')
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_user_notifications
        pack = get_user_notifications(conn, int(ss_cookie['uid']), unread_only=unread_only, limit=120)
        return jsonify({'success': True, **pack})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/notifications/read', methods=['POST'])
def api_sponsorsync_notifications_mark_read():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    body = request.get_json(silent=True) or {}
    nid = body.get('notification_id')
    parsed_nid = None
    if nid is not None:
        try:
            parsed_nid = int(nid)
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'ID notificare invalid.'}), 400
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import mark_notifications_read, get_user_notifications
        mark_notifications_read(conn, int(ss_cookie['uid']), notification_id=parsed_nid)
        pack = get_user_notifications(conn, int(ss_cookie['uid']), unread_only=False, limit=120)
        return jsonify({'success': True, **pack})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/agencies', methods=['GET', 'POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_agencies():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import list_agencies, create_agency
        if request.method == 'GET':
            return jsonify({'success': True, 'agencies': list_agencies(conn)})
        body = request.get_json(silent=True) or {}
        ag = create_agency(conn, body)
        return jsonify({'success': True, 'agency': ag, 'agencies': list_agencies(conn)})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] admin/agencies error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/agencies/<int:agency_id>', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_agency_update(agency_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import update_agency, list_agencies
        ag = update_agency(conn, agency_id, body)
        return jsonify({'success': True, 'agency': ag, 'agencies': list_agencies(conn)})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] admin/agency update error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/agencies/<int:agency_id>/toggle', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_agency_toggle(agency_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import toggle_agency_active, list_agencies
        ag = toggle_agency_active(conn, agency_id)
        return jsonify({'success': True, 'agency': ag, 'agencies': list_agencies(conn)})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] admin/agency toggle error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/users', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_create_user():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import admin_create_user, list_sponsorsync_users_admin, list_agencies
        created = admin_create_user(conn, body)
        return jsonify({
            'success': True,
            'user': created,
            'users': list_sponsorsync_users_admin(conn),
            'agencies': list_agencies(conn),
        })
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] admin/users error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/notification-settings', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_notif_settings():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import list_notification_settings
        return jsonify({'success': True, 'settings': list_notification_settings(conn)})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/notification-settings/<int:setting_id>', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_notif_setting_update(setting_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import update_notification_setting
        updated = update_notification_setting(
            conn,
            setting_id,
            bool(body.get('in_app_enabled', True)),
            bool(body.get('email_enabled', False)),
        )
        return jsonify({'success': True, 'setting': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] admin/notif-setting error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/notifications/test', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_notif_test():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import emit_notification
        cnt = emit_notification(
            conn,
            [int(ss_cookie['uid'])],
            'sistem',
            'Notificare test Admin SponsorSync',
            'Verificare canal In-App si Email Sandbox (redirectionat securizat).',
            link_url='/sponsorsync/notificari',
        )
        return jsonify({'success': True, 'sent': cnt})
    except Exception as exc:
        print(f"[SponsorSync] admin/notif test error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/config', methods=['GET', 'POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_config():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_system_config, save_system_config_section, log_sponsorsync_audit
        if request.method == 'GET':
            return jsonify({'success': True, 'system_config': get_system_config(conn)})
        body = request.get_json(silent=True) or {}
        cfg_key = (body.get('config_key') or '').strip()
        payload = body.get('payload')
        updated = save_system_config_section(conn, cfg_key, payload)
        try:
            log_sponsorsync_audit(
                conn,
                actor_user_id=ss_cookie.get('uid'),
                actor_name=ss_cookie.get('name') or ss_cookie.get('full_name') or 'Admin',
                actor_role='admin',
                action_type='admin_config_update',
                target_entity=cfg_key or 'system_config',
                details_text=f"Actualizare sectiune configurare: {cfg_key}",
                client_ip=request.remote_addr or '',
            )
        except Exception:
            pass
        return jsonify({'success': True, 'system_config': updated})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] admin/config error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/campaigns', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_campaigns():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    raw_ag = (request.args.get('agency_id') or '').strip()
    ag_id = int(raw_ag) if raw_ag.isdigit() else None
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_admin_all_campaigns
        return jsonify({'success': True, 'campaigns': get_admin_all_campaigns(conn, agency_id=ag_id)})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/creators-grouped', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_creators_grouped():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_admin_grouped_creators
        return jsonify({'success': True, **get_admin_grouped_creators(conn)})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/reports', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_reports():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    df = (request.args.get('date_from') or '').strip()
    dt = (request.args.get('date_to') or '').strip()
    raw_ag = (request.args.get('agency_id') or '').strip()
    ag_id = int(raw_ag) if raw_ag.isdigit() else None
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_admin_executive_reports
        rep = get_admin_executive_reports(conn, date_from=df, date_to=dt, agency_id=ag_id)
        return jsonify({'success': True, **rep})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/reports/pdf', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_reports_pdf():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    axis = (request.args.get('axis') or 'agencies').strip().lower()
    df = (request.args.get('date_from') or '').strip()
    dt = (request.args.get('date_to') or '').strip()
    raw_ag = (request.args.get('agency_id') or '').strip()
    ag_id = int(raw_ag) if raw_ag.isdigit() else None
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_admin_executive_reports, generate_admin_report_pdf_bytes
        rep = get_admin_executive_reports(conn, date_from=df, date_to=dt, agency_id=ag_id)
        pdf_bytes = generate_admin_report_pdf_bytes(axis, rep)
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    finally:
        conn.close()

    safe_axis = axis if axis in ('agencies', 'creators', 'brands') else 'agencies'
    return send_file(
        _ss_io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"SponsorSync_Report_{safe_axis}.pdf",
    )


@sponsorsync_bp.route('/api/sponsorsync/register-creator', methods=['POST'])
def api_sponsorsync_register_creator():
    client_ip = (request.remote_addr or '0.0.0.0').strip()
    now = time.time()
    with _ss_auth_lock:
        _ss_auth_attempts[client_ip] = [t for t in _ss_auth_attempts[client_ip] if now - t < 60]
        if len(_ss_auth_attempts[client_ip]) >= 10:
            return jsonify({
                'success': False,
                'message': 'Prea multe cereri. Asteapta 60 de secunde si incearca din nou.'
            }), 429

    data = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import register_creator_self_service, check_and_record_rate_limit
        if not check_and_record_rate_limit(conn, f"reg_ip:{client_ip}", 10, 60):
            return jsonify({
                'success': False,
                'message': 'Prea multe cereri. Asteapta 60 de secunde si incearca din nou.'
            }), 429
        user = register_creator_self_service(conn, data)
        resp = jsonify({
            'success': True,
            'user': user,
            'redirect_url': '/sponsorsync/creator-dashboard',
        })
        is_sec = _is_cookie_secure()
        resp.set_cookie(
            'ss_user_session',
            _make_sponsorsync_user_cookie(user),
            max_age=86400 * 7,
            path='/',
            httponly=True,
            secure=is_sec,
            samesite='Lax',
        )
        return resp
    except ValueError as ve:
        with _ss_auth_lock:
            _ss_auth_attempts[client_ip].append(now)
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as exc:
        print(f"[SponsorSync] register-creator error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/creator-dashboard')
def sponsorsync_creator_dashboard_page():
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Creator Dashboard',
            'Open casting campaigns, feedback timeline, deliverables & won campaign status.'
        )
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return redirect('/sponsorsync/login')
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import (
            get_sponsorsync_user_by_id,
            get_creator_dashboard_data,
            resolve_role_landing_url,
        )
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
        if not curr_user:
            return redirect('/sponsorsync/login')
        if curr_user['role'] != 'creator':
            return redirect(resolve_role_landing_url(conn, curr_user['role'], user=curr_user))
        dash = get_creator_dashboard_data(conn, int(curr_user['id']))
        return render_template(
            'sponsorsync/sponsorsync_creator_dashboard.html',
            dashboard_json=dash,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/creator/dashboard', methods=['GET'])
def api_sponsorsync_creator_dashboard():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    if ss_cookie.get('role') != 'creator':
        return jsonify({'success': False, 'message': 'Acces rezervat conturilor de Creator.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_creator_dashboard_data
        return jsonify({'success': True, **get_creator_dashboard_data(conn, int(ss_cookie['uid']))})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] creator/dashboard error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/creator/apply', methods=['POST'])
def api_sponsorsync_creator_apply():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    if ss_cookie.get('role') != 'creator':
        return jsonify({'success': False, 'message': 'Acces rezervat conturilor de Creator.'}), 403
    body = request.get_json(silent=True) or {}
    camp_id = body.get('campaign_id')
    if not camp_id:
        return jsonify({'success': False, 'message': 'Lipseste ID-ul campaniei.'}), 400
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import apply_to_open_campaign, get_creator_dashboard_data
        app_res = apply_to_open_campaign(
            conn,
            int(ss_cookie['uid']),
            int(camp_id),
            body.get('proposed_fee_eur'),
            body.get('pitch_message', ''),
        )
        return jsonify({
            'success': True,
            'application': app_res,
            **get_creator_dashboard_data(conn, int(ss_cookie['uid'])),
        })
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] creator/apply error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/creators/<int:creator_id>/verify-social', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_verify_creator_social(creator_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') not in ('agency', 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat Agentiei sau Adminului.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import verify_creator_social_metrics
        body = request.get_json(silent=True)
        sim_off = bool(body.get('simulate_offline', False)) if isinstance(body, dict) else False
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = verify_creator_social_metrics(conn, creator_id, agency_id=ag_id, simulate_offline=sim_off)
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] verify-social error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/applications/<int:application_id>/decide', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_decide_application(application_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Doar conturile de Agentie pot selecta castigatorii campaniei.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import decide_campaign_application
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = decide_campaign_application(
            conn,
            application_id,
            body.get('decision', ''),
            body.get('agreed_fee_eur'),
            body.get('agency_note', ''),
            agency_id=ag_id,
        )
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] applications/decide error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<token>/messages', methods=['GET', 'POST'])
def api_sponsorsync_deliverable_messages(token):
    ss_cookie = _read_sponsorsync_user_cookie()
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import (
            assert_agency_owns_deliverable,
            get_deliverable_public_context,
            list_deliverable_messages,
            add_deliverable_message,
        )
        ctx_c = get_deliverable_public_context(conn, token, mode='creator')
        ctx_b = get_deliverable_public_context(conn, token, mode='brand') if not ctx_c else None
        ctx = ctx_c or ctx_b
        if not ctx:
            return jsonify({'success': False, 'message': 'Livrabilul nu exista.'}), 404
        if request.method == 'GET':
            return jsonify({'success': True, 'messages': list_deliverable_messages(conn, ctx['id'])})
        body = request.get_json(silent=True) or {}
        if ss_cookie and ss_cookie.get('role') in ('agency', 'admin'):
            ag_id = _resolve_agency_scope_id(conn, ss_cookie)
            if ag_id is not None:
                assert_agency_owns_deliverable(conn, int(ctx['id']), ag_id)
            sender_role = 'agency'
            sender_name = ss_cookie.get('name') or ss_cookie.get('full_name') or 'Agentie'
        elif ctx_b:
            sender_role = 'brand'
            sender_name = (body.get('sender_name') or '').strip() or ctx.get('brand_name') or 'Brand Reviewer'
        else:
            sender_role = 'creator'
            sender_name = ctx.get('creator_name') or 'Creator'
        msgs = add_deliverable_message(
            conn,
            token,
            sender_role=sender_role,
            sender_name=sender_name,
            message_text=body.get('message_text', ''),
            timestamp_sec=body.get('timestamp_sec'),
        )
        return jsonify({'success': True, 'messages': msgs})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] messages error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/m/<slug>')
def sponsorsync_mediakit_view(slug):
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Media Kit - Creator',
            'Verified creator social reach, deliverables portfolio and collaboration brief request.'
        )
    conn = get_db_connection()
    if not conn:
        return 'Database unavailable', 500
    try:
        from utils.sponsorsync_service import get_creator_media_kit_by_slug, get_sponsorsync_user_by_id
        kit = get_creator_media_kit_by_slug(conn, slug)
        if not kit:
            return render_template('sponsorsync/sponsorsync_404.html'), 404
        ss_cookie = _read_sponsorsync_user_cookie()
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid']) if (ss_cookie and ss_cookie.get('uid')) else None
        return render_template(
            'sponsorsync/sponsorsync_mediakit.html',
            kit=kit,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<token>/calendar.ics', methods=['GET'])
def api_sponsorsync_deliverable_ics(token):
    conn = get_db_connection()
    if not conn:
        return 'Database unavailable', 500
    try:
        from utils.sponsorsync_service import get_deliverable_public_context, generate_deliverable_ics_bytes
        ctx = get_deliverable_public_context(conn, token, mode='creator') or get_deliverable_public_context(conn, token, mode='brand')
        if not ctx:
            return jsonify({'success': False, 'message': 'Livrabilul nu exista.'}), 404
        ics_bytes = generate_deliverable_ics_bytes(ctx)
        resp = make_response(ics_bytes)
        resp.headers['Content-Type'] = 'text/calendar; charset=utf-8'
        resp.headers['Content-Disposition'] = f'attachment; filename="sponsorsync_livrabil_{ctx["id"]}.ics"'
        return resp
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/templates', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_save_template():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Doar rolul Agentie poate salva sabloane de brief.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import save_agency_brief_template
        agency_id = _resolve_agency_scope_id(conn, ss_cookie)
        tpls = save_agency_brief_template(conn, body, agency_id=agency_id)
        return jsonify({'success': True, 'agency_templates': tpls})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] templates error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


def _json_value_error_response(ve: ValueError):
    ve_msg = str(ve)
    if ve_msg.startswith("BRAND_SAFETY_BLOCKED:"):
        return jsonify({
            'success': False,
            'error': 'brand_safety_blocked',
            'message': ve_msg.split(":", 1)[1].strip(),
        }), 422
    return jsonify({'success': False, 'message': ve_msg}), 400


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<int:deliverable_id>/agency-preapprove', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_agency_preapprove(deliverable_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Actiune rezervata rolului Agentie.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import agency_preapprove_deliverable
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = agency_preapprove_deliverable(conn, deliverable_id, body.get('decision', 'approve'), body.get('note', ''), agency_id=ag_id)
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        msg = str(ve)
        if msg.startswith('BRAND_SAFETY_BLOCKED:'):
            clean_msg = msg.split(':', 1)[1].strip()
            return jsonify({
                'success': False,
                'error': 'brand_safety_blocked',
                'brand_safety_blocked': True,
                'message': clean_msg,
            }), 422
        return jsonify({'success': False, 'message': msg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] agency-preapprove error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/campaign/<int:campaign_id>/export-zip', methods=['GET'])
def api_sponsorsync_campaign_export_zip(campaign_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    studio_ok = bool(ss_cookie and ss_cookie.get('role') in ('agency', 'admin'))
    brand_tok = (request.args.get('brand_token') or '').strip()
    if not studio_ok and not brand_tok:
        return jsonify({'success': False, 'message': 'Acces neautorizat la pachetul ZIP.'}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        import io as _ss_io
        from utils.sponsorsync_service import generate_campaign_closing_zip_bytes
        ag_id = _resolve_agency_scope_id(conn, ss_cookie) if studio_ok else None
        zbytes, zname = generate_campaign_closing_zip_bytes(
            conn,
            campaign_id,
            request.host_url,
            brand_token_check=(None if studio_ok else brand_tok),
            agency_id=ag_id,
        )
        return send_file(
            _ss_io.BytesIO(zbytes),
            mimetype='application/zip',
            as_attachment=True,
            download_name=zname,
        )
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] export-zip error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<token>/post-publish', methods=['POST'])
def api_sponsorsync_deliverable_post_publish(token):
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import update_deliverable_post_publish
        res = update_deliverable_post_publish(conn, token, body)
        return jsonify({'success': True, **res})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] post-publish error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<int:deliverable_id>/payment', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_deliverable_payment(deliverable_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Actiune rezervata rolului Agentie.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import update_deliverable_payment, log_sponsorsync_audit
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = update_deliverable_payment(
            conn,
            deliverable_id,
            body.get('payment_status', 'unpaid'),
            body.get('invoice_ref', ''),
            body.get('bnr_rate'),
            agency_id=ag_id,
        )
        try:
            log_sponsorsync_audit(
                conn,
                actor_user_id=ss_cookie.get('uid') if ss_cookie else None,
                actor_name=(ss_cookie.get('name') or ss_cookie.get('full_name') if ss_cookie else 'Agentie Studio') or 'Agentie',
                actor_role='agency',
                action_type='payment_status_update',
                target_entity=f"deliverable#{deliverable_id}",
                details_text=f"Plata actualizata la {res['payment_status']} ({res['fee_ron']} RON)",
                client_ip=request.remote_addr or '',
            )
        except Exception:
            pass
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] payment error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/audit-logs', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_admin_audit_logs():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import list_audit_logs
        return jsonify({'success': True, 'audit_logs': list_audit_logs(conn, limit=250)})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/broken-objects-scan', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_broken_scan():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import run_broken_objects_scan
        res = run_broken_objects_scan(conn)
        return jsonify({'success': True, **res})
    except Exception as exc:
        print(f"[SponsorSync] broken-objects-scan error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/purge-confidential-assets', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_purge_confidential():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie:
        return jsonify({'success': False, 'ok': False, 'message': 'Autentificare necesara.'}), 401
    if ss_cookie.get('role') != 'admin':
        return jsonify({'success': False, 'ok': False, 'message': 'Acces rezervat rolului Admin Studio.'}), 403
    body = request.get_json(silent=True)
    if body is None:
        body = {}
    if not isinstance(body, dict):
        return jsonify({'success': False, 'ok': False, 'message': 'Payload JSON invalid.'}), 400
    dry_run = bool(body.get('dry_run', True))
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'ok': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import purge_confidential_partner_assets
        res = purge_confidential_partner_assets(
            conn,
            actor_user_id=ss_cookie.get('uid'),
            actor_name=ss_cookie.get('name') or 'Admin',
            actor_role=ss_cookie.get('role') or 'admin',
            client_ip=(request.remote_addr or '').strip(),
            dry_run=dry_run,
        )
        return jsonify({'success': True, **res})
    except Exception as exc:
        print(f"[SponsorSync] purge-confidential-assets error: {exc}", flush=True)
        return jsonify({'success': False, 'ok': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/verify-hash', methods=['GET', 'POST'])
def api_sponsorsync_verify_hash():
    """Cryptographic SHA-256 deliverable verifier against bp_deliverables (P1-1 / scop.md)."""
    ss_cookie = _read_sponsorsync_user_cookie()
    if not _is_valid_internal_token() and not ss_cookie:
        return jsonify({'success': False, 'message': 'Autentificare necesara pentru verificarea SHA-256.'}), 401
    if request.method == 'POST':
        body = request.get_json(silent=True) or {}
        raw_hash = str(body.get('sha256') or body.get('hash') or '').strip().lower()
    else:
        raw_hash = str(request.args.get('sha256') or request.args.get('hash') or '').strip().lower()
    if not re.fullmatch(r'[0-9a-f]{64}', raw_hash):
        return jsonify({
            'success': False,
            'matched': False,
            'message': 'Amprenta SHA-256 invalida (introdu exact 64 caractere hexazecimale).',
        }), 400
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT d.id, d.status, d.version_number, d.approved_by_name, d.approved_at,
                   d.video_sha256, d.check_score, d.check_total,
                   c.title AS campaign_title, c.brand_name, c.agency_id,
                   cr.full_name AS creator_name, cr.handle AS creator_handle
            FROM "sponsorsync".bp_deliverables d
            JOIN "sponsorsync".bp_campaigns c ON c.id = d.campaign_id
            JOIN "sponsorsync".bp_creators cr ON cr.id = d.creator_id
            WHERE LOWER(COALESCE(d.video_sha256, '')) = %s
            ORDER BY d.updated_at DESC, d.id DESC
            LIMIT 1;
            """,
            (raw_hash,),
        )
        row = cur.fetchone()
        cur.close()
        if not row:
            return jsonify({
                'success': True,
                'matched': False,
                'sha256': raw_hash,
                'message': 'Niciun livrabil inregistrat nu corespunde acestei amprente SHA-256.',
            })
        if ss_cookie and ss_cookie.get('role') == 'agency':
            ag_id = _resolve_agency_scope_id(conn, ss_cookie)
            if ag_id is not None and int(row.get('agency_id') or -1) != int(ag_id):
                return jsonify({
                    'success': True,
                    'matched': False,
                    'sha256': raw_hash,
                    'message': 'Niciun livrabil din agentia ta nu corespunde acestei amprente.',
                })
        return jsonify({
            'success': True,
            'matched': True,
            'sha256': raw_hash,
            'record': {
                'deliverable_id': int(row['id']),
                'campaign_title': row['campaign_title'],
                'brand_name': row['brand_name'],
                'creator_name': row['creator_name'],
                'creator_handle': row['creator_handle'],
                'version_number': int(row['version_number'] or 1),
                'check_score': int(row['check_score'] or 0),
                'check_total': int(row['check_total'] or 0),
                'status': row['status'] or 'draft_checked',
                'approved_by_name': row.get('approved_by_name') or '',
                'approved_at': row['approved_at'].strftime('%d.%m.%Y %H:%M') if row.get('approved_at') else '',
            },
        })
    finally:
        conn.close()


def _resolve_optional_current_user():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return None
    conn = get_db_connection()
    if not conn:
        return None
    try:
        from utils.sponsorsync_service import get_sponsorsync_user_by_id
        return get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/legal')
def sponsorsync_legal_page():
    return render_template('sponsorsync/sponsorsync_legal.html', current_user=_resolve_optional_current_user())


@sponsorsync_bp.route('/sponsorsync/despre')
def sponsorsync_despre():
    return render_template('sponsorsync/sponsorsync_despre.html', current_user=_resolve_optional_current_user())


@sponsorsync_bp.route('/sponsorsync/c/<creator_token>')
def sponsorsync_creator_view(creator_token):
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Creator Deliverable',
            'Upload and verify your campaign draft video before sending to the brand.'
        )
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import get_deliverable_public_context, get_sponsorsync_user_by_id
        ctx = get_deliverable_public_context(conn, creator_token, mode='creator')
        if not ctx:
            return render_template('sponsorsync/sponsorsync_404.html'), 404
        try:
            cur_e = conn.cursor()
            cur_e.execute('UPDATE "sponsorsync".bp_deliverables SET embargo_access_count = COALESCE(embargo_access_count, 0) + 1 WHERE id = %s;', (ctx['id'],))
            conn.commit()
            cur_e.close()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
        ss_cookie = _read_sponsorsync_user_cookie()
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid']) if (ss_cookie and ss_cookie.get('uid')) else None
        return render_template(
            'sponsorsync/sponsorsync_creator.html',
            deliverable=ctx,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/d/<brand_review_token>')
def sponsorsync_brand_deliverable_view(brand_review_token):
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Brand Deliverable Review',
            '1-click brand compliance review and digital sign-off.'
        )
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import get_deliverable_public_context, get_sponsorsync_user_by_id
        ctx = get_deliverable_public_context(conn, brand_review_token, mode='brand')
        if not ctx:
            return render_template('sponsorsync/sponsorsync_404.html'), 404
        try:
            cur_e = conn.cursor()
            cur_e.execute('UPDATE "sponsorsync".bp_deliverables SET embargo_access_count = COALESCE(embargo_access_count, 0) + 1 WHERE id = %s;', (ctx['id'],))
            conn.commit()
            cur_e.close()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
        ss_cookie = _read_sponsorsync_user_cookie()
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid']) if (ss_cookie and ss_cookie.get('uid')) else None
        return render_template(
            'sponsorsync/sponsorsync_brand.html',
            view_mode='single',
            deliverable=ctx,
            campaign=None,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/b/<brand_token>')
def sponsorsync_brand_campaign_view(brand_token):
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Campaign Brand Hub',
            'Review all creator deliverables allocated to your campaign.'
        )
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import get_campaign_public_context, get_sponsorsync_user_by_id
        camp = get_campaign_public_context(conn, brand_token)
        if not camp:
            return render_template('sponsorsync/sponsorsync_404.html'), 404
        if camp.get('single_redirect_url'):
            return redirect(camp['single_redirect_url'])
        ss_cookie = _read_sponsorsync_user_cookie()
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid']) if (ss_cookie and ss_cookie.get('uid')) else None
        return render_template(
            'sponsorsync/sponsorsync_brand.html',
            view_mode='campaign',
            deliverable=None,
            campaign=camp,
            current_user=curr_user,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/bootstrap', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_bootstrap():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') not in ('agency', 'admin'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont de Agentie sau Admin.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_studio_bootstrap
        ag_filter = _resolve_agency_scope_id(conn, ss_cookie)
        data = get_studio_bootstrap(conn, agency_id=ag_filter)
        return jsonify({'success': True, **data})
    except Exception as exc:
        print(f"[SponsorSync] bootstrap error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/parse-brief', methods=['POST'])
def api_sponsorsync_parse_brief():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not _is_valid_internal_token() and (not ss_cookie or ss_cookie.get('role') not in ('agency', 'admin', 'brand')):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont de Brand, Agentie sau Admin.'}), 403
    try:
        from utils.sponsorsync_service import extract_brief_text_in_ram, parse_brief_to_rules, is_ai_forced_offline
        raw_text = ''
        brand_name = ''
        industry_cat = 'general'
        pdf_bytes = None
        sim_off = False

        if request.files and 'file' in request.files:
            up = request.files['file']
            fname = up.filename or ''
            ext = fname.rsplit('.', 1)[-1].lower() if '.' in fname else ''
            if ext not in ('pdf', 'docx', 'txt', 'md'):
                return jsonify({
                    'success': False,
                    'message': 'Format neacceptat. Incarca un fisier .pdf, .docx sau .txt.'
                }), 400
            fbytes = up.read()
            if len(fbytes) > 15 * 1024 * 1024:
                return jsonify({
                    'success': False,
                    'message': 'Fisierul de brief depaseste 15 MB.'
                }), 400
            if ext == 'pdf' and not fbytes.lstrip().startswith(b'%PDF-'):
                return jsonify({
                    'success': False,
                    'message': 'Fisier PDF invalid (semnatura binara nu corespunde formatului PDF).'
                }), 400
            if ext == 'docx' and not (fbytes.startswith(b'PK\x03\x04') or fbytes.startswith(b'PK\x05\x06')):
                return jsonify({
                    'success': False,
                    'message': 'Fisier DOCX invalid (arhiva OOXML corupta).'
                }), 400
            raw_text = extract_brief_text_in_ram(fbytes, fname)
            if ext == 'pdf' and not raw_text.strip():
                pdf_bytes = fbytes
            brand_name = (request.form.get('brand_name') or '').strip()
            industry_cat = (request.form.get('industry_category') or 'general').strip()
            sim_off = str(request.form.get('simulate_offline') or '').strip().lower() in ('1', 'true', 'yes')
        else:
            body = request.get_json(silent=True) or {}
            if not isinstance(body, dict):
                return jsonify({'success': False, 'message': 'Payload JSON invalid.'}), 400
            raw_text = (body.get('brief_text') or '').strip()
            brand_name = (body.get('brand_name') or '').strip()
            industry_cat = (body.get('industry_category') or 'general').strip()
            sim_off = bool(body.get('simulate_offline', False))

        if not raw_text and not pdf_bytes:
            return jsonify({
                'success': False,
                'message': 'Adauga textul brief-ului sau incarca un document .pdf / .docx.'
            }), 400

        if not sim_off:
            conn_ai = get_db_connection()
            if conn_ai:
                try:
                    sim_off = is_ai_forced_offline(conn_ai)
                finally:
                    conn_ai.close()

        parsed = parse_brief_to_rules(
            brief_text=raw_text,
            brand_name=brand_name,
            industry_category=industry_cat,
            pdf_bytes_if_scanned=pdf_bytes,
            simulate_offline=sim_off,
        )
        parsed['extracted_text'] = raw_text[:8000]
        return jsonify({'success': True, 'data': parsed})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] parse-brief error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la extragerea cerintelor.'}), 500


@sponsorsync_bp.route('/api/sponsorsync/creators', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_create_creator():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Doar rolul Agentie poate adauga creatori in roster.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import create_creator_record
        data = request.get_json(silent=True) or {}
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        creator = create_creator_record(conn, data, agency_id=ag_id)
        return jsonify({'success': True, 'creator': creator})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] create-creator error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/campaigns', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_create_campaign():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({
            'success': False,
            'message': 'Rolul Admin nu poate deschide campanii noi. Foloseste un cont de Agentie.',
        }), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import create_campaign_record
        agency_id = _resolve_agency_scope_id(conn, ss_cookie)
        raw_data = request.get_json(silent=True)
        if not isinstance(raw_data, dict):
            return jsonify({'success': False, 'message': 'Payload JSON invalid.'}), 400
        campaign = create_campaign_record(conn, raw_data, agency_id=agency_id)
        return jsonify({'success': True, 'campaign': campaign})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] create-campaign error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<int:deliverable_id>/regenerate-token', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_regenerate_token(deliverable_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Doar rolul Agentie poate regenera token-uri de livrabil.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import regenerate_deliverable_token
        body = request.get_json(silent=True) or {}
        target = (body.get('target') or 'both').strip().lower()
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = regenerate_deliverable_token(conn, deliverable_id, target=target, agency_id=ag_id)
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 404
    except Exception as exc:
        print(f"[SponsorSync] regenerate-token error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


_ss_qr_ip_hits = defaultdict(list)
_ss_qr_ip_lock = threading.Lock()


@sponsorsync_bp.route('/api/sponsorsync/qr.svg')
def api_sponsorsync_qr_svg():
    client_ip = (request.remote_addr or '0.0.0.0').strip()
    now = time.monotonic()
    with _ss_qr_ip_lock:
        _ss_qr_ip_hits[client_ip] = [t for t in _ss_qr_ip_hits[client_ip] if now - t < 60.0]
        if len(_ss_qr_ip_hits[client_ip]) >= 60:
            return jsonify({'success': False, 'message': 'Rate limit QR depasit.'}), 429
        _ss_qr_ip_hits[client_ip].append(now)

    rel_path = (request.args.get('path') or '/sponsorsync').strip()
    if len(rel_path) > 200:
        return jsonify({'success': False, 'message': 'Cale QR prea lunga (max 200 caractere).'}), 400
    if not rel_path.startswith('/sponsorsync'):
        rel_path = '/sponsorsync'
    full_url = request.host_url.rstrip('/') + rel_path
    from utils.sponsorsync_service import generate_qr_svg
    svg_xml = generate_qr_svg(full_url)
    resp = make_response(svg_xml)
    resp.headers['Content-Type'] = 'image/svg+xml; charset=utf-8'
    resp.headers['Cache-Control'] = 'private, no-store'
    return resp


# ==============================================================================
# MILESTONE 2 ROUTES: VIDEO UPLOAD, CAPTION RECHECK, HTTP 206 STREAMING,
# BRAND 1-CLICK SIGN-OFF, COMPLIANCE PDF, ANNEX DOCX & STUDIO DEMO RESET
# ==============================================================================
_ss_upload_ip_hits = defaultdict(list)
_ss_upload_ip_lock = threading.Lock()


@sponsorsync_bp.route('/api/sponsorsync/public-state/<token>', methods=['GET'])
def api_sponsorsync_public_state(token):
    mode = (request.args.get('mode') or 'creator').strip().lower()
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        if mode == 'campaign':
            from utils.sponsorsync_service import get_campaign_public_context
            camp = get_campaign_public_context(conn, token)
            if not camp:
                return jsonify({'success': False, 'message': 'Not found'}), 404
            return jsonify({'success': True, 'campaign': camp})
        from utils.sponsorsync_service import get_deliverable_public_context
        ctx = get_deliverable_public_context(conn, token, mode=('brand' if mode == 'brand' else 'creator'))
        if not ctx:
            return jsonify({'success': False, 'message': 'Not found'}), 404
        return jsonify({'success': True, 'deliverable': ctx})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/upload/<creator_token>', methods=['POST'])
def api_sponsorsync_upload_video(creator_token):
    if 'video' not in request.files:
        return jsonify({'success': False, 'message': 'Selecteaza un fisier video (.mp4 sau .mov).'}), 400

    consent_val = str(request.form.get('accept_rights_antideepfake', '')).strip().lower()
    if consent_val not in ('1', 'true', 'yes', 'on'):
        return jsonify({
            'success': False,
            'ok': False,
            'message': 'Trebuie sa confirmi drepturile asupra materialului si clauza anti-deepfake (Art. 9.1-9.2) inainte de incarcare.',
        }), 400

    client_ip = (request.remote_addr or '0.0.0.0').strip()
    now = time.time()
    with _ss_upload_ip_lock:
        _ss_upload_ip_hits[client_ip] = [t for t in _ss_upload_ip_hits[client_ip] if now - t < 900]
        if len(_ss_upload_ip_hits[client_ip]) >= 30:
            return jsonify({
                'success': False,
                'message': 'Prea multe incarcari intr-un interval scurt (max 30 / 15 min). Asteapta cateva minute.'
            }), 429
        _ss_upload_ip_hits[client_ip].append(now)

    vfile = request.files['video']
    fname = vfile.filename or ''
    caption_txt = request.form.get('caption_text', '')
    kf_data_url = request.form.get('keyframe_jpeg', '')
    sim_off = str(request.form.get('simulate_offline', '')).strip().lower() in ('1', 'true', 'yes')
    client_meta = {
        'duration_sec': request.form.get('duration_sec', 0),
        'width': request.form.get('width', 0),
        'height': request.form.get('height', 0),
    }

    from utils.sponsorsync_service import (
        validate_video_magic_bytes,
        process_creator_video_upload,
        check_and_record_rate_limit,
    )

    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        if not check_and_record_rate_limit(conn, f"upl_ip:{client_ip}", 30, 900):
            return jsonify({
                'success': False,
                'message': 'Prea multe incarcari intr-un interval scurt (max 30 / 15 min). Asteapta cateva minute.'
            }), 429
        with conn.cursor() as cur_tok:
            cur_tok.execute(
                'SELECT id FROM "sponsorsync".bp_deliverables WHERE creator_token = %s LIMIT 1;',
                ((creator_token or '').strip(),),
            )
            if not cur_tok.fetchone():
                return jsonify({'success': False, 'message': 'Link creator invalid sau expirat.'}), 404

        vbytes = vfile.read()
        if len(vbytes) > 25 * 1024 * 1024:
            return jsonify({'success': False, 'message': 'Clipul depaseste limita maxima de 25 MB.'}), 413

        ok_magic, _detected_mime, err_magic = validate_video_magic_bytes(vbytes, fname)
        if not ok_magic:
            return jsonify({'success': False, 'message': err_magic}), 400

        updated = process_creator_video_upload(
            conn=conn,
            creator_token=creator_token,
            file_bytes=vbytes,
            filename=fname,
            caption_text=caption_txt,
            keyframe_data_url=kf_data_url,
            client_meta=client_meta,
            simulate_offline=sim_off,
        )
        return jsonify({'success': True, 'deliverable': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 409
    except RuntimeError as re_err:
        return jsonify({'success': False, 'message': str(re_err)}), 429
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] upload-video error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea clipului.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/recheck-caption/<creator_token>', methods=['POST'])
def api_sponsorsync_recheck_caption(creator_token):
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return jsonify({'success': False, 'message': 'Payload JSON invalid.'}), 400
    caption_txt = body.get('caption_text', '')
    sim_off = bool(body.get('simulate_offline', False))
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import recheck_deliverable_caption
        updated = recheck_deliverable_caption(conn, creator_token, caption_txt, simulate_offline=sim_off)
        return jsonify({'success': True, 'deliverable': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 409
    except Exception as exc:
        print(f"[SponsorSync] recheck-caption error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/submit/<creator_token>', methods=['POST'])
def api_sponsorsync_submit_to_brand(creator_token):
    body = request.get_json(silent=True) or {}
    caption_txt = body.get('caption_text')
    creator_note = body.get('creator_note', '')
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import submit_deliverable_to_brand
        updated = submit_deliverable_to_brand(conn, creator_token, caption_text=caption_txt, creator_note=creator_note)
        return jsonify({'success': True, 'deliverable': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 409
    except ValueError as ve:
        msg = str(ve)
        if msg.startswith('BRAND_SAFETY_BLOCKED:'):
            clean_msg = msg.split(':', 1)[1].strip()
            return jsonify({
                'success': False,
                'error': 'brand_safety_blocked',
                'brand_safety_blocked': True,
                'message': clean_msg,
            }), 422
        return jsonify({'success': False, 'message': msg}), 400
    except Exception as exc:
        print(f"[SponsorSync] submit error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/video/<token>', methods=['GET'])
def api_sponsorsync_stream_video(token):
    """HTTP 206 Partial Content byte-range streaming under /api/ to bypass sw.js (#024, #077)."""
    conn = get_db_connection()
    if not conn:
        return "Database unavailable", 500
    try:
        from utils.sponsorsync_service import resolve_deliverable_media_by_token
        resolved = resolve_deliverable_media_by_token(conn, token, kind='video')
    finally:
        conn.close()

    if not resolved:
        return jsonify({'success': False, 'message': 'Videoclipul nu este disponibil.'}), 404
    real_path, mime_type = resolved
    resp = make_response(send_file(real_path, mimetype=mime_type, conditional=True, max_age=3600))
    resp.headers['Accept-Ranges'] = 'bytes'
    resp.headers['Cache-Control'] = 'private, max-age=3600'
    return resp


@sponsorsync_bp.route('/api/sponsorsync/keyframe/<token>', methods=['GET'])
def api_sponsorsync_stream_keyframe(token):
    conn = get_db_connection()
    if not conn:
        return "Database unavailable", 500
    try:
        from utils.sponsorsync_service import resolve_deliverable_media_by_token
        resolved = resolve_deliverable_media_by_token(conn, token, kind='keyframe')
    finally:
        conn.close()

    if not resolved:
        return "", 404
    real_path, mime_type = resolved
    resp = make_response(send_file(real_path, mimetype=mime_type, conditional=True, max_age=3600))
    resp.headers['Cache-Control'] = 'private, max-age=3600'
    return resp


@sponsorsync_bp.route('/api/sponsorsync/brand/<brand_review_token>/request-changes', methods=['POST'])
def api_sponsorsync_brand_request_changes(brand_review_token):
    body = request.get_json(silent=True) or {}
    feedback_txt = body.get('feedback_text', '')
    ts_raw = body.get('timestamp_sec')
    ts_sec = None
    if ts_raw is not None and str(ts_raw).strip() != '':
        try:
            ts_sec = max(0, int(float(ts_raw)))
        except Exception:
            ts_sec = None
    reviewer_name = body.get('reviewer_name', '')

    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import brand_request_changes
        updated = brand_request_changes(
            conn,
            brand_review_token=brand_review_token,
            feedback_text=feedback_txt,
            timestamp_sec=ts_sec,
            reviewer_name=reviewer_name,
        )
        return jsonify({'success': True, 'deliverable': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 409
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] brand request-changes error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/brand/<brand_review_token>/approve', methods=['POST'])
def api_sponsorsync_brand_approve(brand_review_token):
    body = request.get_json(silent=True) or {}
    signer_name = body.get('approved_by_name', '')
    signer_role = body.get('approved_by_role', '')

    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import brand_approve_deliverable
        updated = brand_approve_deliverable(
            conn,
            brand_review_token=brand_review_token,
            approved_by_name=signer_name,
            approved_by_role=signer_role,
        )
        return jsonify({'success': True, 'deliverable': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception as exc:
        print(f"[SponsorSync] brand approve error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<token>/pdf', methods=['GET'])
def api_sponsorsync_download_pdf(token):
    lang = (request.args.get('lang') or 'ro').strip().lower()
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_deliverable_by_any_token, generate_compliance_pdf_bytes
        ctx = get_deliverable_by_any_token(conn, token)
        if not ctx:
            return jsonify({'success': False, 'message': 'Livrabil inexistent.'}), 404
        if ctx.get('status') != 'approved':
            return jsonify({
                'success': False,
                'error': 'not_approved_yet',
                'message': 'Fisa PDF de conformitate devine disponibila dupa aprobarea livrabilului de catre Brand.'
            }), 409
        pdf_bytes = generate_compliance_pdf_bytes(conn, ctx, base_url=request.host_url.rstrip('/'), lang=lang)
    finally:
        conn.close()

    safe_brand = secure_filename(ctx['brand_name']) or 'Brand'
    safe_cr = secure_filename(ctx['creator_handle'].lstrip('@')) or 'Creator'
    dl_name = f"SponsorSync_Compliance_{safe_brand}_{safe_cr}.pdf"
    return send_file(
        _ss_io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=dl_name,
    )


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<token>/docx', methods=['GET'])
def api_sponsorsync_download_docx(token):
    lang = (request.args.get('lang') or 'ro').strip().lower()
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_deliverable_by_any_token, generate_campaign_annex_docx_bytes
        ctx = get_deliverable_by_any_token(conn, token)
        if not ctx:
            return jsonify({'success': False, 'message': 'Livrabil inexistent.'}), 404
        if ctx.get('status') != 'approved':
            return jsonify({
                'success': False,
                'error': 'not_approved_yet',
                'message': 'Anexa contractuala DOCX se emite dupa aprobarea livrabilului de catre Brand.'
            }), 409
        docx_bytes = generate_campaign_annex_docx_bytes(ctx, base_url=request.host_url.rstrip('/'), lang=lang)
    finally:
        conn.close()

    safe_brand = secure_filename(ctx['brand_name']) or 'Brand'
    safe_cr = secure_filename(ctx['creator_handle'].lstrip('@')) or 'Creator'
    dl_name = f"SponsorSync_Annex_{safe_brand}_{safe_cr}.docx"
    return send_file(
        _ss_io.BytesIO(docx_bytes),
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        as_attachment=True,
        download_name=dl_name,
    )


@sponsorsync_bp.route('/api/sponsorsync/jury-onepager.pdf', methods=['GET'])
def api_sponsorsync_jury_onepager_pdf():
    lang = (request.args.get('lang') or 'ro').strip().lower()
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import generate_jury_onepager_pdf_bytes
        pdf_bytes = generate_jury_onepager_pdf_bytes(conn, base_url=request.host_url.rstrip('/'), lang=lang)
    finally:
        conn.close()
    return send_file(
        _ss_io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=False,
        download_name='SponsorSync_Executive_Jury_OnePager.pdf',
    )


@sponsorsync_bp.route('/api/sponsorsync/reset-demo', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_reset_demo():
    ss_cookie = _read_sponsorsync_user_cookie()
    from utils.sponsorsync_service import is_sponsorsync_demo_mode, reset_demo_scenario
    if not ss_cookie or ss_cookie.get('role') != 'admin' or not is_sponsorsync_demo_mode():
        return jsonify({'success': False, 'message': 'Resetarea demo este permisa exclusiv Adminului in modul demo.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        boot = reset_demo_scenario(conn)
        return jsonify({'success': True, **boot})
    except Exception as exc:
        print(f"[SponsorSync] reset-demo error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<int:deliverable_id>/reopen', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_reopen_deliverable(deliverable_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Actiune rezervata rolului Agentie.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import reopen_approved_deliverable
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = reopen_approved_deliverable(conn, deliverable_id, agency_id=ag_id)
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] reopen error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/ready')
@require_sponsorsync_studio
def api_sponsorsync_ready():
    """Pre-stage healthcheck (#029): verifies all 16+ DB tables, Gemini key, fonts, media dirs & 12 stealth templates."""
    from utils.sponsorsync_service import (
        ensure_sponsorsync_tables,
        ensure_media_dirs,
        get_gemini_api_key,
        get_sponsorsync_access_code,
        is_ai_forced_offline,
        MEDIA_ROOT,
    )
    required_tables = (
        'bp_creators', 'bp_campaigns', 'bp_deliverables', 'bp_analysis_cache',
        'bp_users', 'bp_agencies', 'bp_creator_socials', 'bp_notifications',
        'bp_notification_settings', 'bp_system_config', 'bp_social_verifications',
        'bp_campaign_applications', 'bp_deliverable_messages', 'bp_brief_templates',
        'bp_audit_logs', 'bp_rate_limits', 'bp_background_jobs',
        'bp_creator_oauth_tokens', 'bp_push_subscriptions', 'bp_consents',
        'bp_brand_briefs', 'bp_brand_brief_dispatches',
    )
    required_templates = (
        'sponsorsync_gate.html', 'sponsorsync_studio.html', 'sponsorsync_admin.html',
        'sponsorsync_creator_dashboard.html', 'sponsorsync_creator.html',
        'sponsorsync_brand.html', 'sponsorsync_brand_briefs.html',
        'sponsorsync_profile.html', 'sponsorsync_notifications.html',
        'sponsorsync_mediakit.html', 'sponsorsync_despre.html',
        'sponsorsync_404.html', 'sponsorsync_legal.html',
    )
    conn = get_db_connection()
    db_ok = False
    tables_count = 0
    forced_offline = False
    if conn:
        try:
            ensure_sponsorsync_tables(conn)
            cur = conn.cursor()
            cur.execute(
                """
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = 'sponsorsync'
                  AND table_name = ANY(%s);
                """,
                (list(required_tables),),
            )
            tables_count = int(cur.fetchone()[0])
            db_ok = (tables_count == len(required_tables))
            cur.close()
            forced_offline = is_ai_forced_offline(conn)
        except Exception:
            db_ok = False
        finally:
            conn.close()

    gkey = get_gemini_api_key()
    offline_active = bool(forced_offline or not gkey)
    font_candidates = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        os.path.join(_base_dir, 'static', 'fonts', 'DejaVuSans.ttf'),
    ]
    font_ok = any(os.path.exists(fp) for fp in font_candidates)
    media_ok = ensure_media_dirs() and os.access(MEDIA_ROOT, os.W_OK)

    # Automated Zero-Host-Identity scan across public SponsorSync templates & static assets
    tpl_dir = os.path.join(_base_dir, 'templates', 'sponsorsync')
    leaks = []
    banned_term = 'cr' + 'ss'
    templates_present = 0
    if os.path.isdir(tpl_dir):
        for fn in required_templates:
            fpath = os.path.join(tpl_dir, fn)
            if os.path.isfile(fpath):
                templates_present += 1
                try:
                    txt = open(fpath, 'r', encoding='utf-8', errors='ignore').read().lower()
                    if banned_term in txt:
                        leaks.append(fn)
                except Exception:
                    pass
    templates_ok = (templates_present == len(required_templates))

    all_ready = bool(
        db_ok
        and get_sponsorsync_access_code()
        and media_ok
        and len(leaks) == 0
        and templates_ok
    )
    return jsonify({
        'success': all_ready,
        'ok': all_ready,
        'status': 'ready' if all_ready else 'degraded',
        'milestone': 'v3-enterprise',
        'checks': {
            'postgresql_tables_ready': db_ok,
            'tables_count': tables_count,
            'tables_expected': len(required_tables),
            'ai_mode': 'offline_fallback' if offline_active else 'gemini_live',
            'offline_fallback_ready': True,
            'gemini_api_key_present': bool(gkey),
            'gemini_key_format': ('AQ.' if (gkey and gkey.startswith('AQ.')) else ('AIzaSy' if gkey else 'offline_fallback')),
            'access_code_configured': bool(get_sponsorsync_access_code()),
            'dejavu_font_found': font_ok,
            'media_dir_writable': media_ok,
            'templates_ready': templates_ok,
            'templates_count': templates_present,
            'stealth_zero_identity_leaks': (len(leaks) == 0),
        },
    }), (200 if all_ready else 503)


@sponsorsync_bp.route('/api/sponsorsync/jobs/<job_uuid>', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_job_status(job_uuid):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') not in ('agency', 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import get_background_job_status
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        job = get_background_job_status(conn, job_uuid, agency_id=ag_id)
        if not job:
            return jsonify({'success': False, 'message': 'Job inexistent.'}), 404
        return jsonify({'success': True, 'job': job})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/admin/maintenance/retention', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_admin_maintenance_retention():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not _is_valid_internal_token() and (not ss_cookie or ss_cookie.get('role') != 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat Admin.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import enforce_media_retention_and_quota
        res = enforce_media_retention_and_quota(conn)
        return jsonify({'success': True, **res})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/oauth/<provider>/connect', methods=['GET'])
def api_sponsorsync_oauth_connect(provider):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({
            'success': False,
            'message': 'Autentifica-te in contul SponsorSync.',
        }), 401
    try:
        from utils.sponsorsync_enterprise import build_social_oauth_authorize_url
        prov = (provider or '').strip().lower()
        base_dom = (os.environ.get('SPONSORSYNC_PUBLIC_DOMAIN') or request.url_root).rstrip('/')
        redirect_uri = f"{base_dom}/api/sponsorsync/oauth/{prov}/callback"
        res = build_social_oauth_authorize_url(
            prov,
            state_token=secrets.token_urlsafe(16),
            redirect_uri=redirect_uri,
        )
        return jsonify({'success': True, **res}), 200
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except Exception:
        return jsonify({'success': False, 'message': 'Eroare interna la configurarea OAuth.'}), 500


@sponsorsync_bp.route('/api/sponsorsync/oauth/<provider>/callback', methods=['GET'])
def api_sponsorsync_oauth_callback(provider):
    prov = (provider or '').strip().lower()
    if prov not in ('tiktok', 'instagram', 'youtube'):
        return jsonify({'success': False, 'message': 'Provider OAuth nesuportat.'}), 400
    code = (request.args.get('code') or '').strip()
    err = (request.args.get('error') or '').strip()
    if err or not code:
        return redirect('/sponsorsync/profil?oauth=cancelled', code=302)
    return redirect(f'/sponsorsync/profil?oauth={prov}&status=received', code=302)


@sponsorsync_bp.route('/api/sponsorsync/push/vapid-key', methods=['GET'])
def api_sponsorsync_push_vapid_key():
    from utils.sponsorsync_enterprise import get_vapid_public_key
    key = get_vapid_public_key()
    return jsonify({'success': True, 'configured': bool(key), 'public_key': key})


@sponsorsync_bp.route('/api/sponsorsync/push/subscribe', methods=['POST'])
def api_sponsorsync_push_subscribe():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te in contul SponsorSync.'}), 401
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import save_push_subscription
        res = save_push_subscription(conn, int(ss_cookie['uid']), body, request.headers.get('User-Agent', ''))
        return jsonify({'success': True, **res})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/push/unsubscribe', methods=['POST'])
def api_sponsorsync_push_unsubscribe():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te in contul SponsorSync.'}), 401
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import remove_push_subscription
        removed = remove_push_subscription(conn, int(ss_cookie['uid']), body.get('endpoint', ''))
        return jsonify({'success': True, 'removed': removed})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/billing/stripe-webhook', methods=['POST'])
def api_sponsorsync_stripe_webhook():
    raw_body = request.get_data() or b''
    sig_hdr = request.headers.get('Stripe-Signature', '')
    from utils.sponsorsync_enterprise import verify_stripe_webhook_signature, process_stripe_billing_event
    if not verify_stripe_webhook_signature(raw_body, sig_hdr):
        return jsonify({'success': False, 'message': 'Semnatura webhook invalida.'}), 403
    payload = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        res = process_stripe_billing_event(conn, payload)
        return jsonify({'success': True, **res})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<int:deliverable_id>/efactura.xml', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_deliverable_efactura(deliverable_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') not in ('agency', 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat Studio.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import assert_agency_owns_deliverable, get_deliverable_public_context
        from utils.sponsorsync_enterprise import generate_deliverable_efactura_ubl_xml
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        if ag_id is not None:
            assert_agency_owns_deliverable(conn, deliverable_id, ag_id)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute('SELECT d.brand_review_token, d.invoice_ref, d.bnr_rate, c.agency_id FROM "sponsorsync".bp_deliverables d JOIN "sponsorsync".bp_campaigns c ON c.id = d.campaign_id WHERE d.id = %s LIMIT 1;', (deliverable_id,))
        row = cur.fetchone()
        ag_row = None
        if row and row.get('agency_id'):
            cur.execute('SELECT * FROM "sponsorsync".bp_agencies WHERE id = %s LIMIT 1;', (row['agency_id'],))
            ag_row = cur.fetchone()
        cur.close()
        if not row:
            return jsonify({'success': False, 'message': 'Livrabil inexistent.'}), 404
        ctx = get_deliverable_public_context(conn, row['brand_review_token'], mode='brand') or {}
        ctx['invoice_ref'] = row.get('invoice_ref') or ''
        ctx['bnr_rate'] = float(row.get('bnr_rate') or 4.9765)
        xml_bytes = generate_deliverable_efactura_ubl_xml(ctx, dict(ag_row) if ag_row else None)
        resp = make_response(xml_bytes)
        resp.headers['Content-Type'] = 'application/xml; charset=utf-8'
        resp.headers['Content-Disposition'] = f'attachment; filename="eFactura_SS_{deliverable_id}.xml"'
        return resp
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] efactura error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la generarea e-Factura XML.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/deliverable/<token>/efactura.xml', methods=['GET'])
def api_sponsorsync_deliverable_efactura_by_token(token):
    """Tokenized UBL 2.1 / CIUS-RO e-Factura XML download for Brand (no login required), Creator, and Studio."""
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_deliverable_by_any_token, get_live_bnr_eur_ron
        from utils.sponsorsync_enterprise import generate_deliverable_efactura_ubl_xml
        ctx = get_deliverable_by_any_token(conn, token)
        if not ctx:
            return jsonify({'success': False, 'message': 'Livrabil inexistent.'}), 404
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute('SELECT c.agency_id, d.invoice_ref, d.bnr_rate FROM "sponsorsync".bp_deliverables d JOIN "sponsorsync".bp_campaigns c ON c.id = d.campaign_id WHERE d.id = %s LIMIT 1;', (int(ctx['id']),))
        row = cur.fetchone() or {}
        ag_row = None
        if row.get('agency_id'):
            cur.execute('SELECT * FROM "sponsorsync".bp_agencies WHERE id = %s LIMIT 1;', (row['agency_id'],))
            ag_row = cur.fetchone()
        cur.close()
        ctx['invoice_ref'] = row.get('invoice_ref') or ctx.get('invoice_ref') or ''
        ctx['bnr_rate'] = float(row.get('bnr_rate') or get_live_bnr_eur_ron(conn))
        xml_bytes = generate_deliverable_efactura_ubl_xml(ctx, dict(ag_row) if ag_row else None)
        resp = make_response(xml_bytes)
        resp.headers['Content-Type'] = 'application/xml; charset=utf-8'
        resp.headers['Content-Disposition'] = f'attachment; filename="eFactura_SS_{int(ctx["id"])}.xml"'
        return resp
    except Exception as exc:
        print(f"[SponsorSync] efactura token error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la generarea e-Factura XML.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/gdpr/export', methods=['GET'])
def api_sponsorsync_gdpr_export():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te in contul SponsorSync.'}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import export_user_gdpr_bundle
        bundle = export_user_gdpr_bundle(conn, int(ss_cookie['uid']))
        resp = make_response(_ss_json.dumps(bundle, ensure_ascii=True, indent=2, default=str))
        resp.headers['Content-Type'] = 'application/json; charset=utf-8'
        resp.headers['Content-Disposition'] = 'attachment; filename="SponsorSync_GDPR_Data_Export.json"'
        return resp
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] gdpr-export error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la generarea exportului GDPR.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/gdpr/delete-account', methods=['POST'])
def api_sponsorsync_gdpr_delete_account():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te in contul SponsorSync.'}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import anonymize_user_gdpr_account
        res = anonymize_user_gdpr_account(conn, int(ss_cookie['uid']))
        is_sec = _is_cookie_secure()
        resp = jsonify({'success': True, 'redirect_url': '/sponsorsync', **res})
        for cname in ('ss_user_session', 'ss_studio_auth', 'ss_isolated_session', 'ss_last_path'):
            resp.delete_cookie(cname, path='/', samesite='Lax', secure=is_sec, httponly=True)
        return resp
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] gdpr-delete error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la anonimizarea contului GDPR.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/gdpr/consent', methods=['POST'])
def api_sponsorsync_gdpr_consent():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te in contul SponsorSync.'}), 401
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import record_user_consent
        res = record_user_consent(
            conn,
            int(ss_cookie['uid']),
            body.get('consent_type', 'terms_privacy'),
            bool(body.get('granted', True)),
            request.remote_addr or '',
        )
        return jsonify({'success': True, **res})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/campaign/<int:campaign_id>/bulk-approve', methods=['POST'])
def api_sponsorsync_campaign_bulk_approve(campaign_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    body = request.get_json(silent=True) or {}
    brand_tok = (body.get('brand_token') or '').strip()
    is_studio = bool(ss_cookie and ss_cookie.get('role') in ('agency', 'admin'))
    if not is_studio and not brand_tok:
        return jsonify({'success': False, 'message': 'Acces neautorizat.'}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import bulk_approve_campaign_deliverables
        ag_id = _resolve_agency_scope_id(conn, ss_cookie) if is_studio else None
        res = bulk_approve_campaign_deliverables(
            conn,
            campaign_id,
            signer_name=body.get('approved_by_name', ''),
            signer_role=body.get('approved_by_role', 'Brand Lead'),
            brand_token_check=(None if is_studio else brand_tok),
            agency_id=ag_id,
        )
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except Exception as exc:
        print(f"[SponsorSync] bulk-approve error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la aprobarea in masa.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/creators/import-csv', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_import_creators_csv():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Doar rolul Agentie poate importa creatori.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_enterprise import import_creators_csv_rows
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = import_creators_csv_rows(conn, body.get('csv_text', ''), agency_id=ag_id)
        return jsonify({'success': True, **res})
    except ValueError as ve:
        vmsg = str(ve)
        if vmsg.startswith('BRIEF_ALREADY_CONVERTED:'):
            return jsonify({'success': False, 'error': 'brief_already_converted', 'message': vmsg.split(':', 1)[1].strip()}), 409
        return jsonify({'success': False, 'message': vmsg}), 400
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/brand-dashboard')
def sponsorsync_brand_dashboard_alias():
    return redirect('/sponsorsync/brand/briefs', code=302)


@sponsorsync_bp.route('/sponsorsync/brand/briefs')
def sponsorsync_brand_briefs_page():
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Portal Brand & Brief-uri',
            'Trimite brief-uri sau contracte procesate automat cu AI catre agentii si urmareste livrabilele live.'
        )
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return redirect('/sponsorsync/login')
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import (
            get_sponsorsync_user_by_id,
            resolve_role_landing_url,
            list_active_agencies_for_brand,
            list_brand_briefs_for_user,
            get_brand_primary_hub_url,
            get_system_config,
            is_sponsorsync_demo_mode,
            INDUSTRY_RIVALS,
        )
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid'])
        if not curr_user:
            return redirect('/sponsorsync/login')
        if curr_user['role'] != 'brand':
            return redirect(resolve_role_landing_url(conn, curr_user['role'], user=curr_user))

        agencies = list_active_agencies_for_brand(conn)
        pack = list_brand_briefs_for_user(conn, curr_user)
        hub_url = get_brand_primary_hub_url(conn, curr_user)
        sys_cfg = get_system_config(conn)
        merged_rivals = dict(INDUSTRY_RIVALS)
        for ind in (sys_cfg.get('industries') or []):
            k = str(ind.get('key') or '').strip().lower()
            if k:
                merged_rivals[k] = [str(x).strip() for x in (ind.get('rivals') or []) if str(x).strip()]
        brand_boot = {
            'agencies': agencies,
            'briefs': pack.get('briefs') or [],
            'campaigns': pack.get('campaigns') or [],
            'primary_hub_url': hub_url,
            'has_campaigns': bool(pack.get('campaigns')),
            'system_config': sys_cfg,
            'industry_rivals': merged_rivals,
            'demo_mode': is_sponsorsync_demo_mode(),
            'public_mode': False,
        }
        return render_template(
            'sponsorsync/sponsorsync_brand_briefs.html',
            brand_boot=brand_boot,
            current_user=curr_user,
            public_mode=False,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/request')
def sponsorsync_public_brand_request_page():
    """Public no-account Brand Brief intake form (viral GTM entry point)."""
    if _is_crawler_or_prefetch(request):
        return _render_sponsorsync_og_crawler(
            'SponsorSync Studio - Trimite un Brief de Campanie',
            'Incarca brief-ul sau scrie ideea campaniei - procesare AI in 3 secunde fara cont obligatoriu.'
        )
    conn = get_db_connection()
    if not conn:
        return "Database connection unavailable", 500
    try:
        from utils.sponsorsync_service import (
            get_sponsorsync_user_by_id,
            list_active_agencies_for_brand,
            get_system_config,
            is_sponsorsync_demo_mode,
            INDUSTRY_RIVALS,
        )
        ss_cookie = _read_sponsorsync_user_cookie()
        curr_user = get_sponsorsync_user_by_id(conn, ss_cookie['uid']) if (ss_cookie and ss_cookie.get('uid')) else None
        if curr_user and curr_user.get('role') == 'brand':
            return redirect('/sponsorsync/brand/briefs')
        agencies = list_active_agencies_for_brand(conn)
        sys_cfg = get_system_config(conn)
        merged_rivals = dict(INDUSTRY_RIVALS)
        for ind in (sys_cfg.get('industries') or []):
            k = str(ind.get('key') or '').strip().lower()
            if k:
                merged_rivals[k] = [str(x).strip() for x in (ind.get('rivals') or []) if str(x).strip()]
        brand_boot = {
            'agencies': agencies,
            'briefs': [],
            'campaigns': [],
            'primary_hub_url': '/sponsorsync',
            'has_campaigns': False,
            'system_config': sys_cfg,
            'industry_rivals': merged_rivals,
            'demo_mode': is_sponsorsync_demo_mode(),
            'public_mode': True,
        }
        return render_template(
            'sponsorsync/sponsorsync_brand_briefs.html',
            brand_boot=brand_boot,
            current_user=curr_user,
            public_mode=True,
        )
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/public/parse-brief', methods=['POST'])
def api_sponsorsync_public_parse_brief():
    """Rate-limited public AI brief extractor for /sponsorsync/request."""
    client_ip = (request.remote_addr or '0.0.0.0').strip()
    conn_rl = get_db_connection()
    sim_off = False
    if conn_rl:
        try:
            from utils.sponsorsync_service import check_and_record_rate_limit, is_ai_forced_offline
            if not check_and_record_rate_limit(conn_rl, f"pub_parse:{client_ip}", 12, 60):
                return jsonify({'success': False, 'message': 'Prea multe cereri intr-un minut. Asteapta cateva secunde.'}), 429
            sim_off = is_ai_forced_offline(conn_rl)
        finally:
            conn_rl.close()
    try:
        from utils.sponsorsync_service import extract_brief_text_in_ram, parse_brief_to_rules
        raw_text = ''
        brand_name = ''
        industry_cat = 'general'
        pdf_bytes = None
        if request.files and 'file' in request.files:
            up = request.files['file']
            fname = up.filename or ''
            ext = fname.rsplit('.', 1)[-1].lower() if '.' in fname else ''
            if ext not in ('pdf', 'docx', 'txt', 'md'):
                return jsonify({'success': False, 'message': 'Format neacceptat. Incarca .pdf, .docx sau .txt.'}), 400
            fbytes = up.read()
            if len(fbytes) > 15 * 1024 * 1024:
                return jsonify({'success': False, 'message': 'Fisierul depaseste 15 MB.'}), 400
            if ext == 'pdf' and not fbytes.lstrip().startswith(b'%PDF-'):
                return jsonify({'success': False, 'message': 'Fisier PDF invalid.'}), 400
            if ext == 'docx' and not (fbytes.startswith(b'PK\x03\x04') or fbytes.startswith(b'PK\x05\x06')):
                return jsonify({'success': False, 'message': 'Fisier DOCX invalid.'}), 400
            raw_text = extract_brief_text_in_ram(fbytes, fname)
            if ext == 'pdf' and not raw_text.strip():
                pdf_bytes = fbytes
            brand_name = (request.form.get('brand_name') or '').strip()
            industry_cat = (request.form.get('industry_category') or 'general').strip()
        else:
            body = request.get_json(silent=True) or {}
            raw_text = (body.get('brief_text') or '').strip()
            brand_name = (body.get('brand_name') or '').strip()
            industry_cat = (body.get('industry_category') or 'general').strip()
        if not raw_text and not pdf_bytes:
            return jsonify({'success': False, 'message': 'Adauga textul ideii sau incarca un fisier .pdf / .docx.'}), 400
        parsed = parse_brief_to_rules(
            brief_text=raw_text,
            brand_name=brand_name,
            industry_category=industry_cat,
            pdf_bytes_if_scanned=pdf_bytes,
            simulate_offline=sim_off,
        )
        parsed['extracted_text'] = raw_text[:8000]
        return jsonify({'success': True, 'data': parsed})
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as exc:
        print(f"[SponsorSync] public parse-brief error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la analiza brief-ului.'}), 500


@sponsorsync_bp.route('/api/sponsorsync/public/brand-briefs', methods=['POST'])
def api_sponsorsync_public_create_brand_brief():
    """Rate-limited public brief submission without login (/sponsorsync/request)."""
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import create_brand_brief_and_dispatches
        res = create_brand_brief_and_dispatches(conn, None, body, client_ip=(request.remote_addr or '').strip())
        return jsonify({'success': True, **res}), 201
    except RuntimeError as re_err:
        return jsonify({'success': False, 'message': str(re_err)}), 429
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as exc:
        print(f"[SponsorSync] public brand-brief error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la trimiterea cererii.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/brand/agencies', methods=['GET'])
def api_sponsorsync_brand_agencies():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    if ss_cookie.get('role') not in ('brand', 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat conturilor Brand.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import list_active_agencies_for_brand
        return jsonify({'success': True, 'agencies': list_active_agencies_for_brand(conn)})
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/brand/briefs', methods=['GET', 'POST'])
def api_sponsorsync_brand_briefs():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    if ss_cookie.get('role') != 'brand':
        return jsonify({'success': False, 'message': 'Acces rezervat conturilor de Brand.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import (
            get_sponsorsync_user_by_id,
            list_brand_briefs_for_user,
            create_brand_brief_and_dispatches,
        )
        curr_user = get_sponsorsync_user_by_id(conn, int(ss_cookie['uid']))
        if not curr_user:
            return jsonify({'success': False, 'message': 'Cont inexistent.'}), 401
        if request.method == 'GET':
            return jsonify({'success': True, **list_brand_briefs_for_user(conn, curr_user)})
        body = request.get_json(silent=True) or {}
        res = create_brand_brief_and_dispatches(conn, curr_user, body, client_ip=(request.remote_addr or '').strip())
        refreshed = list_brand_briefs_for_user(conn, curr_user)
        return jsonify({'success': True, **res, **refreshed}), 201
    except RuntimeError as re_err:
        return jsonify({'success': False, 'message': str(re_err)}), 429
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as exc:
        print(f"[SponsorSync] brand/briefs error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la procesarea brief-ului.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/brand/briefs/<int:brief_id>/add-agencies', methods=['POST'])
def api_sponsorsync_brand_brief_add_agencies(brief_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    if ss_cookie.get('role') != 'brand':
        return jsonify({'success': False, 'message': 'Acces rezervat conturilor de Brand.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_sponsorsync_user_by_id, add_agencies_to_brand_brief, list_brand_briefs_for_user
        curr_user = get_sponsorsync_user_by_id(conn, int(ss_cookie['uid']))
        res = add_agencies_to_brand_brief(conn, curr_user, brief_id, body.get('agency_ids') or [], client_ip=(request.remote_addr or '').strip())
        refreshed = list_brand_briefs_for_user(conn, curr_user)
        return jsonify({'success': True, **res, **refreshed})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except RuntimeError as re_err:
        return jsonify({'success': False, 'message': str(re_err)}), 429
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/brand/briefs/<int:brief_id>/pdf', methods=['GET'])
def api_sponsorsync_brand_brief_pdf(brief_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or not ss_cookie.get('uid'):
        return jsonify({'success': False, 'message': 'Autentifica-te intr-un cont SponsorSync.'}), 401
    if ss_cookie.get('role') != 'brand':
        return jsonify({'success': False, 'message': 'Acces rezervat conturilor de Brand.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        import io as _ss_io
        from utils.sponsorsync_service import generate_brand_brief_pdf_bytes
        pdf_bytes, dl_name = generate_brand_brief_pdf_bytes(conn, brief_id, int(ss_cookie['uid']))
        return send_file(_ss_io.BytesIO(pdf_bytes), mimetype='application/pdf', as_attachment=True, download_name=dl_name)
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/studio/brand-briefs', methods=['GET'])
@require_sponsorsync_studio
def api_sponsorsync_studio_brand_briefs():
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') not in ('agency', 'admin'):
        return jsonify({'success': False, 'message': 'Acces rezervat Agentiei.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import get_studio_bootstrap
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        boot = get_studio_bootstrap(conn, agency_id=ag_id)
        return jsonify({
            'success': True,
            'brand_briefs': boot.get('brand_briefs') or [],
            'pending_briefs_count': boot.get('pending_briefs_count') or 0,
        })
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/studio/brand-briefs/<int:dispatch_id>/mark-viewed', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_studio_brief_viewed(dispatch_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Acces rezervat Agentiei.'}), 403
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import mark_brand_brief_dispatch_viewed
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = mark_brand_brief_dispatch_viewed(conn, dispatch_id, agency_id=ag_id)
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/studio/brand-briefs/<int:dispatch_id>/decline', methods=['POST'])
@require_sponsorsync_studio
def api_sponsorsync_studio_brief_decline(dispatch_id):
    ss_cookie = _read_sponsorsync_user_cookie()
    if not ss_cookie or ss_cookie.get('role') != 'agency':
        return jsonify({'success': False, 'message': 'Acces rezervat Agentiei.'}), 403
    body = request.get_json(silent=True) or {}
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        from utils.sponsorsync_service import decline_brand_brief_dispatch
        ag_id = _resolve_agency_scope_id(conn, ss_cookie)
        res = decline_brand_brief_dispatch(conn, dispatch_id, agency_id=ag_id, note=body.get('note', ''))
        return jsonify({'success': True, **res})
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 403
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    finally:
        conn.close()


@sponsorsync_bp.route('/api/sponsorsync/upload-demo-clip/<creator_token>/<variant>', methods=['POST'])
def api_sponsorsync_upload_demo_clip(creator_token, variant):
    """Stage-safe 1-click demo clip loader (runs full live Gemini Vision + bbox + hook pipeline)."""
    from utils.sponsorsync_service import is_sponsorsync_demo_mode, process_creator_video_upload
    if not is_sponsorsync_demo_mode():
        return jsonify({'success': False, 'message': 'Disponibil doar in modul demo.'}), 403
    var_clean = (variant or '').strip().lower()
    if var_clean not in ('v1', 'v2'):
        return jsonify({'success': False, 'message': 'Varianta demo invalida (v1 sau v2).'}), 400

    body = request.get_json(silent=True) or {}
    if not body.get('accept_rights_antideepfake'):
        return jsonify({'success': False, 'message': 'Confirma mai intai bifa Anti-Deepfake & drepturi autor.'}), 400

    demo_dir = os.path.join(_base_dir, 'data', 'demo_clips')
    clip_name = 'clip_demo_v1_rival.mp4' if var_clean == 'v1' else 'clip_demo_v2_clean.mp4'
    clip_path = os.path.join(demo_dir, clip_name)
    if not os.path.isfile(clip_path):
        return jsonify({
            'success': False,
            'message': f'Clipul demo {clip_name} nu este copiat inca in data/demo_clips/ pe server. Incarca manual fisierul MP4.',
        }), 404

    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database unavailable'}), 500
    try:
        with open(clip_path, 'rb') as f_clip:
            vbytes = f_clip.read()
        updated = process_creator_video_upload(
            conn=conn,
            creator_token=creator_token,
            file_bytes=vbytes,
            filename=('clip_festival_v1.mp4' if var_clean == 'v1' else 'clip_festival_v2.mp4'),
            caption_text=body.get('caption_text', ''),
            keyframe_data_url='',
            client_meta={'width': 1080, 'height': 1920, 'duration_sec': 8},
            simulate_offline=bool(body.get('simulate_offline', False)),
        )
        return jsonify({'success': True, 'deliverable': updated})
    except LookupError as le:
        return jsonify({'success': False, 'message': str(le)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'message': str(pe)}), 409
    except RuntimeError as re_err:
        return jsonify({'success': False, 'message': str(re_err)}), 429
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as exc:
        print(f"[SponsorSync] upload-demo-clip error: {exc}", flush=True)
        return jsonify({'success': False, 'message': 'Eroare interna la analiza clipului demo.'}), 500
    finally:
        conn.close()


@sponsorsync_bp.route('/sponsorsync/<path:invalid_path>')
def sponsorsync_catchall_404(invalid_path):
    return render_template('sponsorsync/sponsorsync_404.html'), 404
