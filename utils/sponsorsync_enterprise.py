"""SponsorSync Studio Enterprise Capabilities (Waves 2-4 Consolidation).

Strict 7-bit ASCII module covering:
- 019: Pluggable Object Storage (LocalDiskStorage / S3ObjectStorage) & async jobs
- 031: Commercial Email Sandbox toggle, OAuth 2.0 connectors & Web Push VAPID
- 032: SaaS plans/quotas, Stripe billing webhook, custom domains, e-Factura UBL 2.1,
       GDPR self-service (Art. 15 export & Art. 17 anonymization), bulk approvals & CSV import
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import logging
import os
import secrets
import time
import urllib.parse
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENV_PATH = os.path.join(BASE_DIR, ".env")

_BG_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ss-bg-job")

PLAN_LIMITS: Dict[str, Dict[str, int]] = {
    "starter": {"max_campaigns": 10, "max_storage_mb": 512},
    "pro": {"max_campaigns": 50, "max_storage_mb": 2048},
    "enterprise": {"max_campaigns": 500, "max_storage_mb": 25600},
}


def _read_env_setting(key: str, default: str = "") -> str:
    val = os.environ.get(key, "").strip().strip('"').strip("'")
    if val:
        return val
    if os.path.exists(_ENV_PATH):
        try:
            with open(_ENV_PATH, "r", encoding="utf-8", errors="ignore") as f:
                prefix = f"{key}="
                for line in f:
                    s = line.strip()
                    if s.startswith(prefix):
                        parsed = s.split("=", 1)[1].strip().strip('"').strip("'")
                        if parsed:
                            os.environ[key] = parsed
                        return parsed
        except Exception:
            pass
    return default


def is_email_sandbox_mode() -> bool:
    """Returns True when outgoing emails must stay locked to sandbox administrator."""
    raw = _read_env_setting("SPONSORSYNC_EMAIL_SANDBOX_MODE", "true").lower()
    return raw not in ("0", "false", "no", "off")


# ==============================================================================
# 019: STORAGE ABSTRACTION (LOCAL DISK / S3-R2 PRESIGNED) & ASYNC WORKER QUEUE
# ==============================================================================
class LocalDiskStorage:
    """Default local/VPS media storage rooted under BASE_DIR."""

    def __init__(self, root_dir: str):
        self.root_dir = os.path.abspath(root_dir)
        self.backend_name = "local_disk"

    def save_bytes(self, rel_key: str, data: bytes) -> str:
        safe_rel = rel_key.lstrip("/\\").replace("..", "")
        abs_path = os.path.abspath(os.path.join(self.root_dir, safe_rel))
        if os.path.commonpath([self.root_dir, abs_path]) != self.root_dir:
            raise ValueError("Cale media invalida.")
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, "wb") as f:
            f.write(data)
        return abs_path

    def delete_key(self, rel_key: str) -> None:
        if not rel_key:
            return
        abs_path = os.path.abspath(os.path.join(self.root_dir, rel_key.lstrip("/\\")))
        if os.path.commonpath([self.root_dir, abs_path]) == self.root_dir and os.path.isfile(abs_path):
            try:
                os.remove(abs_path)
            except Exception:
                pass

    def get_presigned_url(self, rel_key: str, expires_sec: int = 3600) -> Optional[str]:
        return None


class S3ObjectStorage(LocalDiskStorage):
    """Optional S3 / Cloudflare R2 backend when SPONSORSYNC_S3_BUCKET is configured."""

    def __init__(self, root_dir: str, bucket: str, endpoint_url: str = "", region: str = "auto"):
        super().__init__(root_dir)
        self.bucket = bucket
        self.endpoint_url = endpoint_url
        self.region = region
        self.backend_name = "s3_object_storage"

    def _client(self):
        import boto3  # type: ignore
        kwargs: Dict[str, Any] = {"region_name": self.region or "auto"}
        if self.endpoint_url:
            kwargs["endpoint_url"] = self.endpoint_url
        return boto3.client("s3", **kwargs)

    def save_bytes(self, rel_key: str, data: bytes) -> str:
        safe_key = rel_key.lstrip("/").replace("\\", "/")
        try:
            self._client().put_object(Bucket=self.bucket, Key=safe_key, Body=data)
            return f"s3://{self.bucket}/{safe_key}"
        except Exception as exc:
            logger.warning("S3 upload fallback to local disk (%s): %s", safe_key, exc)
            return super().save_bytes(rel_key, data)

    def get_presigned_url(self, rel_key: str, expires_sec: int = 3600) -> Optional[str]:
        safe_key = rel_key.lstrip("/").replace("\\", "/")
        try:
            return self._client().generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": safe_key},
                ExpiresIn=int(expires_sec),
            )
        except Exception:
            return None


def get_media_storage_backend() -> LocalDiskStorage:
    media_root = os.path.join(BASE_DIR, "data", "sponsorsync_media")
    bucket = _read_env_setting("SPONSORSYNC_S3_BUCKET", "")
    if bucket:
        try:
            import boto3  # noqa: F401
            return S3ObjectStorage(
                media_root,
                bucket=bucket,
                endpoint_url=_read_env_setting("SPONSORSYNC_S3_ENDPOINT", ""),
                region=_read_env_setting("SPONSORSYNC_S3_REGION", "auto"),
            )
        except ImportError:
            pass
    return LocalDiskStorage(media_root)


def enqueue_background_job(
    conn,
    conn_factory: Callable[[], Any],
    job_type: str,
    payload: Dict[str, Any],
    worker_fn: Callable[[Any, Dict[str, Any]], Dict[str, Any]],
    agency_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Queues an asynchronous background job backed by bp_background_jobs."""
    job_uuid = f"job_{uuid.uuid4().hex[:20]}"
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            INSERT INTO "sponsorsync".bp_background_jobs
            (job_uuid, job_type, status, agency_id, payload_json, created_at, updated_at)
            VALUES (%s, %s, 'queued', %s, %s::jsonb, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            RETURNING job_uuid, job_type, status, agency_id, created_at;
            """,
            (job_uuid, job_type[:64], agency_id, json.dumps(payload or {}, ensure_ascii=True)),
        )
        row = dict(cur.fetchone() or {})
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()

    def _run_job():
        bg_conn = conn_factory()
        if not bg_conn:
            return
        bg_cur = bg_conn.cursor()
        try:
            bg_cur.execute(
                'UPDATE "sponsorsync".bp_background_jobs SET status = \'running\', updated_at = CURRENT_TIMESTAMP WHERE job_uuid = %s;',
                (job_uuid,),
            )
            bg_conn.commit()
            res = worker_fn(bg_conn, payload or {})
            bg_cur.execute(
                """
                UPDATE "sponsorsync".bp_background_jobs
                SET status = 'completed',
                    result_json = %s::jsonb,
                    updated_at = CURRENT_TIMESTAMP
                WHERE job_uuid = %s;
                """,
                (json.dumps(res or {}, ensure_ascii=True), job_uuid),
            )
            bg_conn.commit()
        except Exception as exc:
            try:
                bg_conn.rollback()
                bg_cur.execute(
                    """
                    UPDATE "sponsorsync".bp_background_jobs
                    SET status = 'failed',
                        error_text = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE job_uuid = %s;
                    """,
                    (str(exc)[:600], job_uuid),
                )
                bg_conn.commit()
            except Exception:
                pass
        finally:
            try:
                bg_cur.close()
            except Exception:
                pass
            bg_conn.close()

    _BG_EXECUTOR.submit(_run_job)
    return {
        "job_uuid": job_uuid,
        "job_type": job_type,
        "status": row.get("status") or "queued",
        "created_at": str(row.get("created_at") or ""),
    }


def get_background_job_status(conn, job_uuid: str, agency_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            'SELECT job_uuid, job_type, status, agency_id, result_json, error_text, created_at, updated_at FROM "sponsorsync".bp_background_jobs WHERE job_uuid = %s LIMIT 1;',
            ((job_uuid or "").strip(),),
        )
        row = cur.fetchone()
        if not row:
            return None
        if agency_id is not None and row.get("agency_id") is not None and int(row["agency_id"]) != int(agency_id):
            raise PermissionError("Acces neautorizat la acest job asincron.")
        res_raw = row.get("result_json")
        if isinstance(res_raw, str):
            try:
                res_raw = json.loads(res_raw or "{}")
            except Exception:
                res_raw = {}
        return {
            "job_uuid": row["job_uuid"],
            "job_type": row["job_type"],
            "status": row["status"],
            "result": res_raw if isinstance(res_raw, dict) else {},
            "error_text": row.get("error_text") or "",
            "created_at": str(row.get("created_at") or ""),
            "updated_at": str(row.get("updated_at") or ""),
        }
    finally:
        cur.close()


# ==============================================================================
# 031: OAUTH 2.0 SOCIAL CONNECTORS & WEB PUSH VAPID SUBSCRIPTIONS
# ==============================================================================
_OAUTH_PROVIDER_CONFIG: Dict[str, Dict[str, str]] = {
    "tiktok": {
        "auth_url": "https://www.tiktok.com/v2/auth/authorize/",
        "client_env": "TIKTOK_CLIENT_KEY",
        "scope": "user.info.basic,user.info.stats,video.list",
    },
    "instagram": {
        "auth_url": "https://www.facebook.com/v19.0/dialog/oauth",
        "client_env": "META_APP_ID",
        "scope": "instagram_basic,instagram_manage_insights",
    },
    "youtube": {
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "client_env": "GOOGLE_OAUTH_CLIENT_ID",
        "scope": "https://www.googleapis.com/auth/youtube.readonly",
    },
}


def build_social_oauth_authorize_url(provider: str, state_token: str, redirect_uri: str) -> Dict[str, Any]:
    prov = (provider or "").strip().lower()
    cfg = _OAUTH_PROVIDER_CONFIG.get(prov)
    if not cfg:
        raise ValueError("Provider OAuth nesuportat (foloseste tiktok, instagram sau youtube).")
    client_id = _read_env_setting(cfg["client_env"], "")
    if not client_id:
        return {
            "configured": False,
            "provider": prov,
            "authorize_url": None,
            "message": f"Conectorul OAuth2 {prov} asteapta configurarea cheii {cfg['client_env']} in .env.",
        }
    param_key = "client_key" if prov == "tiktok" else "client_id"
    qs = urllib.parse.urlencode({
        param_key: client_id,
        "response_type": "code",
        "scope": cfg["scope"],
        "redirect_uri": redirect_uri,
        "state": state_token,
    })
    return {
        "configured": True,
        "provider": prov,
        "authorize_url": f"{cfg['auth_url']}?{qs}",
    }


def store_creator_oauth_token(
    conn,
    creator_id: int,
    user_id: Optional[int],
    provider: str,
    external_account_id: str,
    access_token: str,
    refresh_token: str = "",
    scopes: str = "",
) -> Dict[str, Any]:
    """Plaintext OAuth token storage is intentionally disabled for security compliance (P0-4)."""
    raise NotImplementedError("Stocarea tokenurilor OAuth este dezactivata in aceasta versiune (foloseste verificarea oficiala din Profil).")


def get_vapid_public_key() -> str:
    return _read_env_setting("VAPID_PUBLIC_KEY", "")


def save_push_subscription(conn, user_id: int, sub_payload: Dict[str, Any], user_agent: str = "") -> Dict[str, Any]:
    endpoint = str(sub_payload.get("endpoint") or "").strip()
    keys = sub_payload.get("keys") if isinstance(sub_payload.get("keys"), dict) else {}
    p256dh = str(keys.get("p256dh") or "").strip()
    auth = str(keys.get("auth") or "").strip()
    if not endpoint.startswith("https://") or not p256dh or not auth:
        raise ValueError("Subscriptie Web Push invalida (necesita endpoint HTTPS, p256dh si auth).")
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            INSERT INTO "sponsorsync".bp_push_subscriptions
            (user_id, endpoint, p256dh, auth_secret, user_agent, is_active, created_at)
            VALUES (%s, %s, %s, %s, %s, TRUE, CURRENT_TIMESTAMP)
            ON CONFLICT (endpoint) DO UPDATE SET
                user_id = EXCLUDED.user_id,
                p256dh = EXCLUDED.p256dh,
                auth_secret = EXCLUDED.auth_secret,
                user_agent = EXCLUDED.user_agent,
                is_active = TRUE
            RETURNING id, user_id, endpoint;
            """,
            (int(user_id), endpoint[:1000], p256dh[:400], auth[:200], (user_agent or "")[:240]),
        )
        row = dict(cur.fetchone() or {})
        conn.commit()
        return {"id": int(row["id"]), "subscribed": True}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def remove_push_subscription(conn, user_id: int, endpoint: str) -> bool:
    cur = conn.cursor()
    try:
        cur.execute(
            'DELETE FROM "sponsorsync".bp_push_subscriptions WHERE user_id = %s AND endpoint = %s;',
            (int(user_id), (endpoint or "").strip()),
        )
        deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


