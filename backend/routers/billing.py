import base64
import csv
import hashlib
import hmac
import html
import io
import json
import logging
import os
import secrets
import uuid
import zipfile
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session

import config
from database import get_db
from models import User, FinancialTransaction, AuditLog
from schemas import CheckoutIn, PromoValidateIn
from security import get_current_user

logger = logging.getLogger("vocalsense.billing")
router = APIRouter(tags=["Billing & Subscriptions"])

PLANS = [
    {
        "id": "free",
        "tier": "free",
        "name": "Free Singer (Trial)",
        "price": 0,
        "billing_cycle": "forever",
        "billing_period": "Gratis (3x Rekam & Simpan)",
        "duration_days": 0,
        "quota_seconds": 60,
        "daily_limit": 3,
        "total_takes_limit": 3,
        "recommended": False,
        "features": [
            "Digital Chromatic Tuner & Noise Gate",
            "Tes Rentang Vokal & Klasifikasi Fach",
            "Batas Kuota: Maksimal 3x Rekaman & Rapor",
            "Analisis DSP 5 Pilar & Deteksi Anomali",
            "Maksimal 60 Detik per Take Rekaman",
        ],
    },
    {
        "id": "pro_monthly",
        "tier": "pro",
        "name": "Pro Studio",
        "price": 79000,
        "billing_cycle": "monthly",
        "billing_period": "Per Bulan, Batal Kapan Saja",
        "duration_days": 30,
        "quota_seconds": 300,
        "daily_limit": 9999,
        "total_takes_limit": None,
        "recommended": True,
        "features": [
            "Rekaman & Simpan Rapor Tanpa Batas",
            "Durasi Rekam 300 Detik (5 Menit)",
            "Akses Penuh Kurikulum Latihan Gemini AI",
            "Konsultasi Interaktif Maestro AI Vokal",
            "Scrubbing Audio Real-time & Note Sync",
            "Ekspor Rapor PDF Resmi",
            "Pembayaran Instan DOKU (QRIS, VA, E-Wallet, Kartu)",
        ],
    },
    {
        "id": "pro_yearly",
        "tier": "pro",
        "name": "Pro Studio",
        "price": 711000,
        "monthly_equivalent": 59250,
        "billing_cycle": "yearly",
        "billing_period": "Per Tahun (Hemat 25%)",
        "duration_days": 365,
        "quota_seconds": 300,
        "daily_limit": 9999,
        "total_takes_limit": None,
        "recommended": True,
        "features": [
            "Rekaman & Simpan Rapor Tanpa Batas",
            "Durasi Rekam 300 Detik (5 Menit)",
            "Akses Penuh Kurikulum Latihan Gemini AI",
            "Konsultasi Interaktif Maestro AI Vokal",
            "Scrubbing Audio Real-time & Note Sync",
            "Ekspor Rapor PDF Resmi",
            "Pembayaran Instan DOKU (QRIS, VA, E-Wallet, Kartu)",
        ],
    },
    {
        "id": "premium_monthly",
        "tier": "premium",
        "name": "Conservatory Master",
        "price": 149000,
        "billing_cycle": "monthly",
        "billing_period": "Per Bulan (Institusi & Pelatih)",
        "duration_days": 30,
        "quota_seconds": 900,
        "daily_limit": 9999,
        "total_takes_limit": None,
        "recommended": False,
        "features": [
            "Semua Fitur Pro Studio",
            "Durasi Rekam 900 Detik (15 Menit)",
            "Ekspor MIDI Track & Analisis Mendalam",
            "Komparasi Audio A/B (DTW)",
            "Prioritas Pemrosesan AI Vocal Coach",
        ],
    },
    {
        "id": "premium_yearly",
        "tier": "premium",
        "name": "Conservatory Master",
        "price": 1341000,
        "monthly_equivalent": 111750,
        "billing_cycle": "yearly",
        "billing_period": "Per Tahun (Hemat 25%)",
        "duration_days": 365,
        "quota_seconds": 900,
        "daily_limit": 9999,
        "total_takes_limit": None,
        "recommended": False,
        "features": [
            "Semua Fitur Pro Studio",
            "Durasi Rekam 900 Detik (15 Menit)",
            "Ekspor MIDI Track & Analisis Mendalam",
            "Komparasi Audio A/B (DTW)",
            "Prioritas Pemrosesan AI Vocal Coach",
        ],
    },
]

PROMO_CODES = {
    "JUILLIARD2026": 0.20,
    "KONSERVATORI25": 0.25,
    "VOCALPRO10": 0.10,
}

