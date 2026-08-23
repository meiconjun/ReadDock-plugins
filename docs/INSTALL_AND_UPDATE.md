# Install, update, rollback, and uninstall

## Configure the repository

In ReadDock's Sources screen, enter:

- index URL: `https://raw.githubusercontent.com/meiconjun/ReadDock-plugins/repo/repository.json`
- key id: `readdock-plugins-2026`
- RSA public-key Base64: copy the single-line value from [`keys/mycomic-release-public.b64`](../keys/mycomic-release-public.b64)

The index and package are signed with the same independent release key. ReadDock also checks the package SHA-256 from the index before installation.

## Install or update

Refresh the repository, review the displayed permissions and domains, and install the MYCOMIC update. The package declares `network` and `user_session`, permits only `mycomic.com` and `biccam.com` (including their subdomains), and uses a 6 requests/minute, one-request concurrency policy.

The initial package version was `0.1.0`; the current package is `0.1.5`. Updates use the version in the signed repository index. Do not replace an installed package with a file from an untrusted mirror.

## Human interaction and recovery

`requiresUserInteraction` is intentionally true. If the site shows a login or verification screen, the user must complete that step through an allowed browser flow. ReadDock must not copy browser cookies into plugin requests, spoof request headers, automate a challenge, or bypass access controls. Return to ReadDock and retry after the user finishes the permitted interaction.

Search, detail, chapter, and page requests can be cancelled by leaving the current screen. Network retries and circuit cooling are controlled by the ReadDock gateway. A failed install is rejected before replacement; a failed update keeps the previous installed version available for rollback.

## Rollback and uninstall

Use the installed-plugin actions in ReadDock to roll back to the previous signed package or uninstall the source. After rollback or uninstall, refresh the source list. If the package cannot be loaded, disable it first and then use rollback or uninstall; no manual cookie or credential cleanup is required because the plugin stores neither.
