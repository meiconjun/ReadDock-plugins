#!/usr/bin/env bash
set -euo pipefail

# This script runs in CI after the signed package and repository index have
# been built. The destination is a temporary worktree, not the source tree.
target="${1:?temporary repo worktree path is required}"
root="${GITHUB_WORKSPACE:?GITHUB_WORKSPACE is required}"

git -C "$target" rm -r --ignore-unmatch -- dist repository.json plugins/mycomic keys README.md CHANGELOG.md LICENSE
mkdir -p "$target/dist" "$target/plugins/mycomic" "$target/keys"
cp "$root/repository.json" "$target/repository.json"
cp "$root/dist/"* "$target/dist/"
cp "$root/plugins/mycomic/manifest.json" "$target/plugins/mycomic/manifest.json"
cp "$root/keys/mycomic-release-public.pem" "$target/keys/mycomic-release-public.pem"
cp "$root/keys/mycomic-release-public.b64" "$target/keys/mycomic-release-public.b64"
cp "$root/docs/DISTRIBUTION_REPO.md" "$target/README.md"
cp "$root/CHANGELOG.md" "$target/CHANGELOG.md"
cp "$root/LICENSE" "$target/LICENSE"

git -C "$target" add dist repository.json plugins/mycomic keys README.md CHANGELOG.md LICENSE
if git -C "$target" diff --cached --quiet; then
  echo "repo branch is already current"
  exit 0
fi
git -C "$target" config user.name "github-actions[bot]"
git -C "$target" config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git -C "$target" commit -m "publish MYCOMIC ${MYCOMIC_VERSION:?}"
git -C "$target" push origin HEAD:repo