# ==============================================================================
# 032: SAAS QUOTAS, STRIPE WEBHOOK, CUSTOM DOMAINS, E-FACTURA UBL, GDPR & BULK
# ==============================================================================
def check_agency_campaign_quota(conn, agency_id: Optional[int]) -> Dict[str, Any]:
    if agency_id is None or int(agency_id) <= 0:
        return {"allowed": True, "current_count": 0, "limit": 9999, "plan_tier": "enterprise"}
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            'SELECT COALESCE(plan_tier, \'pro\') AS plan_tier, COALESCE(max_campaigns, 50) AS max_campaigns, COALESCE(subscription_status, \'active\') AS sub_status FROM "sponsorsync".bp_agencies WHERE id = %s LIMIT 1;',
            (int(agency_id),),
        )
        ag = cur.fetchone()
        if not ag:
            return {"allowed": False, "current_count": 0, "limit": 0, "plan_tier": "none"}
        if str(ag.get("sub_status") or "active").lower() in ("canceled", "unpaid"):
            raise PermissionError("Abonamentul agentiei este suspendat. Actualizeaza planul in Consola.")
        limit_val = int(ag.get("max_campaigns") or PLAN_LIMITS.get(str(ag.get("plan_tier") or "pro"), {}).get("max_campaigns", 50))
        cur.execute(
            'SELECT COUNT(*) AS cnt FROM "sponsorsync".bp_campaigns WHERE agency_id = %s;',
            (int(agency_id),),
        )
        cnt = int((cur.fetchone() or {}).get("cnt") or 0)
        return {
            "allowed": cnt < limit_val,
            "current_count": cnt,
            "limit": limit_val,
            "plan_tier": str(ag.get("plan_tier") or "pro"),
        }
    finally:
        cur.close()


