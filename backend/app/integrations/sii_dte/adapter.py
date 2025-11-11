
import os, httpx, base64
from lxml import etree
from cryptography.hazmat.primitives.serialization.pkcs12 import load_key_and_certificates
from cryptography.hazmat.primitives import serialization
from signxml import XMLSigner, methods

SII_ENV = os.getenv("SII_ENV", "cert")  # cert|prod
SII_CERT_PFX_PATH = os.getenv("SII_CERT_PFX_PATH","/secrets/cert.pfx")
SII_CERT_PASS = (os.getenv("SII_CERT_PASS","") or "").encode()

ENDPOINTS = {
    "cert": {
        "envio": "https://maullin.sii.cl/cgi_dte/UPL/DTEUpload",
        "consulta": "https://maullin.sii.cl/cgi_dte/UPL/ConsultaFolio"
    },
    "prod": {
        "envio": "https://palena.sii.cl/cgi_dte/UPL/DTEUpload",
        "consulta": "https://palena.sii.cl/cgi_dte/UPL/ConsultaFolio"
    }
}

def load_pkcs12():
    with open(SII_CERT_PFX_PATH, "rb") as f:
        p12 = f.read()
    key, cert, extra = load_key_and_certificates(p12, SII_CERT_PASS)
    key_pem = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
    return key_pem, cert_pem

def sign_xml_enveloped(xml_str: str) -> bytes:
    key_pem, cert_pem = load_pkcs12()
    root = etree.fromstring(xml_str.encode("utf-8"))
    signer = XMLSigner(method=methods.enveloped, digest_algorithm="sha256", c14n_algorithm="http://www.w3.org/2001/10/xml-exc-c14n#")
    signed = signer.sign(root, key=key_pem, cert=cert_pem)
    return etree.tostring(signed, encoding="utf-8", xml_declaration=True)

async def enviar_sii(xml_firmado: bytes) -> str:
    url = ENDPOINTS[SII_ENV]["envio"]
    files = {"archivo": ("dte.xml", xml_firmado, "application/xml")}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, files=files)
        r.raise_for_status()
        # La respuesta real es texto; aquí devolvemos todo para logging
        return r.text.strip()

async def consultar_sii(track_id: str) -> dict:
    url = ENDPOINTS[SII_ENV]["consulta"]
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url, params={"track_id": track_id})
        r.raise_for_status()
        return {"raw": r.text}
