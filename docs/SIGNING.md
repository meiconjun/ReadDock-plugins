# Release signing

The repository uses the ReadDock v1 signing format:

- algorithm: `SHA256withRSA`
- key type: RSA 2048-bit
- package and index payloads: UTF-8 JSON strings inside `SignedPluginEnvelope`
- package integrity: lowercase SHA-256 of the complete signed package bytes
- public-key fingerprint: `8b:4f:f4:ce:0d:cf:0c:44:14:43:8a:51:43:e6:98:31:fb:bf:b2:bf:47:24:33:1f:09:34:bb:2c:b7:cc:39:1b`

The private key is generated outside this repository and is never copied into Git. For automated releases, store the PEM text in the repository Actions secret `READDOCK_PLUGIN_PRIVATE_KEY_PEM`; the workflow writes it only to the runner's temporary directory. Only the public key, public-key Base64 form, signed package, detached signature metadata, and SHA-256 value are published.

The release workflow is the source of truth for generation and validation. It pins the ReadDock CLI build to a reviewed ReadDock commit, signs the package and index, runs `validate` and offline `test`, checks both signatures, checks the index and hash, updates the generated `repo` branch, and scans tracked material for private keys, cookies, credentials, and local paths.
