#!/usr/bin/env python3
"""Verify the published MYCOMIC envelope, index, key, and local hygiene."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_KEY = ROOT / "keys" / "mycomic-release-public.pem"
PACKAGE = ROOT / "dist" / "com.readdock.mycomic-0.1.0.json"
PACKAGE_SIG = ROOT / "dist" / "com.readdock.mycomic-0.1.0.sig.json"
PACKAGE_SHA = ROOT / "dist" / "com.readdock.mycomic-0.1.0.sha256"
PACKAGE_MANIFEST = ROOT / "plugins" / "mycomic" / "manifest.json"
INDEX = ROOT / "repository.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_signature(payload: str, signature_bytes: bytes, label: str) -> None:
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding

        public_key = serialization.load_pem_public_key(PUBLIC_KEY.read_bytes())
        public_key.verify(signature_bytes, payload.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256())
        return
    except ImportError:
        pass

    with tempfile.TemporaryDirectory(prefix="readdock-plugin-verify-") as tmp:
        tmp_path = Path(tmp)
        payload_path = tmp_path / "payload.json"
        signature_path = tmp_path / "signature.bin"
        payload_path.write_text(payload, encoding="utf-8")
        signature_path.write_bytes(signature_bytes)
        result = subprocess.run(
            [
                "openssl",
                "dgst",
                "-sha256",
                "-verify",
                str(PUBLIC_KEY),
                "-signature",
                str(signature_path),
                str(payload_path),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0 and "Verified OK" in result.stdout, (
            f"{label}: signature verification failed: {result.stdout} {result.stderr}"
        )


def verify_envelope(path: Path, label: str) -> tuple[dict, dict]:
    envelope = load_json(path)
    assert envelope.get("formatVersion", 1) == 1, f"{label}: invalid formatVersion"
    payload = envelope.get("payload")
    signature = envelope.get("signature")
    assert isinstance(payload, str), f"{label}: missing string payload"
    assert isinstance(signature, dict), f"{label}: missing signature"
    assert signature.get("algorithm") == "SHA256withRSA", f"{label}: invalid algorithm"
    assert signature.get("keyId") == "readdock-plugins-2026", f"{label}: invalid key id"
    signature_bytes = base64.b64decode(signature["value"], validate=True)
    verify_signature(payload, signature_bytes, label)
    return envelope, json.loads(payload)


def verify_hygiene() -> None:
    forbidden = [
        re.compile(r"-----BEGIN (?:RSA )?PRIVATE KEY-----"),
        re.compile(r"(?:Set-Cookie|Cookie)\s*:|cookie\s*=", re.IGNORECASE),
        re.compile(r"(?:ghp_|github_pat_|xox[baprs]-)[A-Za-z0-9_-]+"),
        re.compile(r"Authorization\s*:\s*Bearer", re.IGNORECASE),
        re.compile(r"(?:[A-Za-z]:\\Users\\|/Users/|/home/|H:\\comicfree)", re.IGNORECASE),
    ]
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path == Path(__file__) or ".github" in path.parts:
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".zip", ".jar"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in forbidden:
            assert not pattern.search(text), f"sensitive material pattern in {path}"


def main() -> None:
    manifest = load_json(PACKAGE_MANIFEST)
    package_envelope, package_payload = verify_envelope(PACKAGE, "package")
    index_envelope, index_payload = verify_envelope(INDEX, "repository index")

    assert package_payload["manifest"] == manifest, "package manifest differs from manifest.json"
    package_bytes = PACKAGE.read_bytes()
    digest = hashlib.sha256(package_bytes).hexdigest()
    assert PACKAGE_SHA.read_text(encoding="utf-8").split()[0].lower() == digest, "package SHA-256 mismatch"
    assert load_json(PACKAGE_SIG) == package_envelope["signature"], "detached signature metadata mismatch"

    entries = [item for item in index_payload["plugins"] if item["id"] == manifest["id"]]
    assert len(entries) == 1, "repository index must contain one MYCOMIC entry"
    entry = entries[0]
    assert entry["version"] == manifest["version"], "index version mismatch"
    assert entry["sha256"].lower() == digest, "index SHA-256 mismatch"
    assert entry["downloadUrl"].endswith("/mycomic-v0.1.0/com.readdock.mycomic-0.1.0.json")

    verify_hygiene()
    print(f"verified package={digest} keyId={package_envelope['signature']['keyId']}")


if __name__ == "__main__":
    main()
