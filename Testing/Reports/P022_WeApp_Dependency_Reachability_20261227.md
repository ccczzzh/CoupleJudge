# P0-22 / SEC-06.9 — WeApp dependency reachability, scoped evidence 2026-12-27

**Status:** developer archive readback and candidate reachability observation completed; independent review pending. P0-22 remains OPEN until applicable final RC packaging/identity acceptance. This is not a final-release safety determination.

## Fixed identity and scope

- Actual Main and build-source Git commit: `b8d53c68c9a45194a1c4c27ed77fbf124dceca8f`; frontend tree `65ff2de56d46dd21b9c2632560766f702f8c1cf2` (65 blobs).
- Reuse [PR #101](https://github.com/ccczzzh/CoupleJudge/pull/101), actual merge `b791adf3939309bd6c478be3ad712d2bd040bffc` (corrects prior transposed SHA). Retain exact package/config pins and existing Taro 4.3.0 / Webpack 5.91.0 pipeline; [B4.9B6D method](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/categories/client/candidate/CoupleJudge/B4_9B6D_REAL_DEVICE_BUILD/VALIDATION.md) is historical method reuse, not current artifact acceptance.
- [Maintainer advisory GHSA-r5fr-rjxr-66jc / CVE-2026-4800](https://github.com/lodash/lodash/security/advisories/GHSA-r5fr-rjxr-66jc): prior verified affected range >=4.0.0,<4.18.1. Installed lodash-es 4.17.21 remains pinned; no claim dependency itself is patched.
- Owner-approved private original archived without re-packing: `P022-WeApp-Private-Evidence.tar.gz` (653,690 bytes), SHA-256 `ad6f60a205176ad63e45a432966cd7bdf1c0f2055ef04e0117a27a909536487a`, private fixed commit `a161598e7d9140baef4ebc4b68a17b288e2d606d`, tree `f5a941f460f39a8c021fccb3524ec2996adfd616`, Git blob `1f10b546586997d1e5259cfdbf92e31bd3ddde4d`. Main developer verified local archive digest and byte-identical remote Base64 readback. Authorized reviewer obtains raw archive through Owner/private evidence channel. No native graph, absolute local paths, raw logs, or bundled code published here.

## Actual execution and recovered preflight

Owner supplied Windows PowerShell output and archive. Existing local checkout was older than reviewed Main and no matched dist/module graph was found. Existing Taro/Webpack tool versions and package lock supported reuse. R1 stopped before dependency copy/build: Git archive applied system autocrlf=true to .editorconfig (197 B pinned LF, 209 B archived CRLF); normalized LF Git blob matched. R2 command-local core.autocrlf=false/core.eol=lf and no lazy fetch used preserved Git objects; did not alter global policy, existing source or dist; exact per-file byte guards retained. Developer reproduced the archive behavior in a tiny isolated synthetic Git repository (CRLF mismatch and LF match), not a second WeApp build. R2 script original SHA-256 `c62fdfe2ab6418f07cb2ec1d6eaf0ebfe9e9aa82ad2dff9b4be10ac404c1b7ef` inside the private archive. Owner executed one real production-mode WeApp build, exit 0, no timeout. Node v24.22.0, Git 2.55.0.windows.4, Taro 4.3.0, Webpack 5.91.0. Reporting-only mini hook, no product-source change; test-only reserved API hostname rather than actual production endpoint. Original dist before/after manifests byte-identical (282 entries); Owner's original tracked frontend/HEAD readback unchanged. No independent direct host access claimed.

## Developer's actual archive recomputation

| Check | Result |
| --- | --- |
| Original compressed bytes, SHA-256, GZIP stream | MATCH / valid; 85 TAR members, 71 regular files; no links, traversal or duplicates |
| Source identity manifest vs fixed Git tree | 65/65 path, blob SHA-1, length match; source file bytes themselves are not all in archive; no independent recomputation of all 65 SHA-256 values claimed |
| Actual original config vs GitHub | Byte-identical, Git Blob `f69a445b28ae550c0bc4f1e90ee0caf1f8be8171`; instrumented config matches metadata SHA-256 and exactly adds reporting plugin + mini hook |
| Installed package metadata against fixed lock | 1502/1502 unique path/version/integrity metadata matches; includes lodash-es 4.17.21; not registry package tarball or installed package body provenance |
| Actual dist vs manifest | 56/56 unique file lengths and SHA-256 match |
| Native Webpack graph | SHA-256 `683ee601a5d7c1f579120d1a0358960f0a9c03c9af0cba1c9ede1bd8cb4d5be9` (12,065,911 bytes); Webpack 5.91.0 production; 16 chunks, 181 root module entries, 177 unique module identifiers across root/chunk/nested, 394 visited records (not a count of distinct modules); 0 errors/warnings |
| Graph asset reconciliation | 53 native reported assets all present with exact sizes. Three extra non-script files are two related license texts and project.config.json. All 16 emitted JS/WXS scripts are named in graph asset list. 9 pages, 0 subpackages, 0 plugins in app.json. No positive filtered module count; positive auxiliary/related asset filters recorded. |
| Graph edge exceptions | Empty rendered custom-wrapper chunk advertises custom-wrapper.js but has size 0/no modules and is not emitted in the asset list or actual dist. comp chunk has size 0 and emitted comp.js; utils.wxs is an emitted, unchunked helper directly read. No assertion of completed final packaging or runtime behavior. |
| Reachability observation | No lodash-es, lodash/template, H5 package identifiers in parsed native module graph, including nested/chunk records; no lodash-es, lodash, lodash.template, taro-h5 or plugin-platform-h5 literals found in emitted relevant text assets. Literal scan alone is not proof; graph and actual asset reconciliation support scoped absence for this build. |

## Decision / exact remaining gate

No identified affected code in this isolated build, so do not force an upstream pin override, upgrade dependencies merely on the lock listing, or repeat this build/history. Reuse same build evidence within its verified scope. At final WeChat release packaging, bind exact production release source/lock/config/mode/toolchain and actual packaged module/asset identities (including extra generated/copied/prebuilt/WXS and subpackages if present), reconcile the empty chunk exception and changes versus this build, and reassess only affected changes/advisory conditions. If affected runtime code is identified, obtain a compatible upstream update and necessary targeted validation. No deployment or CI, real HTTP, release, G02 or other P0 acceptance. P0-22 OPEN / scoped evidence ready for independent review; no global gate changed.
