#!/usr/bin/env python3
"""Build a signed ReadDock repository index from one signed plugin package."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def output_path(path: Path, suffix: str) -> Path:
    return path.with_name(f"{path.stem}{suffix}")


def sign_payload(payload: str, private_key: Path) -> str:
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding

        key = serialization.load_pem_private_key(private_key.read_bytes(), password=None)
        signature = key.sign(payload.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256())
        return base64.b64encode(signature).decode("ascii")
    except ImportError:
        pass

    with tempfile.TemporaryDirectory(prefix="readdock-index-") as directory:
        root = Path(directory)
        payload_path = root / "payload.json"
        signature_path = root / "signature.bin"
        payload_path.write_text(payload, encoding="utf-8")
        subprocess.run(
            [
                "openssl",
                "dgst",
                "-sha256",
                "-sign",
                str(private_key),
                "-out",
                str(signature_path),
                str(payload_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return base64.b64encode(signature_path.read_bytes()).decode("ascii")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--private-key", type=Path, required=True)
    parser.add_argument("--key-id", required=True)
    parser.add_argument("--download-url", required=True)
    parser.add_argument("--repository-id", default="meiconjun.readdock.plugins")
    parser.add_argument(
        "--description",
        default="MYCOMIC external source plugin; manual interaction may be required by the site.",
    )
    args = parser.parse_args()

    package = load_json(args.package)
    package_payload = json.loads(package["payload"])
    manifest = load_json(args.manifest)
    assert package_payload["manifest"] == manifest, "package manifest differs from manifest.json"
    assert args.private_key.is_file(), f"private key not found: {args.private_key}"

    package_sha256 = hashlib.sha256(args.package.read_bytes()).hexdigest()
    package_name = args.package.name
    index_payload = {
        "schemaVersion": 1,
        "repositoryId": args.repository_id,
        "plugins": [
            {
                "id": manifest["id"],
                "name": manifest["name"],
                "version": manifest["version"],
                "downloadUrl": args.download_url,
                "sha256": package_sha256,
                "description": args.description,
            }
        ],
    }
    payload_text = json.dumps(index_payload, ensure_ascii=False, indent=2) + "\n"
    signature = {
        "algorithm": "SHA256withRSA",
        "keyId": args.key_id,
        "value": sign_payload(payload_text, args.private_key),
    }
    envelope = {"formatVersion": 1, "payload": payload_text, "signature": signature}

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    output_path(args.package, ".sha256").write_text(f"{package_sha256}  {package_name}\n", encoding="utf-8")
    output_path(args.package, ".sig.json").write_text(
        json.dumps(package["signature"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"built index={args.output} package={package_sha256} keyId={args.key_id}")


if __name__ == "__main__":
    main()
