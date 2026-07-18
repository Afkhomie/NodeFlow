"""Ensure a self-signed TLS certificate exists for LAN streaming."""

from __future__ import annotations

import datetime
import ipaddress
from pathlib import Path
from datetime import timezone

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _cert_dir() -> Path:
    return Path(__file__).resolve().parent / "certs"


def ensure_streaming_certificates(*, san_ips: list[str] | None = None) -> tuple[Path, Path]:
    """Create ``server.crt`` / ``server.key`` under ``nodeflow/certs/`` if missing."""
    d = _cert_dir()
    d.mkdir(parents=True, exist_ok=True)
    crt = d / "server.crt"
    key_f = d / "server.key"
    if crt.is_file() and key_f.is_file():
        return crt, key_f

    # ECDSA P-256: faster handshakes and smaller certs than RSA 2048
    key = ec.generate_private_key(ec.SECP256R1())
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "NodeFlow"),
            x509.NameAttribute(NameOID.COMMON_NAME, "nodeflow-local"),
        ]
    )
    ips = []
    seen: set[str] = set()
    for ip in san_ips or []:
        if ip in seen:
            continue
        seen.add(ip)
        ips.append(x509.IPAddress(ipaddress.ip_address(ip)))

    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.now(timezone.utc) - datetime.timedelta(days=1))
        .not_valid_after(datetime.datetime.now(timezone.utc) + datetime.timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost"), *ips]),
            critical=False,
        )
    )
    cert = builder.sign(key, hashes.SHA256())

    key_f.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return crt, key_f
