# B4.9B6C-R1 — local HTTPS deployment validation

Date: 2026-11-26. Status: **LOCAL_RUNTIME_GATE PASS** (user-reported Windows execution, exit 0). This is a historical candidate validation, not standalone toolkit certification, public deployment or production approval.

- Script: [original R1](patches/b4_9b6c_https_r1.py), SHA256 `cdf7e286e4b37c9d31bfbebce8bc826028fa2056ddef8af67341ab392be9ca97`.
- Preconditions: previous B6B wire gate and exact Taro build verified; local Linux Docker; no ambient DB variables or residual test containers.
- PASS: exact supervised Linux image build and application hashes; isolated MySQL 8; backend without published port; supervised Uvicorn health; local HTTPS certificate validation and rejection of untrusted certificate; authorized requests and foreign denial with no-store/relationship headers; post-unlink/rebind denial; logout revocation; upstream failure no-store; owned network/container cleanup.
- Source, candidate and build unchanged. Backend image SHA256 `902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0`. Nginx image SHA256 `8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`.
- User's run ID: B4_9B6C_HTTPS_R1_20261126_170928_13e6f254. Local evidence remains under Testing/Runs; no raw logs, certificates or secrets imported.
- Not tested: live WeChat, real client UI cleanup, external network, production migration or production proxy. B6D-A confirmed local candidate/build/evidence presence and source AppID format only; build is not a real WeChat test package.
- G02_S2_P0_OPEN; V1_NO_GO. Do not reuse this script against real data or treat it as a generic production installer.
