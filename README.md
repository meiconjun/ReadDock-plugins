# ReadDock external plugins

This repository publishes signed external data-source packages for [ReadDock](https://github.com/meiconjun/ReadDock).

## MYCOMIC

The first package is `com.readdock.mycomic` version `0.1.0`. It uses the ReadDock v1 JSON plugin protocol and provides search, comic details, chapters, and page parsing for the public MYCOMIC web entry point.

Repository index:

`https://raw.githubusercontent.com/meiconjun/ReadDock-plugins/main/repository.json`

Trust material:

- key id: `readdock-plugins-2026`
- SHA-256 public-key fingerprint: `8b:4f:f4:ce:0d:cf:0c:44:14:43:8a:51:43:e6:98:31:fb:bf:b2:bf:47:24:33:1f:09:34:bb:2c:b7:cc:39:1b`
- PEM public key: [`keys/mycomic-release-public.pem`](keys/mycomic-release-public.pem)
- Base64 public key for the ReadDock settings screen: [`keys/mycomic-release-public.b64`](keys/mycomic-release-public.b64)

The package declares `https://mycomic.com` and `https://biccam.com` as the only allowed HTTPS domains, uses `network` and `user_session` permissions, and limits requests to 6 per minute with one concurrent request. `requiresUserInteraction` is true because the site may require the user to complete a permitted browser verification or login flow. The plugin does not automate challenges, copy cookies, spoof headers, bypass access controls, or use undeclared domains.

Install or update it from ReadDock's Sources screen by entering the repository index URL, key id, and public-key Base64 value. The application verifies the signed index, package SHA-256, and package signature before installation. If a request is cancelled or the site asks for human interaction, return to the source screen and retry after the user has completed the allowed flow.

Offline fixtures in `plugins/mycomic/fixtures/` are project-owned synthetic HTML and contain no live-site pages, images, cookies, or credentials.

## Development

The validation workflow checks the package with the CLI from the pinned ReadDock commit:

```text
readdock-source validate plugins/mycomic
readdock-source test plugins/mycomic
readdock-source validate dist/com.readdock.mycomic-0.1.0.json --require-signature --public-key keys/mycomic-release-public.pem --key-id readdock-plugins-2026
readdock-source test dist/com.readdock.mycomic-0.1.0.json --require-signature --public-key keys/mycomic-release-public.pem --key-id readdock-plugins-2026
python scripts/verify_artifacts.py
```

See [`docs/INSTALL_AND_UPDATE.md`](docs/INSTALL_AND_UPDATE.md) for the complete installation, update, rollback, uninstall, and recovery procedure.
