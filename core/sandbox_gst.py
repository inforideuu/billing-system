"""Sandbox.co.in GST API client for E-Invoice (IRN/Cancel) and GSTR-2B retrieval."""
from datetime import timedelta
import json
import os
import urllib.error
import urllib.request
from django.conf import settings
from django.utils import timezone


def get_sandbox_credentials(business=None):
    """Resolve Sandbox.co.in credentials: Business -> PlatformSettings -> Django settings/env."""
    if business and getattr(business, 'sandbox_api_key', '') and getattr(business, 'sandbox_api_secret', ''):
        return {
            'env': getattr(business, 'sandbox_api_env', 'TEST') or 'TEST',
            'api_key': business.sandbox_api_key.strip(),
            'api_secret': business.sandbox_api_secret.strip(),
            'source': 'business',
        }
    try:
        from core.models import PlatformSettings
        ps = PlatformSettings.get_solo()
        if ps.sandbox_api_key and ps.sandbox_api_secret:
            return {
                'env': ps.sandbox_api_env or 'TEST',
                'api_key': ps.sandbox_api_key.strip(),
                'api_secret': ps.sandbox_api_secret.strip(),
                'source': 'platform',
            }
    except Exception:
        pass
    env_key = (getattr(settings, 'SANDBOX_API_KEY', '') or os.environ.get('SANDBOX_API_KEY', '')).strip()
    env_sec = (getattr(settings, 'SANDBOX_API_SECRET', '') or os.environ.get('SANDBOX_API_SECRET', '')).strip()
    env_mode = (getattr(settings, 'SANDBOX_API_ENV', '') or os.environ.get('SANDBOX_API_ENV', 'TEST')).strip().upper()
    if env_key and env_sec:
        return {
            'env': 'LIVE' if env_mode == 'LIVE' else 'TEST',
            'api_key': env_key,
            'api_secret': env_sec,
            'source': 'env',
        }
    return {'env': 'TEST', 'api_key': '', 'api_secret': '', 'source': None}


def has_sandbox_api_configured(business=None):
    creds = get_sandbox_credentials(business)
    return bool(creds['api_key'] and creds['api_secret'])


def get_sandbox_base_url(business=None):
    creds = get_sandbox_credentials(business)
    if creds['env'] == 'LIVE':
        return 'https://api.sandbox.co.in'
    return 'https://test-api.sandbox.co.in'


def _http_json(method, url, headers=None, payload=None, timeout=20):
    req_headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if headers:
        req_headers.update(headers)
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8', errors='replace')
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode('utf-8', errors='replace')
        try:
            body = json.loads(raw) if raw else {}
        except Exception:
            body = {'message': raw or str(exc)}
        return exc.code, body


def get_sandbox_access_token(business=None, force_refresh=False):
    """Authenticate with POST /authenticate and cache the 24h access_token."""
    creds = get_sandbox_credentials(business)
    if not creds['api_key'] or not creds['api_secret']:
        return None, 'Sandbox API Key and Secret are not configured.'

    now = timezone.now()
    if (
        not force_refresh
        and business
        and creds['source'] == 'business'
        and business.sandbox_access_token
        and business.sandbox_token_expires_at
        and business.sandbox_token_expires_at > now + timedelta(minutes=5)
    ):
        return business.sandbox_access_token, None

    base = get_sandbox_base_url(business)
    status, body = _http_json(
        'POST',
        f"{base}/authenticate",
        headers={
            'x-api-key': creds['api_key'],
            'x-api-secret': creds['api_secret'],
            'x-api-version': '1.0',
        },
        payload={},
    )
    token = body.get('access_token') or body.get('data', {}).get('access_token')
    if status in (200, 201) and token:
        if business and creds['source'] == 'business':
            business.sandbox_access_token = token
            business.sandbox_token_expires_at = now + timedelta(hours=23)
            business.save(update_fields=['sandbox_access_token', 'sandbox_token_expires_at'])
        return token, None

    msg = body.get('message') or body.get('error') or f"Authentication failed (HTTP {status})."
    return None, msg


def generate_einvoice_via_sandbox(business, nic_invoice_dict):
    """Call Sandbox.co.in Generate E-Invoice API and return normalized IRN details."""
    creds = get_sandbox_credentials(business)
    token, err = get_sandbox_access_token(business)
    if err:
        return None, err

    base = get_sandbox_base_url(business)
    status, body = _http_json(
        'POST',
        f"{base}/gst/compliance/e-invoice/tax-payer/invoice",
        headers={
            'authorization': token,
            'x-api-key': creds['api_key'],
            'x-api-version': '1.0.0',
        },
        payload=nic_invoice_dict,
    )
    data = body.get('data') if isinstance(body.get('data'), dict) else body
    irn = (data or {}).get('Irn') or (data or {}).get('irn') or ''
    if status in (200, 201) and irn:
        return {
            'irn': irn,
            'ack_no': str((data or {}).get('AckNo') or (data or {}).get('ack_no') or ''),
            'ack_date': str((data or {}).get('AckDt') or (data or {}).get('ack_date') or ''),
            'signed_qr_code': str((data or {}).get('SignedQRCode') or (data or {}).get('signed_qr_code') or ''),
        }, None

    msg = body.get('message') or (data or {}).get('ErrorMessage') or f"E-Invoice API error (HTTP {status})."
    return None, msg


def cancel_einvoice_via_sandbox(business, irn, cancel_rsn='2', cancel_rem='Data Entry Mistake'):
    """Call Sandbox.co.in Cancel E-Invoice API."""
    creds = get_sandbox_credentials(business)
    token, err = get_sandbox_access_token(business)
    if err:
        return False, err

    base = get_sandbox_base_url(business)
    status, body = _http_json(
        'POST',
        f"{base}/gst/compliance/e-invoice/tax-payer/invoice/cancel",
        headers={
            'authorization': token,
            'x-api-key': creds['api_key'],
            'x-api-version': '1.0.0',
        },
        payload={'Irn': irn, 'CnlRsn': str(cancel_rsn), 'CnlRem': cancel_rem[:100]},
    )
    if status in (200, 201):
        return True, None
    msg = body.get('message') or f"Cancel E-Invoice API error (HTTP {status})."
    return False, msg


def fetch_gstr2b_via_sandbox(business, year, month):
    """Fetch GSTR-2B JSON from Sandbox.co.in for the given YYYY and MM."""
    creds = get_sandbox_credentials(business)
    token, err = get_sandbox_access_token(business)
    if err:
        return None, err

    base = get_sandbox_base_url(business)
    mm = str(month).zfill(2)
    status, body = _http_json(
        'GET',
        f"{base}/gst/compliance/tax-payer/gstrs/gstr-2b/{year}/{mm}",
        headers={
            'authorization': token,
            'x-api-key': creds['api_key'],
            'x-api-version': '1.0.0',
        },
    )
    if status in (200, 201) and isinstance(body, dict):
        return body, None
    msg = body.get('message') or f"GSTR-2B API error (HTTP {status})."
    return None, msg
