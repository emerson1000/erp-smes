
import base64, hashlib, datetime as dt
from lxml import etree
from app.core.config import settings

def build_ted_hash(xml_signed: bytes, tipo_dte: int, folio: int, total: int, rut_recep: str) -> tuple[str, str]:
    # Scaffold: compute a stable hash from key fields + xml
    payload = f"{settings.RUT_EMISOR}|{tipo_dte}|{folio}|{total}|{rut_recep}".encode("utf-8") + xml_signed
    h = hashlib.sha1(payload).digest()
    b64 = base64.b64encode(h).decode('ascii')
    qr = (
        "https://www.sii.cl/cgi_dte/servicios/consultaDte"
        f"?rutEmisor={settings.RUT_EMISOR}&folio={folio}&tipoDTE={tipo_dte}&TED={b64}"
    )
    return b64, qr

def now_ts():
    return dt.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
