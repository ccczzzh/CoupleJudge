'use strict';
// Candidate v0.1: sample legacy protocol, not the original project parser.
// Caller must first authorize data and route safety cases separately.
// Protocol: "Selected <id>: <label>\n<notice text>" or exact label at end.
function parseSavedResult(raw, options, ordinary) {
  const fallback = { kind: 'raw', text: raw };
  if (ordinary !== true || typeof raw !== 'string' || !Array.isArray(options)) return fallback;
  const m = /^Selected ([A-Za-z0-9_-]+): /.exec(raw);
  if (!m) return fallback;
  const matches = options.filter(o => o && o.id === m[1]);
  if (matches.length !== 1 || typeof matches[0].label !== 'string' || !matches[0].label.trim()) return fallback;
  const label = matches[0].label;
  const rest = raw.slice(m[0].length);
  if (!rest.startsWith(label)) return fallback;
  const suffix = rest.slice(label.length);
  if (suffix !== '' && !suffix.startsWith('\n')) return fallback;
  return { kind: 'selected', id: m[1], label, notice: suffix ? suffix.slice(1) : null };
}
module.exports = { parseSavedResult };
