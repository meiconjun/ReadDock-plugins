# Changelog

## 0.1.5 - 2026-08-23

- Scope the detail description to MYCOMIC JSON-LD or the current comic's `md:w-4/5` description container.
- Parse numeric chapter labels such as `第380话` so newest-first pages do not display reversed chapter numbers.
- Extend the offline fixture with unrelated long text and descending chapter order.

## 0.1.4 - 2026-08-23

- Restrict detail-page chapter extraction to the current comic's `div.mt-8.mb-12 > div[x-data]` groups.
- Ignore recommendation sections and fail with a recoverable error when the expected chapter container is absent.
- Add an offline fixture proving chapters from recommended comics are not imported.

## 0.1.3 - 2026-08-22

- Merge server-rendered chapter links with all supported `x-data` chapter arrays.
- Parse nested chapter arrays without stopping at the first bracket or volume.
- Keep offline fixtures covering chapters that are present only in the structured payload.

## 0.1.2 - 2026-08-22

- Prefer server-rendered `/chapters/{id}` links for large detail pages.
- Keep the `x-data` chapter payload as a compatibility fallback.
- Increase the bounded JavaScript instruction budget to support large chapter lists.

## 0.1.1 - 2026-08-22

- Updated search to use the current `/comics?q=...` route.
- Updated chapter links to the current `/chapters/{id}` route.
- Matched the current detail description structure and filtered search cards to comic results.
- Refreshed offline fixtures to cover the current route and selector contract.

## 0.1.0 - 2026-08-16

- Initial signed MYCOMIC external plugin package.
- Added search, detail, chapter, and page parsing using the ReadDock v1 JSON protocol.
- Added synthetic offline fixtures and release-time integrity checks.
- Declared the manual-interaction boundary for permitted site verification or login flows.
- Split source material on `main` from generated signed distribution material on `repo`, following the Mihon-style repository layout.
