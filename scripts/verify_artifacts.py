#!/usr/bin/env python3
"""Verify ReadDock source hygiene or a generated signed distribution."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_signature(public_key: Path, payload: str, signature_bytes: bytes, label: str) -> None:
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding

        key = serialization.load_pem_public_key(public_key.read_bytes())
        key.verify(signature_bytes, payload.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256())
        return
    except ImportError:
        pass

    with tempfile.TemporaryDirectory(prefix="readdock-plugin-verify-") as directory:
        root = Path(directory)
        payload_path = root / "payload.json"
        signature_path = root / "signature.bin"
        payload_path.write_text(payload, encoding="utf-8")
        signature_path.write_bytes(signature_bytes)
        result = subprocess.run(
            [
                "openssl",
                "dgst",
                "-sha256",
                "-verify",
                str(public_key),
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


def verify_envelope(path: Path, public_key: Path, key_id: str, label: str) -> tuple[dict, dict]:
    envelope = load_json(path)
    assert envelope.get("formatVersion", 1) == 1, f"{label}: invalid formatVersion"
    payload = envelope.get("payload")
    signature = envelope.get("signature")
    assert isinstance(payload, str), f"{label}: missing string payload"
    assert isinstance(signature, dict), f"{label}: missing signature"
    assert signature.get("algorithm") == "SHA256withRSA", f"{label}: invalid algorithm"
    assert signature.get("keyId") == key_id, f"{label}: invalid key id"
    signature_bytes = base64.b64decode(signature["value"], validate=True)
    verify_signature(public_key, payload, signature_bytes, label)
    return envelope, json.loads(payload)


def verify_manifest(manifest: dict) -> None:
    assert manifest["id"] == "com.readdock.mycomic"
    assert manifest["version"] == "0.1.3"
    assert manifest["apiVersion"] == 1
    assert manifest["baseUrl"] == "https://mycomic.com"
    assert set(manifest["domains"]) == {"mycomic.com", "biccam.com"}
    assert set(manifest["capabilities"]) == {"search", "detail", "chapters", "pages"}
    assert set(manifest["permissions"]) == {"network", "user_session"}
    assert manifest["rateLimit"] == {"requestsPerMinute": 6, "concurrency": 1}
    assert manifest["requiresUserInteraction"] is True


def verify_hygiene(root: Path) -> None:
    forbidden = [
        re.compile(r"-----BEGIN (?:RSA )?PRIVATE KEY-----"),
        re.compile(r"(?:Set-Cookie|Cookie)\s*:|cookie\s*=", re.IGNORECASE),
        re.compile(r"(?:ghp_|github_pat_|xox[baprs]-)[A-Za-z0-9_-]+"),
        re.compile(r"Authorization\s*:\s*Bearer", re.IGNORECASE),
        re.compile(r"(?:[A-Za-z]:\\Users\\|/Users/|/home/|H:\\comicfree)", re.IGNORECASE),
    ]
    generated_directories = {
        ".git",
        ".gradle",
        "build",
        "node_modules",
        "out",
        "readdock",
        "target",
    }
    for path in root.rglob("*"):
        if not path.is_file() or generated_directories.intersection(path.parts):
            continue
        if path == Path(__file__) or ".github" in path.parts:
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".zip", ".jar"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in forbidden:
            assert not pattern.search(text), f"sensitive material pattern in {path}"


def verify_source(root: Path) -> None:
    manifest_path = root / "plugins" / "mycomic" / "manifest.json"
    assert manifest_path.is_file(), "source manifest is missing"
    verify_manifest(load_json(manifest_path))
    assert not (root / "repository.json").exists(), "source branch must not contain generated repository.json"
    assert not (root / "dist").exists(), "source branch must not contain generated dist artifacts"
    verify_hygiene(root)
    print("verified source layout and hygiene")


def verify_distribution(args: argparse.Namespace) -> None:
    manifest = load_json(args.manifest)
    verify_manifest(manifest)
    package_envelope, package_payload = verify_envelope(args.package, args.public_key, args.key_id, "package")
    _, index_payload = verify_envelope(args.index, args.public_key, args.key_id, "repository index")

    assert package_payload["manifest"] == manifest, "package manifest differs from manifest.json"
    package_bytes = args.package.read_bytes()
    digest = hashlib.sha256(package_bytes).hexdigest()
    assert args.package_sha.read_text(encoding="utf-8").split()[0].lower() == digest, "package SHA-256 mismatch"
    assert load_json(args.package_sig) == package_envelope["signature"], "detached signature metadata mismatch"

    entries = [item for item in index_payload["plugins"] if item["id"] == manifest["id"]]
    assert len(entries) == 1, "repository index must contain one MYCOMIC entry"
    entry = entries[0]
    assert entry["version"] == manifest["version"], "index version mismatch"
    assert entry["sha256"].lower() == digest, "index SHA-256 mismatch"
    assert entry["downloadUrl"].endswith(f"/mycomic-v{manifest['version']}/{args.package.name}")
    verify_hygiene(args.root)
    print(f"verified distribution package={digest} keyId={package_envelope['signature']['keyId']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--package", type=Path)
    parser.add_argument("--package-sig", type=Path)
    parser.add_argument("--package-sha", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--public-key", type=Path)
    parser.add_argument("--key-id", default="readdock-plugins-2026")
    args = parser.parse_args()
    args.root = args.root.resolve()

    if args.source_only:
        verify_source(args.root)
        return

    args.package = args.package or args.root / "dist" / "com.readdock.mycomic-0.1.3.json"
    args.package_sig = args.package_sig or args.root / "dist" / "com.readdock.mycomic-0.1.3.sig.json"
    args.package_sha = args.package_sha or args.root / "dist" / "com.readdock.mycomic-0.1.3.sha256"
    args.manifest = args.manifest or args.root / "plugins" / "mycomic" / "manifest.json"
    args.index = args.index or args.root / "repository.json"
    args.public_key = args.public_key or args.root / "keys" / "mycomic-release-public.pem"
    verify_distribution(args)


if __name__ == "__main__":
    main()