def verify_stripe_webhook_signature(raw_payload: bytes, sig_header: str) -> bool:
    """Verifies Stripe-Signature HMAC-SHA256 header without requiring stripe SDK."""
    secret = _read_env_setting("STRIPE_WEBHOOK_SECRET", "")
    if not secret or not sig_header:
        return False
    parts = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts.setdefault(k, []).append(v)
    ts_list = parts.get("t") or []
    v1_list = parts.get("v1") or []
    if not ts_list or not v1_list:
        return False
    ts_str = ts_list[0]
    try:
        if abs(time.time() - int(ts_str)) > 300:
            return False
    except ValueError:
        return False
    signed_payload = f"{ts_str}.".encode("utf-8") + (raw_payload or b"")
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, cand) for cand in v1_list)


def process_stripe_billing_event(conn, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    ev_type = str(event_dict.get("type") or "").strip()
    data_obj = ((event_dict.get("data") or {}).get("object") or {})
    meta = data_obj.get("metadata") if isinstance(data_obj.get("metadata"), dict) else {}
    cust_id = str(data_obj.get("customer") or "").strip()
    agency_id = meta.get("agency_id")
    plan_tier = str(meta.get("plan_tier") or "pro").lower()
    if plan_tier not in PLAN_LIMITS:
        plan_tier = "pro"
    sub_status = "active"
    if ev_type in ("customer.subscription.deleted", "invoice.payment_failed"):
        sub_status = "past_due" if "failed" in ev_type else "canceled"
    cur = conn.cursor()
    try:
        limits = PLAN_LIMITS[plan_tier]
        if agency_id and str(agency_id).isdigit():
            cur.execute(
                """
                UPDATE "sponsorsync".bp_agencies
                SET plan_tier = %s,
                    stripe_customer_id = COALESCE(NULLIF(%s, ''), stripe_customer_id),
                    subscription_status = %s,
                    max_campaigns = %s,
                    max_storage_mb = %s
                WHERE id = %s;
                """,
                (plan_tier, cust_id[:120], sub_status, limits["max_campaigns"], limits["max_storage_mb"], int(agency_id)),
            )
        elif cust_id:
            cur.execute(
                """
                UPDATE "sponsorsync".bp_agencies
                SET subscription_status = %s,
                    plan_tier = %s,
                    max_campaigns = %s,
                    max_storage_mb = %s
                WHERE stripe_customer_id = %s;
                """,
                (sub_status, plan_tier, limits["max_campaigns"], limits["max_storage_mb"], cust_id[:120]),
            )
        conn.commit()
        return {"handled": True, "event_type": ev_type, "subscription_status": sub_status}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


_CUSTOM_DOMAIN_CACHE: Dict[str, Any] = {"ts": 0.0, "domains": {}}


def get_registered_custom_domains(conn) -> Dict[str, int]:
    now = time.monotonic()
    if now - float(_CUSTOM_DOMAIN_CACHE["ts"]) < 60.0:
        return dict(_CUSTOM_DOMAIN_CACHE["domains"])
    cur = conn.cursor()
    try:
        cur.execute(
            'SELECT id, LOWER(custom_domain) FROM "sponsorsync".bp_agencies WHERE is_active = TRUE AND COALESCE(custom_domain, \'\') <> \'\';'
        )
        mapping: Dict[str, int] = {}
        for row in cur.fetchall():
            dom = str(row[1] or "").strip().lower()
            if dom:
                mapping[dom] = int(row[0])
                if not dom.startswith("www."):
                    mapping[f"www.{dom}"] = int(row[0])
        _CUSTOM_DOMAIN_CACHE["domains"] = mapping
        _CUSTOM_DOMAIN_CACHE["ts"] = now
        return dict(mapping)
    except Exception:
        return {}
    finally:
        cur.close()


def generate_deliverable_efactura_ubl_xml(deliverable_ctx: Dict[str, Any], agency_ctx: Optional[Dict[str, Any]] = None) -> bytes:
    """Generates RO ANAF CIUS-RO compatible UBL 2.1 Invoice XML with exact Decimal math and valid XSD sequence."""
    ag = agency_ctx or {}
    inv_id = (deliverable_ctx.get("invoice_ref") or f"SS-{int(deliverable_ctx.get('id') or 0):05d}").strip()
    now_dt = datetime.now()
    issue_date = now_dt.strftime("%Y-%m-%d")
    due_date = (now_dt + timedelta(days=15)).strftime("%Y-%m-%d")

    bnr_dec = Decimal(str(deliverable_ctx.get("bnr_rate") or "4.9765")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    fee_eur_dec = Decimal(str(deliverable_ctx.get("agreed_fee_eur") or "0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    fee_ron_dec = (fee_eur_dec * bnr_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    supplier_name = xml_escape(str(deliverable_ctx.get("creator_name") or "Creator Partner"))
    raw_sup_cui = str(deliverable_ctx.get("creator_cui") or "").strip()
    if not raw_sup_cui or raw_sup_cui.startswith("@"):
        sup_num = 49200000 + (int(deliverable_ctx.get("creator_id") or deliverable_ctx.get("id") or 1) % 99999)
        raw_sup_cui = f"RO{sup_num}"
    supplier_cui = xml_escape(raw_sup_cui)

    customer_name = xml_escape(str(ag.get("name") or deliverable_ctx.get("agency_name") or deliverable_ctx.get("brand_name") or "Partener Comercial"))
    raw_cust_cui = str(ag.get("cui") or "").strip()
    if not raw_cust_cui or raw_cust_cui.startswith("@"):
        raw_cust_cui = "RO48910200"
    customer_cui = xml_escape(raw_cust_cui)

    item_desc = xml_escape(
        f"Productie continut campanie {deliverable_ctx.get('campaign_title') or 'Parteneriat'} ({fee_eur_dec:.2f} EUR @ {bnr_dec:.4f})"
    )

    xml_str = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
    <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:efactura.mfinante.ro:CIUS-RO:1.0.1</cbc:CustomizationID>
    <cbc:ID>{xml_escape(inv_id)}</cbc:ID>
    <cbc:IssueDate>{issue_date}</cbc:IssueDate>
    <cbc:DueDate>{due_date}</cbc:DueDate>
    <cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
    <cbc:DocumentCurrencyCode>RON</cbc:DocumentCurrencyCode>
    <cac:AccountingSupplierParty>
        <cac:Party>
            <cac:PostalAddress>
                <cbc:StreetName>Str. Atelierului Nr. 10 (Demo)</cbc:StreetName>
                <cbc:CityName>SECTOR1</cbc:CityName>
                <cbc:CountrySubentity>RO-B</cbc:CountrySubentity>
                <cac:Country><cbc:IdentificationCode>RO</cbc:IdentificationCode></cac:Country>
            </cac:PostalAddress>
            <cac:PartyTaxScheme>
                <cbc:CompanyID>{supplier_cui}</cbc:CompanyID>
                <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>
            </cac:PartyTaxScheme>
            <cac:PartyLegalEntity>
                <cbc:RegistrationName>{supplier_name}</cbc:RegistrationName>
                <cbc:CompanyID>{supplier_cui}</cbc:CompanyID>
            </cac:PartyLegalEntity>
        </cac:Party>
    </cac:AccountingSupplierParty>
    <cac:AccountingCustomerParty>
        <cac:Party>
            <cac:PostalAddress>
                <cbc:StreetName>Bd. Aviatorilor Nr. 42 (Demo)</cbc:StreetName>
                <cbc:CityName>SECTOR1</cbc:CityName>
                <cbc:CountrySubentity>RO-B</cbc:CountrySubentity>
                <cac:Country><cbc:IdentificationCode>RO</cbc:IdentificationCode></cac:Country>
            </cac:PostalAddress>
            <cac:PartyTaxScheme>
                <cbc:CompanyID>{customer_cui}</cbc:CompanyID>
                <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>
            </cac:PartyTaxScheme>
            <cac:PartyLegalEntity>
                <cbc:RegistrationName>{customer_name}</cbc:RegistrationName>
                <cbc:CompanyID>{customer_cui}</cbc:CompanyID>
            </cac:PartyLegalEntity>
        </cac:Party>
    </cac:AccountingCustomerParty>
    <cac:TaxTotal>
        <cbc:TaxAmount currencyID="RON">0.00</cbc:TaxAmount>
        <cac:TaxSubtotal>
            <cbc:TaxableAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:TaxableAmount>
            <cbc:TaxAmount currencyID="RON">0.00</cbc:TaxAmount>
            <cac:TaxCategory>
                <cbc:ID>O</cbc:ID>
                <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>
            </cac:TaxCategory>
        </cac:TaxSubtotal>
    </cac:TaxTotal>
    <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:LineExtensionAmount>
        <cbc:TaxExclusiveAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:TaxExclusiveAmount>
        <cbc:TaxInclusiveAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:TaxInclusiveAmount>
        <cbc:PayableAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>
    <cac:InvoiceLine>
        <cbc:ID>1</cbc:ID>
        <cbc:InvoicedQuantity unitCode="H87">1</cbc:InvoicedQuantity>
        <cbc:LineExtensionAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:LineExtensionAmount>
        <cac:Item>
            <cbc:Name>{item_desc}</cbc:Name>
            <cac:ClassifiedTaxCategory>
                <cbc:ID>O</cbc:ID>
                <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>
            </cac:ClassifiedTaxCategory>
        </cac:Item>
        <cac:Price>
            <cbc:PriceAmount currencyID="RON">{fee_ron_dec:.2f}</cbc:PriceAmount>
        </cac:Price>
    </cac:InvoiceLine>
</Invoice>
"""
    return xml_str.encode("utf-8")


def record_user_consent(conn, user_id: int, consent_type: str, granted: bool = True, ip_addr: str = "") -> Dict[str, Any]:
    clean_type = (consent_type or "terms_privacy").strip()[:64]
    ip_masked = ".".join((ip_addr or "").split(".")[:2]) + ".*.*" if "." in (ip_addr or "") else ""
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            INSERT INTO "sponsorsync".bp_consents (user_id, consent_type, version_tag, granted, ip_masked)
            VALUES (%s, %s, 'v1.0', %s, %s)
            RETURNING id, user_id, consent_type, granted, created_at;
            """,
            (int(user_id), clean_type, bool(granted), ip_masked[:64]),
        )
        row = dict(cur.fetchone() or {})
        conn.commit()
        return {"id": int(row["id"]), "consent_type": row["consent_type"], "granted": bool(row["granted"])}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def export_user_gdpr_bundle(conn, user_id: int) -> Dict[str, Any]:
    """GDPR Art. 15 personal data portability export (zero secrets/hashes)."""
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(
            """
            SELECT id, email, full_name, role, role_label, agency_id, preferred_lang,
                   billing_address, shipping_address, phone, created_at, last_login_at
            FROM "sponsorsync".bp_users WHERE id = %s LIMIT 1;
            """,
            (int(user_id),),
        )
        user_row = cur.fetchone()
        if not user_row:
            raise LookupError("Cont inexistent.")
        cur.execute(
            'SELECT platform, handle, profile_url, declared_followers, verified_followers, verification_status FROM "sponsorsync".bp_creator_socials WHERE user_id = %s;',
            (int(user_id),),
        )
        socials = [dict(r) for r in cur.fetchall()]
        cur.execute(
            'SELECT consent_type, version_tag, granted, created_at FROM "sponsorsync".bp_consents WHERE user_id = %s ORDER BY created_at DESC;',
            (int(user_id),),
        )
        consents = [dict(r) for r in cur.fetchall()]
        cur.execute(
            'SELECT event_type, title, body, is_read, created_at FROM "sponsorsync".bp_notifications WHERE user_id = %s ORDER BY created_at DESC LIMIT 200;',
            (int(user_id),),
        )
        notifications = [dict(r) for r in cur.fetchall()]
        return {
            "exported_at": datetime.utcnow().isoformat() + "Z",
            "gdpr_article": "Art. 15 & Art. 20 GDPR Portability Export",
            "account": dict(user_row),
            "social_channels": socials,
            "consents": consents,
            "notifications": notifications,
        }
    finally:
        cur.close()


def anonymize_user_gdpr_account(conn, user_id: int) -> Dict[str, Any]:
    """GDPR Art. 17 right-to-erasure anonymization respecting Zero-Drop financial records."""
    anon_slug = f"deleted-{int(user_id)}-{secrets.token_hex(4)}"
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute('SELECT id, role FROM "sponsorsync".bp_users WHERE id = %s LIMIT 1;', (int(user_id),))
        row = cur.fetchone()
        if not row:
            raise LookupError("Cont inexistent.")
        if row.get("role") == "admin":
            raise PermissionError("Conturile de Administrator nu pot fi auto-sterse din interfata.")
        cur.execute(
            """
            UPDATE "sponsorsync".bp_users
            SET email = %s,
                full_name = 'Utilizator Anonimizat GDPR',
                billing_address = '',
                shipping_address = '',
                phone = '',
                profile_meta_json = '{}'::jsonb,
                is_active = FALSE,
                session_version = COALESCE(session_version, 1) + 1
            WHERE id = %s;
            """,
            (f"{anon_slug}@anonymized.invalid", int(user_id)),
        )
        cur.execute(
            'DELETE FROM "sponsorsync".bp_push_subscriptions WHERE user_id = %s;',
            (int(user_id),),
        )
        conn.commit()
        return {"anonymized": True, "user_id": int(user_id)}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def bulk_approve_campaign_deliverables(
    conn,
    campaign_id: int,
    signer_name: str,
    signer_role: str = "Brand Marketing Lead",
    brand_token_check: Optional[str] = None,
    agency_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Approves all pending deliverables eligible for brand sign-off in a campaign."""
    clean_signer = (signer_name or "").strip()
    if len(clean_signer) < 2:
        raise ValueError("Introdu numele semnatarului pentru aprobarea bulk.")
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute('SELECT id, brand_token, agency_id, brand_name FROM "sponsorsync".bp_campaigns WHERE id = %s LIMIT 1;', (int(campaign_id),))
        camp = cur.fetchone()
        if not camp:
            raise LookupError("Campania nu a fost gasita.")
        if agency_id is not None and int(camp.get("agency_id") or -1) != int(agency_id):
            raise PermissionError("Acces interzis la campania altei agentii.")
        if brand_token_check is not None and not hmac.compare_digest(str(camp.get("brand_token") or ""), brand_token_check.strip()):
            raise PermissionError("Token de brand invalid.")
        cur.execute(
            """
            UPDATE "sponsorsync".bp_deliverables
            SET status = 'approved',
                approved_by_name = %s,
                approved_by_role = %s,
                approved_at = CURRENT_TIMESTAMP,
                video_expires_at = CURRENT_TIMESTAMP + INTERVAL '72 hours',
                updated_at = CURRENT_TIMESTAMP
            WHERE campaign_id = %s
              AND status IN ('draft_checked', 'submitted_to_agency', 'submitted_to_brand', 'changes_requested')
            RETURNING id;
            """,
            (clean_signer[:120], (signer_role or "Brand Reviewer")[:120], int(campaign_id)),
        )
        approved_ids = [int(r["id"]) for r in cur.fetchall()]
        conn.commit()
        return {"campaign_id": int(campaign_id), "approved_count": len(approved_ids), "approved_ids": approved_ids}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def import_creators_csv_rows(conn, csv_text: str, agency_id: Optional[int]) -> Dict[str, Any]:
    """Imports multiple creators safely from CSV text (full_name,handle,platform,niche,avg_views,fee_eur)."""
    from utils.sponsorsync_service import create_creator_record

    raw = (csv_text or "").strip()
    if not raw:
        raise ValueError("Continutul CSV este gol.")
    reader = csv.DictReader(io.StringIO(raw))
    created: List[Dict[str, Any]] = []
    errors: List[str] = []
    for idx, row in enumerate(reader, start=2):
        if idx > 101:
            errors.append("Limita maxima 100 randuri per import CSV atinsa.")
            break
        try:
            rec = create_creator_record(
                conn,
                {
                    "full_name": row.get("full_name") or row.get("nume") or "",
                    "handle": row.get("handle") or "",
                    "platform": row.get("platform") or "TikTok",
                    "niche": row.get("niche") or "General",
                    "avg_views": int(float(row.get("avg_views") or 50000)),
                    "fee_eur": float(row.get("fee_eur") or 500),
                },
                agency_id=agency_id,
            )
            created.append(rec)
        except Exception as exc:
            errors.append(f"Rand {idx}: {exc}")
    return {"imported_count": len(created), "created": created, "errors": errors[:20]}