# Mapping UI channel selection -> DOKU Checkout payment_method_types
_DOKU_BANK_VA_MAP = {
    "bca": "VIRTUAL_ACCOUNT_BCA",
    "mandiri": "VIRTUAL_ACCOUNT_BANK_MANDIRI",
    "bni": "VIRTUAL_ACCOUNT_BNI",
    "bri": "VIRTUAL_ACCOUNT_BRI",
    "permata": "VIRTUAL_ACCOUNT_BANK_PERMATA",
    "bsi": "VIRTUAL_ACCOUNT_BANK_SYARIAH_MANDIRI",
    "cimb": "VIRTUAL_ACCOUNT_BANK_CIMB",
    "danamon": "VIRTUAL_ACCOUNT_BANK_DANAMON",
}

_DOKU_ALL_METHODS = [
    "QRIS",
    "VIRTUAL_ACCOUNT_BCA",
    "VIRTUAL_ACCOUNT_BANK_MANDIRI",
    "VIRTUAL_ACCOUNT_BNI",
    "VIRTUAL_ACCOUNT_BRI",
    "VIRTUAL_ACCOUNT_BANK_PERMATA",
    "VIRTUAL_ACCOUNT_BANK_CIMB",
    "EMONEY_OVO",
    "EMONEY_SHOPEEPAY",
    "EMONEY_DANA",
    "EMONEY_LINKAJA",
    "CREDIT_CARD",
]


