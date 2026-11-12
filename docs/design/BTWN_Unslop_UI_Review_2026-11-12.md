# BTWN UI refinement — Unslop design review
Date: 2026-11-12
Branch: design/unslop-btwn-20261112

Source method: [Unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky, CC BY 4.0.
This is a UI-only implementation of the publicly documented design methodology, not a bundled runtime dependency.

## Product and direction
- **Product**: 之间 · BTWN helps two people express separate viewpoints, discuss daily decisions and confirm outcomes together.
- **Character**: thoughtful, reassuring, deliberate.
- **World**: a quiet shared notebook rather than a courtroom or competition.
- **Moments**: on Home, the A/B views meet through one conversation line; in Love Bank, verified shared choices carry the visual emphasis.
- **Signature**: a fine joining line and a restrained dusty-rose action colour (#9B4D56).

## Audit
- Home: a blue-to-pink hero, glowing blue action, oversized decorative heart and uppercase tracked greeting.
- Invitation, decision and proposal: repeated blue/pink gradients and too many contrasting panel colours.
- Across pages: disconnected neutral ramps, corner sizes and typography weights, pastel fills and decorative heart prefixes.
- Some screens use inline Taro styles rather than SCSS; align these with the same neutral ramp without changing business logic.

## In scope
- Home layout and text presentation, pairing motif, truthful linked/unlinked/error states.
- Consistent warm neutral surfaces, consistent radii/spacing and a single action accent.
- SCSS styling for decisions, linking, invitations and proposal forms.
- Inline-style palette and label cleanup on remaining pages.
- Navigation remains in the same order; screens and functions remain accessible.

## Out of scope
- No API or database change.
- No authentication, polling, decision semantics, privacy or safety behaviour change.
- No addition of features (especially not V2 ideas such as cat court).
- No copying Unslop scripts into this repository; no generated images, paid services or animations.

## Validation still required
1. On Windows, run front-end build from frontend/ with npm.cmd run build:weapp.
2. In WeChat Developer Tools inspect home, linked/unlinked/error states, decision list including expansion, connection, invitations, independent proposal, recommendation, outcome, Love Bank and profile.
3. Check 320px-equivalent and standard phone widths; long Chinese headings and errors must wrap without clipping.
4. Re-test both iPhone and Android. The pre-existing Android white-screen incident from Step 26W.2 is unresolved; this UI work is not a fix and does not establish Android acceptance.
5. Existing native tab bar icon PNGs and the real brand logo are retained; inspect their colours against the new accent and update assets separately if necessary.
6. Do not merge until screenshots and real-device verification; do not touch local SQLite or production resources.

Attribution: Design method adapted from **Unslop**, © Damir Sokolovsky, https://github.com/heydamir/unslop (CC BY 4.0).
