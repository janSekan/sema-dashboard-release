"""Request-scoped display identity; never persists portal customer details."""
import base64
import binascii

from core.proxy_auth import get_proxy_user


def device_context(request, role, device_id):
    if role not in {"admin", "superadmin"}:
        return None
    result = {"device_id": device_id, "label": None}
    proxy = get_proxy_user(request)
    if not proxy or proxy["role"] != role:
        return result
    if request.headers.get("X-SEMA-Device-Id") != device_id:
        return result
    encoded = request.headers.get("X-SEMA-Device-Label", "")
    if len(encoded) > 1400:
        return result
    try:
        label = base64.b64decode(encoded, altchars=b"-_", validate=True).decode("utf-8")
    except (ValueError, UnicodeError, binascii.Error):
        return result
    if len(label) <= 256 and all(ord(c) >= 32 and ord(c) != 127 for c in label):
        result["label"] = label.strip() or None
    return result