def _load_env_file_values() -> Dict[str, str]:
    vals: Dict[str, str] = {}
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for env_path in (
        os.path.join(backend_dir, "..", ".env"),
        os.path.join(backend_dir, ".env"),
    ):
        if os.path.exists(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            vals[k.strip()] = v.strip().strip('"').strip("'")
            except Exception:
                pass
    return vals


def _get_doku_credentials() -> tuple[str, str, bool]:
    client_id = (os.getenv("DOKU_CLIENT_ID") or config.DOKU_CLIENT_ID or "").strip()
    secret_key = (os.getenv("DOKU_SECRET_KEY") or config.DOKU_SECRET_KEY or "").strip()
    is_prod_env = os.getenv("DOKU_IS_PRODUCTION")

    if not client_id or not secret_key:
        env_vals = _load_env_file_values()
        client_id = client_id or env_vals.get("DOKU_CLIENT_ID", "").strip()
        secret_key = secret_key or env_vals.get("DOKU_SECRET_KEY", "").strip()
        if is_prod_env is None and "DOKU_IS_PRODUCTION" in env_vals:
            is_prod_env = env_vals["DOKU_IS_PRODUCTION"]

    if is_prod_env is not None:
        is_prod = is_prod_env.lower() in ("1", "true", "yes")
    else:
        is_prod = bool(config.DOKU_IS_PRODUCTION)
    return client_id, secret_key, is_prod


def _is_doku_configured(client_id: str, secret_key: str) -> bool:
    if not client_id or not secret_key:
        return False
    if "GANTI_DENGAN" in client_id or "GANTI_DENGAN" in secret_key:
        return False
    return True


def _doku_base_url(is_prod: bool) -> str:
    return "https://api.doku.com" if is_prod else "https://api-sandbox.doku.com"


def generate_doku_digest(raw_body: bytes) -> str:
    """Compute Base64(SHA256(raw_body)) per DOKU Jokul API spec."""
    return base64.b64encode(hashlib.sha256(raw_body).digest()).decode("ascii")


def generate_doku_signature(
    client_id: str,
    request_id: str,
    request_timestamp: str,
    request_target: str,
    secret_key: str,
    raw_body: Optional[bytes] = None,
) -> str:
    """
    Generate DOKU Jokul HMAC-SHA256 signature header value: 'HMACSHA256=<base64>'.
    POST/PUT requests include Digest; GET requests omit Digest.
    """
    components = [
        f"Client-Id:{client_id}",
        f"Request-Id:{request_id}",
        f"Request-Timestamp:{request_timestamp}",
        f"Request-Target:{request_target}",
    ]
    if raw_body is not None:
        components.append(f"Digest:{generate_doku_digest(raw_body)}")

    component_str = "\n".join(components)
    mac = hmac.new(
        secret_key.encode("utf-8"),
        component_str.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return "HMACSHA256=" + base64.b64encode(mac).decode("ascii")


def _resolve_doku_payment_methods(payment_method: str, bank_code: Optional[str]) -> Optional[List[str]]:
    lower = (payment_method or "").strip().lower()
    if "qris" in lower:
        return ["QRIS"]
    if "virtual" in lower or "va" in lower:
        bank_key = (bank_code or "bca").strip().lower()
        specific = _DOKU_BANK_VA_MAP.get(bank_key)
        return [specific] if specific else [
            "VIRTUAL_ACCOUNT_BCA",
            "VIRTUAL_ACCOUNT_BANK_MANDIRI",
            "VIRTUAL_ACCOUNT_BNI",
            "VIRTUAL_ACCOUNT_BRI",
            "VIRTUAL_ACCOUNT_BANK_PERMATA",
        ]
    if "kartu" in lower or "credit" in lower or "card" in lower:
        return ["CREDIT_CARD"]
    if "wallet" in lower or "ovo" in lower or "dana" in lower or "shopee" in lower or "gopay" in lower:
        return ["EMONEY_OVO", "EMONEY_SHOPEEPAY", "EMONEY_DANA", "EMONEY_LINKAJA"]
    return None  # Let DOKU Checkout show all enabled channels on the merchant account


def _get_plan(plan_id: str) -> Optional[Dict[str, Any]]:
    return next((p for p in PLANS if p["id"] == plan_id), None)


def _calculate_order_pricing(plan_id: str, promo_code: Optional[str] = None) -> Dict[str, Any]:
    plan = _get_plan(plan_id)
    if not plan or plan["price"] <= 0:
        raise HTTPException(status_code=400, detail="Paket langganan berbayar tidak valid.")

    subtotal = int(plan["price"])
    clean_promo = (promo_code or "").strip().upper() or None
    discount_pct = 0.0
    if clean_promo:
        if clean_promo not in PROMO_CODES:
            raise HTTPException(status_code=400, detail="Kode promo tidak ditemukan atau sudah tidak berlaku.")
        discount_pct = PROMO_CODES[clean_promo]

    discount_amount = round(subtotal * discount_pct)
    taxable = max(0, subtotal - discount_amount)
    tax_amount = round(taxable * 0.11)
    grand_total = taxable + tax_amount

    return {
        "plan": plan,
        "promo_code": clean_promo,
        "discount_pct": int(round(discount_pct * 100)),
        "subtotal_amount": subtotal,
        "discount_amount": discount_amount,
        "tax_amount": tax_amount,
        "grand_total": grand_total,
    }


def _call_doku_checkout(
    order_id: str,
    gross_amount: int,
    user: User,
    plan: Dict[str, Any],
    payment_method: str,
    bank_code: Optional[str],
    due_minutes: int = 60,
    public_base_override: Optional[str] = None,
) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Create a DOKU Checkout payment session via POST /checkout/v1/payment.
    Returns (token_id, payment_url, error_detail).
    """
    client_id, secret_key, is_prod = _get_doku_credentials()
    if not _is_doku_configured(client_id, secret_key):
        if is_prod:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="DOKU_NOT_CONFIGURED: Kredensial DOKU Production belum dikonfigurasi pada server.",
            )
        # Sandbox/local dev without DOKU keys configured yet
        return None, None, None

    target_path = "/checkout/v1/payment"
    url = f"{_doku_base_url(is_prod)}{target_path}"
    request_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    public_base = (
        public_base_override
        or os.getenv("APP_PUBLIC_URL")
        or config.APP_PUBLIC_URL
        or "http://localhost:5173"
    ).rstrip("/")
    payment_obj: Dict[str, Any] = {
        "payment_due_date": due_minutes,
    }
    method_types = _resolve_doku_payment_methods(payment_method, bank_code)
    if method_types:
        payment_obj["payment_method_types"] = method_types

    payload = {
        "order": {
            "amount": int(gross_amount),
            "invoice_number": order_id,
            "currency": "IDR",
            "callback_url": f"{public_base}/billing?order_id={order_id}",
            "callback_url_cancel": f"{public_base}/billing?order_id={order_id}&status=cancel",
            "language": "ID",
            "auto_redirect": True,
            "line_items": [
                {
                    "id": plan["id"],
                    "name": f"VocalSense {plan['name']}"[:64],
                    "quantity": 1,
                    "price": int(gross_amount),
                }
            ],
        },
        "payment": payment_obj,
        "customer": {
            "id": f"USR-{user.id:04d}",
            "name": (user.name or "VocalSense User")[:50],
            "email": user.email,
        },
    }

    def _send_checkout(body_dict: Dict[str, Any]) -> httpx.Response:
        req_id = str(uuid.uuid4())
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        raw = json.dumps(body_dict, separators=(",", ":")).encode("utf-8")
        sig = generate_doku_signature(
            client_id=client_id,
            request_id=req_id,
            request_timestamp=ts,
            request_target=target_path,
            secret_key=secret_key,
            raw_body=raw,
        )
        hdrs = {
            "Content-Type": "application/json",
            "Client-Id": client_id,
            "Request-Id": req_id,
            "Request-Timestamp": ts,
            "Signature": sig,
        }
        with httpx.Client(timeout=15.0) as client:
            return client.post(url, headers=hdrs, content=raw)

    try:
        resp = _send_checkout(payload)
        # If the user selected a channel not yet activated on this DOKU merchant account
        # (e.g. QRIS / BCA VA pending activation), automatically retry without channel filter
        # so DOKU Checkout displays all active payment channels on the account.
        if resp.status_code == 400 and "payment_method_types" in payload["payment"] and "INACTIVE" in resp.text.upper():
            logger.info("DOKU channel %s inactive on merchant account; retrying with all active channels.", method_types)
            payload["payment"].pop("payment_method_types", None)
            resp = _send_checkout(payload)

        if resp.status_code in (200, 201):
            data = resp.json()
            payment_res = (data.get("response") or {}).get("payment") or {}
            token_id = payment_res.get("token_id")
            payment_url = payment_res.get("url")
            if payment_url:
                return token_id, payment_url, None
            logger.error("DOKU checkout response missing payment.url: %s", data)
            return None, None, "Respons DOKU tidak menyertakan tautan pembayaran."
        logger.error("DOKU checkout HTTP %s: %s", resp.status_code, resp.text)
        return None, None, f"DOKU API mengembalikan status {resp.status_code}: {resp.text[:160]}"
    except Exception as exc:
        logger.error("DOKU checkout request error: %s", exc)
        return None, None, f"Gagal menghubungi server DOKU: {exc}"


def _query_doku_order_status(order_id: str) -> Optional[Dict[str, Any]]:
    """Query DOKU order status via GET /orders/v1/status/{invoice_number}."""
    client_id, secret_key, is_prod = _get_doku_credentials()
    if not _is_doku_configured(client_id, secret_key):
        return None

    target_path = f"/orders/v1/status/{order_id}"
    url = f"{_doku_base_url(is_prod)}{target_path}"
    request_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    signature = generate_doku_signature(
        client_id=client_id,
        request_id=request_id,
        request_timestamp=timestamp,
        request_target=target_path,
        secret_key=secret_key,
        raw_body=None,
    )
    headers = {
        "Accept": "application/json",
        "Client-Id": client_id,
        "Request-Id": request_id,
        "Request-Timestamp": timestamp,
        "Signature": signature,
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:
        logger.warning("DOKU status poll failed for %s: %s", order_id, exc)
    return None


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _apply_settlement(tx: FinancialTransaction, user: Optional[User], db: Session, reason: str):
    """Idempotent settlement handler: upgrades user tier once and logs audit trail."""
    if tx.status == "settled":
        return

    now_utc = datetime.now(timezone.utc)
    tx.status = "settled"
    if not tx.settlement_time:
        tx.settlement_time = now_utc

    plan = _get_plan(tx.plan_id)
    new_tier = plan["tier"] if plan else ("premium" if "premium" in tx.plan_id else "pro")
    days = plan["duration_days"] if plan and plan.get("duration_days") else (365 if "yearly" in tx.plan_id else 30)

    if user:
        # Extend from existing expiry if user renews early on same/higher tier
        base_dt = now_utc
        if user.tier_expires_at:
            existing_exp = _ensure_utc(user.tier_expires_at)
            if existing_exp and existing_exp > now_utc and (user.tier or "").lower() == new_tier:
                base_dt = existing_exp
        user.tier = new_tier
        user.tier_expires_at = base_dt + timedelta(days=days)
        db.add(AuditLog(
            actor_id=user.id,
            target_entity="transaction",
            target_id=tx.transaction_ref,
            action="SUBSCRIPTION_SETTLED",
            reason=reason,
        ))


def _serialize_transaction(tx: FinancialTransaction, user: Optional[User] = None) -> Dict[str, Any]:
    plan = _get_plan(tx.plan_id)
    total = int(round(tx.amount or 0))
    subtotal = int(round(tx.subtotal_amount)) if tx.subtotal_amount is not None else round(total / 1.11)
    discount = int(round(tx.discount_amount or 0))
    tax = int(round(tx.tax_amount)) if tx.tax_amount is not None else max(0, total - (subtotal - discount))
    _, _, is_prod = _get_doku_credentials()

    return {
        "id": tx.id,
        "order_id": tx.transaction_ref,
        "provider": "doku",
        "is_production": is_prod,
        "plan_id": tx.plan_id,
        "plan_name": plan["name"] if plan else tx.plan_id,
        "billing_cycle": plan["billing_cycle"] if plan else "monthly",
        "quota_seconds": plan["quota_seconds"] if plan else 300,
        "amount": total,
        "subtotal_amount": subtotal,
        "discount_amount": discount,
        "tax_amount": tax,
        "promo_code": tx.promo_code,
        "payment_method": tx.payment_method or "DOKU Checkout",
        "status": tx.status,
        "token_id": tx.snap_token,
        "payment_url": tx.payment_url,
        "expires_at": _ensure_utc(tx.expires_at).isoformat() if tx.expires_at else None,
        "settlement_time": _ensure_utc(tx.settlement_time).isoformat() if tx.settlement_time else None,
        "created_at": _ensure_utc(tx.created_at).isoformat() if tx.created_at else None,
        "user_tier": user.tier if user else None,
        "tier_expires_at": _ensure_utc(user.tier_expires_at).isoformat() if (user and user.tier_expires_at) else None,
    }


@router.get("/subscriptions/plans")
def get_plans():
    client_id, secret_key, is_prod = _get_doku_credentials()
    return {
        "plans": PLANS,
        "provider": "doku",
        "is_production": is_prod,
        "gateway_configured": _is_doku_configured(client_id, secret_key),
    }


@router.post("/subscriptions/validate-promo")
def validate_promo(body: PromoValidateIn, user: User = Depends(get_current_user)):
    pricing = _calculate_order_pricing(body.plan_id, body.promo_code)
    return {
        "valid": True,
        "promo_code": pricing["promo_code"],
        "discount_pct": pricing["discount_pct"],
        "subtotal_amount": pricing["subtotal_amount"],
        "discount_amount": pricing["discount_amount"],
        "tax_amount": pricing["tax_amount"],
        "grand_total": pricing["grand_total"],
    }


def _resolve_request_public_base(request: Request) -> Optional[str]:
    """Match DOKU callback_url origin to the browser's exact origin (e.g. vocalsense.my.id vs www.vocalsense.my.id) so localStorage auth persists on redirect."""
    from urllib.parse import urlparse

    raw = (request.headers.get("origin") or request.headers.get("referer") or "").strip()
    if not raw:
        return None
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    allowed = {o.rstrip("/") for o in (config.ALLOWED_ORIGINS or [])}
    host = (parsed.hostname or "").lower()
    if origin in allowed or host in ("vocalsense.my.id", "www.vocalsense.my.id", "localhost", "127.0.0.1"):
        return origin
    return None


@router.post("/subscriptions/checkout")
def checkout(
    body: CheckoutIn,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pricing = _calculate_order_pricing(body.plan_id, body.promo_code)
    plan = pricing["plan"]
    now_utc = datetime.now(timezone.utc)
    order_id = f"VS-TRX-{now_utc.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    due_minutes = 60
    expires_at = now_utc + timedelta(minutes=due_minutes)

    method_label = (body.payment_method or "QRIS").strip()
    bank = (body.bank_code or "bca").strip().upper()
    if "virtual" in method_label.lower() or "va" in method_label.lower():
        method_label = f"{bank} Virtual Account"

    token_id, payment_url, err_detail = _call_doku_checkout(
        order_id=order_id,
        gross_amount=pricing["grand_total"],
        user=user,
        plan=plan,
        payment_method=method_label,
        bank_code=body.bank_code,
        due_minutes=due_minutes,
        public_base_override=_resolve_request_public_base(request),
    )

    if err_detail:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"DOKU_CHECKOUT_ERROR: {err_detail}",
        )

    tx = FinancialTransaction(
        transaction_ref=order_id,
        user_id=user.id,
        plan_id=body.plan_id,
        amount=float(pricing["grand_total"]),
        subtotal_amount=float(pricing["subtotal_amount"]),
        discount_amount=float(pricing["discount_amount"]),
        tax_amount=float(pricing["tax_amount"]),
        promo_code=pricing["promo_code"],
        payment_method=method_label,
        status="pending",
        snap_token=token_id,
        payment_url=payment_url,
        qr_string=None,
        va_number=None,
        expires_at=expires_at,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    return _serialize_transaction(tx, user)


@router.get("/subscriptions/transactions/{order_id}/status")
def get_transaction_status(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = db.query(FinancialTransaction).filter(
        FinancialTransaction.transaction_ref == order_id,
        FinancialTransaction.user_id == user.id,
    ).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaksi tidak ditemukan.")

    now_utc = datetime.now(timezone.utc)
    if tx.status == "pending":
        doku_data = _query_doku_order_status(order_id)
        if doku_data:
            tx_info = doku_data.get("transaction") or {}
            d_status = str(tx_info.get("status", "")).upper()
            channel_id = (doku_data.get("channel") or {}).get("id")
            if channel_id:
                tx.payment_method = str(channel_id).replace("_", " ")

            if d_status == "SUCCESS":
                _apply_settlement(tx, user, db, "Settled via DOKU Order Status API poll")
                db.commit()
            elif d_status == "EXPIRED":
                tx.status = "expired"
                db.commit()
            elif d_status in ("FAILED", "CANCELLED"):
                tx.status = "failed"
                db.commit()

        exp = _ensure_utc(tx.expires_at)
        if tx.status == "pending" and exp and now_utc > exp:
            tx.status = "expired"
            db.commit()

    db.refresh(tx)
    db.refresh(user)
    return _serialize_transaction(tx, user)


@router.post("/subscriptions/transactions/{order_id}/cancel")
def cancel_transaction(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = db.query(FinancialTransaction).filter(
        FinancialTransaction.transaction_ref == order_id,
        FinancialTransaction.user_id == user.id,
    ).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaksi tidak ditemukan.")
    if tx.status == "pending":
        tx.status = "failed"
        db.commit()
    return _serialize_transaction(tx, user)


@router.post("/payments/doku/webhook")
@router.post("/payments/webhook")
async def doku_payment_webhook(request: Request, db: Session = Depends(get_db)):
    """
    DOKU Jokul HTTP Notification Webhook.
    Verifies Client-Id, HMAC-SHA256 Signature (including body Digest), invoice existence,
    exact transaction amount, and idempotency before activating subscription.
    """
    client_id_cfg, secret_key_cfg, _ = _get_doku_credentials()
    if not _is_doku_configured(client_id_cfg, secret_key_cfg):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DOKU_NOT_CONFIGURED: Webhook tidak dapat diverifikasi sebelum DOKU_CLIENT_ID dan DOKU_SECRET_KEY diset.",
        )

    hdr_client_id = (request.headers.get("Client-Id") or "").strip()
    hdr_request_id = (request.headers.get("Request-Id") or "").strip()
    hdr_timestamp = (request.headers.get("Request-Timestamp") or "").strip()
    hdr_signature = (request.headers.get("Signature") or "").strip()

    if not all([hdr_client_id, hdr_request_id, hdr_timestamp, hdr_signature]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MISSING_DOKU_HEADERS: Header verifikasi DOKU tidak lengkap.",
        )

    if not hmac.compare_digest(hdr_client_id, client_id_cfg):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_CLIENT_ID: Client-Id DOKU tidak cocok.",
        )

    raw_body = await request.body()
    expected_sig = generate_doku_signature(
        client_id=hdr_client_id,
        request_id=hdr_request_id,
        request_timestamp=hdr_timestamp,
        request_target=request.url.path,
        secret_key=secret_key_cfg,
        raw_body=raw_body,
    )

    if not hmac.compare_digest(expected_sig, hdr_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_SIGNATURE: Tanda tangan HMAC-SHA256 DOKU tidak valid.",
        )

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Payload JSON webhook tidak valid.")

    order_obj = payload.get("order") or {}
    tx_obj = payload.get("transaction") or {}
    channel_obj = payload.get("channel") or {}
    service_obj = payload.get("service") or {}

    invoice_number = str(order_obj.get("invoice_number") or "").strip()
    if not invoice_number:
        raise HTTPException(status_code=400, detail="order.invoice_number wajib ada.")

    tx = db.query(FinancialTransaction).filter(
        FinancialTransaction.transaction_ref == invoice_number
    ).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Order transaksi tidak ditemukan.")

    # Verify amount matches to prevent tampering
    reported_amount = order_obj.get("amount")
    if reported_amount is not None:
        try:
            if int(round(float(reported_amount))) != int(round(float(tx.amount or 0))):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="AMOUNT_MISMATCH: Nominal pembayaran DOKU tidak sesuai dengan tagihan.",
                )
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Format nominal DOKU tidak valid.")

    user = db.query(User).filter(User.id == tx.user_id).first()

    # Idempotency guard: already settled transactions are acknowledged without re-extending tier
    if tx.status == "settled":
        return {
            "status": "ok",
            "idempotent": True,
            "order_id": tx.transaction_ref,
            "transaction_status": tx.status,
            "user_tier": user.tier if user else None,
        }

    channel_label = channel_obj.get("id") or service_obj.get("id")
    if channel_label:
        tx.payment_method = str(channel_label).replace("_", " ")

    doku_status = str(tx_obj.get("status") or "").strip().upper()
    if doku_status == "SUCCESS":
        _apply_settlement(tx, user, db, f"DOKU webhook SUCCESS ({tx.payment_method})")
    elif doku_status == "EXPIRED":
        tx.status = "expired"
    elif doku_status in ("FAILED", "CANCELLED"):
        tx.status = "failed"
    else:
        tx.status = "pending"

    db.commit()

    return {
        "status": "ok",
        "order_id": tx.transaction_ref,
        "transaction_status": tx.status,
        "user_tier": user.tier if user else None,
    }


@router.get("/subscriptions/invoices")
def get_invoices(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    txs = db.query(FinancialTransaction).filter(
        FinancialTransaction.user_id == user.id
    ).order_by(FinancialTransaction.created_at.desc()).all()

    return [_serialize_transaction(t, user) for t in txs]


@router.post("/subscriptions/cancel")
def cancel_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.tier.lower() == "free":
        return {
            "status": "ok",
            "message": "Akun Anda saat ini menggunakan paket Free.",
            "tier": "free",
            "expires_at": None,
        }

    prev_tier = user.tier
    prev_expiry = user.tier_expires_at.isoformat() if user.tier_expires_at else None

    now_utc = datetime.now(timezone.utc)
    is_already_expired = False
    if user.tier_expires_at:
        exp = user.tier_expires_at if user.tier_expires_at.tzinfo else user.tier_expires_at.replace(tzinfo=timezone.utc)
        if exp <= now_utc:
            is_already_expired = True
    else:
        is_already_expired = True

    if is_already_expired:
        user.tier = "free"
        user.tier_expires_at = None

    log = AuditLog(
        actor_id=user.id,
        target_entity="subscription",
        target_id=str(user.id),
        action="SUBSCRIPTION_CANCEL",
        reason="Pengguna membatalkan perpanjangan langganan.",
        details_json=json.dumps({
            "previous_tier": prev_tier,
            "previous_expiry": prev_expiry,
            "current_tier": user.tier,
            "is_already_expired": is_already_expired,
        }),
    )
    db.add(log)
    db.commit()
    db.refresh(user)

    return {
        "status": "ok",
        "message": "Perpanjangan telah dinonaktifkan. Akun Anda tetap aktif hingga akhir masa berlaku."
        if not is_already_expired
        else "Langganan telah dihentikan. Akun Anda kembali ke tier Free.",
        "tier": user.tier,
        "expires_at": user.tier_expires_at.isoformat() if user.tier_expires_at else None,
    }


def _render_invoice_html(tx: FinancialTransaction, user: User) -> str:
    total = int(round(tx.amount or 0))
    subtotal = int(round(tx.subtotal_amount)) if tx.subtotal_amount is not None else round(total / 1.11)
    discount = int(round(tx.discount_amount or 0))
    ppn = int(round(tx.tax_amount)) if tx.tax_amount is not None else max(0, total - (subtotal - discount))
    plan = _get_plan(tx.plan_id)
    plan_label = f"{plan['name']} ({'1 Tahun' if plan['billing_cycle'] == 'yearly' else '1 Bulan'})" if plan else tx.plan_id
    issued_str = tx.created_at.strftime("%d %b %Y %H:%M UTC") if tx.created_at else "—"
    settled_str = tx.settlement_time.strftime("%d %b %Y %H:%M UTC") if tx.settlement_time else "Belum Lunas"
    discount_row = (
        f'<tr><td>Diskon Promo ({html.escape(tx.promo_code or "")})</td><td>—</td><td class="right">-Rp {discount:,}</td></tr>'
        if discount > 0
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<title>Invoice {html.escape(tx.transaction_ref)} - VocalSense AI</title>
<style>
  body {{ font-family: 'Poppins', Arial, sans-serif; background: #0f0f0f; color: #f4f4f5; margin: 0; padding: 32px; }}
  .sheet {{ max-width: 720px; margin: 0 auto; background: #191917; border: 1px solid #282824; border-radius: 16px; padding: 32px; }}
  .top {{ display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid #282824; padding-bottom: 20px; margin-bottom: 24px; }}
  .brand {{ font-size: 20px; font-weight: 700; color: #ffffff; }}
  .badge {{ background: #1f2605; color: #d5ff40; border: 1px solid #3e520a; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 24px; font-size: 13px; }}
  .label {{ color: #71717a; font-size: 11px; margin-bottom: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }}
  th, td {{ text-align: left; padding: 12px 10px; border-bottom: 1px solid #282824; }}
  th {{ color: #a1a1aa; font-weight: 600; font-size: 11px; }}
  .right {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .total-row td {{ font-weight: 700; color: #d5ff40; font-size: 15px; border-bottom: none; }}
  .footer {{ margin-top: 28px; font-size: 11px; color: #71717a; display: flex; justify-content: space-between; }}
  @media print {{ body {{ background: #fff; color: #111; padding: 0; }} .sheet {{ background: #fff; border: 1px solid #ddd; }} .total-row td {{ color: #111; }} }}
</style>
</head>
<body>
  <div class="sheet">
    <div class="top">
      <div>
        <div class="brand">VocalSense AI Indonesia</div>
        <div style="color:#a1a1aa;font-size:12px;margin-top:4px;">Bukti Pembayaran &amp; Invoice Langganan (DOKU)</div>
      </div>
      <div class="badge">{html.escape((tx.status or "Pending").capitalize())}</div>
    </div>
    <div class="grid">
      <div>
        <div class="label">Ditagihkan Kepada</div>
        <div><strong>{html.escape(user.name)}</strong></div>
        <div style="color:#a1a1aa;">{html.escape(user.email)}</div>
      </div>
      <div>
        <div class="label">Nomor Referensi Invoice</div>
        <div><strong>{html.escape(tx.transaction_ref)}</strong></div>
        <div style="color:#a1a1aa;">Diterbitkan: {issued_str}</div>
        <div style="color:#a1a1aa;">Pelunasan: {settled_str}</div>
      </div>
    </div>
    <table>
      <thead>
        <tr>
          <th>Deskripsi Layanan</th>
          <th>Metode</th>
          <th class="right">Nominal</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>{html.escape(plan_label)}</td>
          <td>{html.escape(tx.payment_method or 'DOKU Checkout')}</td>
          <td class="right">Rp {subtotal:,}</td>
        </tr>
        {discount_row}
        <tr>
          <td>Biaya Layanan / Pajak (11%)</td>
          <td>—</td>
          <td class="right">Rp {ppn:,}</td>
        </tr>
        <tr class="total-row">
          <td>Total Pembayaran</td>
          <td></td>
          <td class="right">Rp {total:,}</td>
        </tr>
      </tbody>
    </table>
    <div class="footer">
      <span>Dokumen sah diterbitkan oleh sistem penagihan VocalSense AI via DOKU.</span>
      <span>Gunakan Ctrl+P / Simpan PDF untuk arsip.</span>
    </div>
  </div>
</body>
</html>"""


@router.get("/subscriptions/invoices/export-zip")
def export_invoices_zip(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    txs = db.query(FinancialTransaction).filter(
        FinancialTransaction.user_id == user.id
    ).order_by(FinancialTransaction.created_at.desc()).all()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        csv_io = io.StringIO()
        writer = csv.writer(csv_io)
        writer.writerow(["ID", "Referensi", "Paket", "Metode", "Nominal_IDR", "Status", "Tanggal"])
        for t in txs:
            writer.writerow([
                t.id,
                t.transaction_ref,
                t.plan_id,
                t.payment_method or "",
                int(t.amount or 0),
                t.status,
                t.created_at.isoformat() if t.created_at else "",
            ])
            zf.writestr(f"{t.transaction_ref}.html", _render_invoice_html(t, user))
        zf.writestr("ringkasan_invoice.csv", csv_io.getvalue())

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="VocalSense_Invoice_{user.id}.zip"'},
    )


@router.get("/subscriptions/invoices/{invoice_id}/document")
def download_invoice_document(
    invoice_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = db.query(FinancialTransaction).filter(
        FinancialTransaction.id == invoice_id,
        FinancialTransaction.user_id == user.id,
    ).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Invoice transaksi tidak ditemukan.")

    doc_html = _render_invoice_html(tx, user)
    return HTMLResponse(
        content=doc_html,
        headers={"Content-Disposition": f'attachment; filename="{tx.transaction_ref}.html"'},
    )
