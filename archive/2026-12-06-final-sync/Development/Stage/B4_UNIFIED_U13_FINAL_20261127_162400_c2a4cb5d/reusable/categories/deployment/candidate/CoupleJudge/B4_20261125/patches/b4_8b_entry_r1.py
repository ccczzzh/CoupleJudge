"""B4.8B supervised Uvicorn candidate; not production."""
import base64, hashlib, json, os, sys, shutil, subprocess, traceback, importlib.util
from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from concurrent.futures import ThreadPoolExecutor

def need(ok,msg):
    if not ok: raise RuntimeError('STOP: '+msg)
def say(s): print(s,flush=True)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(p): return {f.relative_to(p).as_posix():digest(f) for f in p.rglob('*') if f.is_file()}
def load(p):
    spec=importlib.util.spec_from_file_location('cj_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

PATCH = {'app/services/g01_send_supervisor_candidate.py': 'IiIiQjQuOEEgc2luZ2xlLXdvcmtlciBleHRlcm5hbCBzZW5kIHdhdGNoZG9nIGNhbmRpZGF0ZSwgbm90IGRlcGxveW1lbnQgd2lyaW5nLiIiIgppbXBvcnQgbXVsdGlwcm9jZXNzaW5nIGFzIG1wCmltcG9ydCBvcwppbXBvcnQgdGltZQppbXBvcnQgdXVpZAppbXBvcnQgdGhyZWFkaW5nCmltcG9ydCBzeXMKaW1wb3J0IHNpZ25hbAoKX2NoYW5uZWwgPSBOb25lCgoKZGVmIGluc3RhbGxlZCgpOgogICAgcmV0dXJuIF9jaGFubmVsIGlzIG5vdCBOb25lCgoKZGVmIGluc3RhbGxfY2hpbGQoY2hhbm5lbCk6CiAgICBnbG9iYWwgX2NoYW5uZWwKICAgIGlmIF9jaGFubmVsIGlzIG5vdCBOb25lOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignU3VwZXJ2aXNvciBhbHJlYWR5IGluc3RhbGxlZCcpCiAgICBfY2hhbm5lbCA9IGNoYW5uZWwKICAgICMgQSBzZWNvbmQgY29udGFpbm1lbnQgbGF5ZXIgZm9yIHBhcmVudCBkaXNhcHBlYXJhbmNlLiBEZXBsb3ltZW50IG11c3QKICAgICMgYWRkaXRpb25hbGx5IHVzZSBPUyBwcm9jZXNzLWdyb3VwL2NvbnRhaW5lciBjb250YWlubWVudC4KICAgIHBhcmVudCA9IG1wLnBhcmVudF9wcm9jZXNzKCkKICAgIGlmIHBhcmVudCBpcyBOb25lOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignTWlzc2luZyBwYXJlbnQgcHJvY2VzcycpCiAgICBkZWYgbW9uaXRvcl9wYXJlbnQoKToKICAgICAgICB3aGlsZSBwYXJlbnQuaXNfYWxpdmUoKToKICAgICAgICAgICAgdGltZS5zbGVlcCguMSkKICAgICAgICBvcy5fZXhpdCg3NCkKICAgIHRocmVhZGluZy5UaHJlYWQodGFyZ2V0PW1vbml0b3JfcGFyZW50LCBkYWVtb249VHJ1ZSkuc3RhcnQoKQoKCmRlZiBfZXhjaGFuZ2UobWVzc2FnZSk6CiAgICAjIE9ubHkgdGhlIGV2ZW50LWxvb3AgdGhyZWFkIGNhbGxzIHRoaXMgc3luY2hyb25vdXMgYm91bmRlZCBJUEMgaGFuZHNoYWtlLgogICAgdHJ5OgogICAgICAgIF9jaGFubmVsLnNlbmQobWVzc2FnZSkKICAgICAgICBpZiBub3QgX2NoYW5uZWwucG9sbCgyKSBvciBfY2hhbm5lbC5yZWN2KCkgIT0gKCdhY2snLCBtZXNzYWdlWzFdKToKICAgICAgICAgICAgb3MuX2V4aXQoNzMpCiAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICBvcy5fZXhpdCg3MykKCgpkZWYgYXJtKHNlY29uZHMpOgogICAgaWYgX2NoYW5uZWwgaXMgTm9uZToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoIlN1cGVydmlzb3IgcmVxdWlyZWQgYmVmb3JlIHByb3RlY3RlZCBzZW5kIikKICAgIGlmIG5vdCAwIDwgc2Vjb25kcyA8PSAxMDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ0ludmFsaWQgc2VuZCBsZWFzZScpCiAgICBsZWFzZSA9IHV1aWQudXVpZDQoKS5oZXgKICAgIF9leGNoYW5nZSgoJ2FybScsIGxlYXNlLCBmbG9hdChzZWNvbmRzKSkpCiAgICByZXR1cm4gbGVhc2UKCgpkZWYgZGlzYXJtKGxlYXNlKToKICAgIGlmIGxlYXNlIGlzIG5vdCBOb25lOgogICAgICAgIF9leGNoYW5nZSgoJ2RvbmUnLCBsZWFzZSkpCgoKZGVmIF9jaGlsZChjaGFubmVsLCB0YXJnZXQsIGFyZ3MsIHBhcmVudF9waWQpOgogICAgaWYgc3lzLnBsYXRmb3JtID09ICdsaW51eCc6CiAgICAgICAgIyBLZXJuZWwgY29udGFpbm1lbnQgZXZlbiB3aGVuIHRoZSB3b3JrZXIncyBQeXRob24gdGhyZWFkcyBjYW5ub3QgcnVuLgogICAgICAgIGltcG9ydCBjdHlwZXMKICAgICAgICBsaWJjID0gY3R5cGVzLkNETEwoTm9uZSwgdXNlX2Vycm5vPVRydWUpCiAgICAgICAgaWYgbGliYy5wcmN0bCgxLCBpbnQoc2lnbmFsLlNJR0tJTEwpLCAwLCAwLCAwKSAhPSAwOgogICAgICAgICAgICBvcy5fZXhpdCg3NCkKICAgICAgICBpZiBvcy5nZXRwcGlkKCkgIT0gcGFyZW50X3BpZDoKICAgICAgICAgICAgb3MuX2V4aXQoNzQpCiAgICBpbnN0YWxsX2NoaWxkKGNoYW5uZWwpCiAgICB0cnk6CiAgICAgICAgdGFyZ2V0KCphcmdzKQogICAgZmluYWxseToKICAgICAgICBjaGFubmVsLmNsb3NlKCkKCgpkZWYgc3VwZXJ2aXNlKHRhcmdldCwgYXJncz0oKSwgKiwgZ3JhY2U9Ljc1LCBsaWZldGltZT00NSwgb2JzZXJ2ZXI9Tm9uZSwgb25fc3RhcnQ9Tm9uZSk6CiAgICAiIiJPd24gZXhhY3RseSBvbmUgc3Bhd25lZCBjaGlsZC4gTm8gYXV0b21hdGljIHJlc3RhcnQuIE9ic2VydmVyIGlzIHRlc3Qtb25seS4KCiAgICBBQ0sgcHJlY2VkZXMgZG93bnN0cmVhbSBzZW5kLiBQYXJlbnQgdXNlcyBpdHMgb3duIG1vbm90b25pYyBjbG9jaywgbmV2ZXIgYQogICAgY2hpbGQgdGltZXN0YW1wLiBObyByZW5ld2FsLiBBbnkgZXhwaXJlZCBsZWFzZSB0ZXJtaW5hdGVzIHRoZSB3aG9sZSB3b3JrZXIuCiAgICAiIiIKICAgIGlmIG5vdCAwIDwgZ3JhY2UgPD0gMiBvciAobGlmZXRpbWUgaXMgbm90IE5vbmUgYW5kIG5vdCAwIDwgbGlmZXRpbWUgPD0gMzYwMCk6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcignSW52YWxpZCB3YXRjaGRvZyBwb2xpY3knKQogICAgY3R4ID0gbXAuZ2V0X2NvbnRleHQoJ3NwYXduJykKICAgIHBhcmVudCwgY2hpbGQgPSBjdHguUGlwZShkdXBsZXg9VHJ1ZSkKICAgIHByb2MgPSBjdHguUHJvY2Vzcyh0YXJnZXQ9X2NoaWxkLCBhcmdzPShjaGlsZCwgdGFyZ2V0LCB0dXBsZShhcmdzKSwgb3MuZ2V0cGlkKCkpKQogICAgbGVhc2VzID0ge307IGFybWVkID0gZG9uZSA9IDA7IHJlYXNvbiA9IE5vbmUKICAgIHN0YXJ0ZWQgPSB0aW1lLm1vbm90b25pYygpOyBwcm9jLnN0YXJ0KCk7IGNoaWxkLmNsb3NlKCkKICAgIHRyeToKICAgICAgICBpZiBvbl9zdGFydCBpcyBub3QgTm9uZTogb25fc3RhcnQocHJvYy5waWQpCiAgICAgICAgd2hpbGUgVHJ1ZToKICAgICAgICAgICAgbm93ID0gdGltZS5tb25vdG9uaWMoKQogICAgICAgICAgICBpZiBhbnkobm93ID49IGQgZm9yIGQgaW4gbGVhc2VzLnZhbHVlcygpKToKICAgICAgICAgICAgICAgIHJlYXNvbiA9ICdzZW5kX2xlYXNlX2V4cGlyZWQnOyBicmVhawogICAgICAgICAgICBpZiBsaWZldGltZSBpcyBub3QgTm9uZSBhbmQgbm93LXN0YXJ0ZWQgPj0gbGlmZXRpbWU6CiAgICAgICAgICAgICAgICByZWFzb24gPSAnd29ya2VyX2xpZmV0aW1lX2V4cGlyZWQnOyBicmVhawogICAgICAgICAgICBpZiBwYXJlbnQucG9sbCguMDI1KToKICAgICAgICAgICAgICAgIHRyeTogbXNnID0gcGFyZW50LnJlY3YoKQogICAgICAgICAgICAgICAgZXhjZXB0IChFT0ZFcnJvciwgT1NFcnJvcik6CiAgICAgICAgICAgICAgICAgICAgIyBFT0YgYWxvbmUgaXMgbm90IHByb29mIHRoYXQgdGhlIGNoaWxkIGhhcyBleGl0ZWQuCiAgICAgICAgICAgICAgICAgICAgcHJvYy5qb2luKDIgaWYgbm90IGxlYXNlcyBlbHNlIDApCiAgICAgICAgICAgICAgICAgICAgcmVhc29uID0gJ2NoaWxkX2V4aXQnIGlmIG5vdCBwcm9jLmlzX2FsaXZlKCkgYW5kIG5vdCBsZWFzZXMgYW5kIHByb2MuZXhpdGNvZGUgPT0gMCBlbHNlICdjb250cm9sX2NoYW5uZWxfbG9zdCcKICAgICAgICAgICAgICAgICAgICBicmVhawogICAgICAgICAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UobXNnLCB0dXBsZSkgb3IgbGVuKG1zZykgbm90IGluICgyLDMpOgogICAgICAgICAgICAgICAgICAgIHJlYXNvbiA9ICdpbnZhbGlkX2NvbnRyb2xfbWVzc2FnZSc7IGJyZWFrCiAgICAgICAgICAgICAgICBvcCwgaWRlbnQgPSBtc2dbOjJdCiAgICAgICAgICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShpZGVudCxzdHIpIG9yIGxlbihpZGVudCkhPTMyOgogICAgICAgICAgICAgICAgICAgIHJlYXNvbiA9ICdpbnZhbGlkX2NvbnRyb2xfbWVzc2FnZSc7IGJyZWFrCiAgICAgICAgICAgICAgICBpZiBvcD09J2FybScgYW5kIGxlbihtc2cpPT0zIGFuZCBpZGVudCBub3QgaW4gbGVhc2VzIGFuZCB0eXBlKG1zZ1syXSkgaXMgZmxvYXQgYW5kIDA8bXNnWzJdPD0xMCBhbmQgbGVuKGxlYXNlcyk8NDA5NjoKICAgICAgICAgICAgICAgICAgICBsZWFzZXNbaWRlbnRdID0gdGltZS5tb25vdG9uaWMoKSttc2dbMl0rZ3JhY2U7IGFybWVkKz0xCiAgICAgICAgICAgICAgICBlbGlmIG9wPT0nZG9uZScgYW5kIGxlbihtc2cpPT0yIGFuZCBpZGVudCBpbiBsZWFzZXM6CiAgICAgICAgICAgICAgICAgICAgIyBOZXZlciBhY2NlcHQgYSBsYXRlIGRpc2FybSBhcyBzdWNjZXNzLgogICAgICAgICAgICAgICAgICAgIGlmIHRpbWUubW9ub3RvbmljKCkgPj0gbGVhc2VzW2lkZW50XToKICAgICAgICAgICAgICAgICAgICAgICAgcmVhc29uPSdzZW5kX2xlYXNlX2V4cGlyZWQnO2JyZWFrCiAgICAgICAgICAgICAgICAgICAgZGVsIGxlYXNlc1tpZGVudF07ZG9uZSs9MQogICAgICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgICAgICByZWFzb249J2ludmFsaWRfY29udHJvbF9tZXNzYWdlJzticmVhawogICAgICAgICAgICAgICAgcGFyZW50LnNlbmQoKCdhY2snLGlkZW50KSkKICAgICAgICAgICAgICAgIGlmIG9ic2VydmVyIGlzIG5vdCBOb25lOm9ic2VydmVyKG9wLGFybWVkLGRvbmUpCiAgICAgICAgICAgIGVsaWYgbm90IHByb2MuaXNfYWxpdmUoKToKICAgICAgICAgICAgICAgIHJlYXNvbj0nY2hpbGRfZXhpdCcgaWYgbm90IGxlYXNlcyBhbmQgcHJvYy5leGl0Y29kZT09MCBlbHNlICd1bmV4cGVjdGVkX2NoaWxkX2V4aXQnO2JyZWFrCiAgICBmaW5hbGx5OgogICAgICAgIGlmIHByb2MuaXNfYWxpdmUoKToKICAgICAgICAgICAgcHJvYy5raWxsKCkKICAgICAgICBwcm9jLmpvaW4oNSkKICAgICAgICBwYXJlbnQuY2xvc2UoKQogICAgICAgIGlmIHByb2MuaXNfYWxpdmUoKTpyYWlzZSBSdW50aW1lRXJyb3IoJ1dvcmtlciB0ZXJtaW5hdGlvbiBub3QgY29uZmlybWVkJykKICAgIHJldHVybiBkaWN0KHJlYXNvbj1yZWFzb24sZXhpdGNvZGU9cHJvYy5leGl0Y29kZSxhcm1lZD1hcm1lZCxjb21wbGV0ZWQ9ZG9uZSx3b3JrZXJfZGVhZD1ub3QgcHJvYy5pc19hbGl2ZSgpKQo=', 'app/main.py': 'IiIiQjQuNUIgcmVzdHJpY3RlZCBmdWxsIGFwcGxpY2F0aW9uIGNhbmRpZGF0ZS4gTk9UIGEgcmVsZWFzZSBlbnRyeXBvaW50LiIiIgpmcm9tIGZhc3RhcGkgaW1wb3J0IEZhc3RBUEkKZnJvbSBhcHAuc2VydmljZXMuZzAxX3NlbmRfc3VwZXJ2aXNvcl9jYW5kaWRhdGUgaW1wb3J0IGluc3RhbGxlZApmcm9tIGZhc3RhcGkucmVzcG9uc2VzIGltcG9ydCBKU09OUmVzcG9uc2UKZnJvbSBhcHAuZGF0YWJhc2UgaW1wb3J0IF9zZXNzaW9uX2ZhY3RvcnkKZnJvbSBhcHAuc2VydmljZXMuZzAxX3VubGlua19ib3VuZGFyeV9jYW5kaWRhdGUgaW1wb3J0IFVubGlua0JvdW5kYXJ5LCB1bmxpbmtfcm91dGUKZnJvbSBhcHAuc2VydmljZXMuZzAxX2FjY291bnRfaW52aXRlX2JvdW5kYXJ5X2NhbmRpZGF0ZSBpbXBvcnQgQWNjb3VudEludml0ZUJvdW5kYXJ5LCBhY2NvdW50X3JvdXRlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9idXNpbmVzc193cml0ZV9zYWZlX3NlbmRfY2FuZGlkYXRlIGltcG9ydCBCdXNpbmVzc1dyaXRlU2FmZVNlbmQsIHdyaXRlX3JvdXRlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9wcml2YXRlX2dldF9yZWdpc3RyeV9jYW5kaWRhdGUgaW1wb3J0IHJvdXRlX2Zvcgpmcm9tIGFwcC5zZXJ2aWNlcy5nMDFfY291cGxlX21lX3NhZmVfc2VuZF9jYW5kaWRhdGUgaW1wb3J0IENvdXBsZU1lU2FmZVNlbmRDYW5kaWRhdGUKZnJvbSBhcHAuYXBpLmF1dGggaW1wb3J0IHJvdXRlciBhcyBhdXRoX3JvdXRlcgpmcm9tIGFwcC5hcGkuY291cGxlcyBpbXBvcnQgcm91dGVyIGFzIGNvdXBsZXNfcm91dGVyCmZyb20gYXBwLmFwaS5kZWNpc2lvbnMgaW1wb3J0IHJvdXRlciBhcyBkZWNpc2lvbnNfcm91dGVyCmZyb20gYXBwLmFwaS5vdXRjb21lcyBpbXBvcnQgcm91dGVyIGFzIG91dGNvbWVzX3JvdXRlcgpmcm9tIGFwcC5hcGkub3V0Y29tZV9yZXZpZXdzIGltcG9ydCByb3V0ZXIgYXMgb3V0Y29tZV9yZXZpZXdzX3JvdXRlcgpmcm9tIGFwcC5hcGkub3V0Y29tZV9yZXZpc2lvbnMgaW1wb3J0IHJvdXRlciBhcyBvdXRjb21lX3JldmlzaW9uc19yb3V0ZXIKZnJvbSBhcHAuYXBpLmxvdmVfYmFuayBpbXBvcnQgcm91dGVyIGFzIGxvdmVfYmFua19yb3V0ZXIKZnJvbSBhcHAuYXBpLnJlY29tbWVuZGF0aW9ucyBpbXBvcnQgcm91dGVyIGFzIHJlY29tbWVuZGF0aW9uc19yb3V0ZXIKZnJvbSBhcHAuYXBpLmRlY2lzaW9uX2NvbnN0cmFpbnRzIGltcG9ydCByb3V0ZXIgYXMgY29uc3RyYWludF9yb3V0ZXIKZnJvbSBhcHAuYXBpLmRlY2lzaW9uX2ludml0YXRpb25zIGltcG9ydCByb3V0ZXIgYXMgaW52aXRhdGlvbl9yb3V0ZXIKZnJvbSBhcHAuYXBpLmcwMV91bmxpbmtfY2FuZGlkYXRlIGltcG9ydCByb3V0ZXIgYXMgdW5saW5rX3JvdXRlcgoKY2xhc3MgUmVzdHJpY3RlZFNhZmVTZW5kQm91bmRhcnk6CiAgICBkZWYgX19pbml0X18oc2VsZiwgYXBwKToKICAgICAgICBzZWxmLmFwcCA9IGFwcAogICAgICAgIHNlbGYudW5saW5rX2d1YXJkID0gVW5saW5rQm91bmRhcnkobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSkKICAgICAgICBzZWxmLmFjY291bnRfZ3VhcmQgPSBBY2NvdW50SW52aXRlQm91bmRhcnkobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSkKICAgICAgICBzZWxmLndyaXRlX2d1YXJkID0gQnVzaW5lc3NXcml0ZVNhZmVTZW5kKGxhbWJkYTogX3Nlc3Npb25fZmFjdG9yeSgpKCkpCiAgICAgICAgc2VsZi5ndWFyZCA9IENvdXBsZU1lU2FmZVNlbmRDYW5kaWRhdGUobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSwgc2VuZF93aW5kb3dfc2Vjb25kcz04KQoKICAgIGFzeW5jIGRlZiBfX2NhbGxfXyhzZWxmLCBzY29wZSwgcmVjZWl2ZSwgc2VuZCk6CiAgICAgICAga2luZCA9IHNjb3BlLmdldCgndHlwZScpCiAgICAgICAgaWYgbm90IGluc3RhbGxlZCgpOgogICAgICAgICAgICBpZiBraW5kID09ICdsaWZlc3Bhbic6CiAgICAgICAgICAgICAgICBldmVudCA9IGF3YWl0IHJlY2VpdmUoKQogICAgICAgICAgICAgICAgaWYgZXZlbnRbJ3R5cGUnXSA9PSAnbGlmZXNwYW4uc3RhcnR1cCc6CiAgICAgICAgICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbmQoeyd0eXBlJzonbGlmZXNwYW4uc3RhcnR1cC5mYWlsZWQnLCdtZXNzYWdlJzonU3VwZXJ2aXNvciByZXF1aXJlZCd9KQogICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdTdXBlcnZpc29yIHJlcXVpcmVkJykKICAgICAgICAgICAgaWYga2luZCA9PSAnaHR0cCc6CiAgICAgICAgICAgICAgICByZXR1cm4gYXdhaXQgSlNPTlJlc3BvbnNlKHsnZGV0YWlsJzonVW5hdmFpbGFibGUnfSxzdGF0dXNfY29kZT01MDMsaGVhZGVycz17J0NhY2hlLUNvbnRyb2wnOiduby1zdG9yZSd9KShzY29wZSxyZWNlaXZlLHNlbmQpCiAgICAgICAgICAgIGlmIGtpbmQgPT0gJ3dlYnNvY2tldCc6CiAgICAgICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VuZCh7J3R5cGUnOid3ZWJzb2NrZXQuY2xvc2UnLCdjb2RlJzoxMDA4fSkKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdTdXBlcnZpc29yIHJlcXVpcmVkJykKICAgICAgICBpZiBraW5kID09ICdsaWZlc3Bhbic6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLmFwcChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBpZiBraW5kID09ICd3ZWJzb2NrZXQnOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VuZCh7J3R5cGUnOid3ZWJzb2NrZXQuY2xvc2UnLCdjb2RlJzoxMDA4fSkKICAgICAgICBpZiBraW5kICE9ICdodHRwJzoKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdVbnN1cHBvcnRlZCBzY29wZScpCiAgICAgICAgcGF0aCA9IHNjb3BlLmdldCgncGF0aCcpCiAgICAgICAgcmF3ID0gc2NvcGUuZ2V0KCdyYXdfcGF0aCcpCiAgICAgICAgZXhhY3QgPSBub3Qgc2NvcGUuZ2V0KCdyb290X3BhdGgnKSBhbmQgc2NvcGUuZ2V0KCdtZXRob2QnKSA9PSAnR0VUJwogICAgICAgIGlmIHVubGlua19yb3V0ZShzY29wZSkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLnVubGlua19ndWFyZChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBpZiBhY2NvdW50X3JvdXRlKHNjb3BlKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbGYuYWNjb3VudF9ndWFyZChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBpZiB3cml0ZV9yb3V0ZShzY29wZSkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLndyaXRlX2d1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIHJvdXRlX2ZvcihzY29wZSkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLmd1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIGV4YWN0IGFuZCBwYXRoID09ICcvaGVhbHRoJyBhbmQgcmF3IGluIChOb25lLGInL2hlYWx0aCcpOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VsZi5hcHAoc2NvcGUsIHJlY2VpdmUsIHNlbmQpCiAgICAgICAgcmV0dXJuIGF3YWl0IEpTT05SZXNwb25zZSh7J2RldGFpbCc6J1VuYXZhaWxhYmxlJ30sc3RhdHVzX2NvZGU9NDA0LGhlYWRlcnM9eydDYWNoZS1Db250cm9sJzonbm8tc3RvcmUnfSkoc2NvcGUscmVjZWl2ZSxzZW5kKQoKYXBwID0gRmFzdEFQSSh0aXRsZT0nQ291cGxlSnVkZ2UgcmVzdHJpY3RlZCBCNC41QiBjYW5kaWRhdGUnLGRvY3NfdXJsPU5vbmUscmVkb2NfdXJsPU5vbmUsb3BlbmFwaV91cmw9Tm9uZSkKZm9yIHJvdXRlciBpbiAoYXV0aF9yb3V0ZXIsY291cGxlc19yb3V0ZXIsZGVjaXNpb25zX3JvdXRlcixvdXRjb21lc19yb3V0ZXIsb3V0Y29tZV9yZXZpZXdzX3JvdXRlcixvdXRjb21lX3JldmlzaW9uc19yb3V0ZXIsbG92ZV9iYW5rX3JvdXRlcixyZWNvbW1lbmRhdGlvbnNfcm91dGVyLGNvbnN0cmFpbnRfcm91dGVyLGludml0YXRpb25fcm91dGVyLHVubGlua19yb3V0ZXIpOgogICAgYXBwLmluY2x1ZGVfcm91dGVyKHJvdXRlcixwcmVmaXg9Jy9hcGkvdjEnKQoKQGFwcC5nZXQoJy9oZWFsdGgnKQpkZWYgaGVhbHRoKCk6CiAgICByZXR1cm4geydzdGF0dXMnOidvaycsJ3BoYXNlJzonQjQuOEItc3VwZXJ2aXNlZCcsJ3JlbGVhc2VfcmVhZHknOkZhbHNlfQoKIyBOZXZlciByb3V0ZSBhIHByaXZhdGUgcmVxdWVzdCB0aHJvdWdoIHRoZSByZWd1bGFyIEZhc3RBUEkgc2VyaWFsaXplci4KYXBwLmFkZF9taWRkbGV3YXJlKFJlc3RyaWN0ZWRTYWZlU2VuZEJvdW5kYXJ5KQo=', 'app/supervised_entry.py': 'IiIiU2luZ2xlLXdvcmtlciBzdXBlcnZpc2VkIFV2aWNvcm4gZGVwbG95bWVudCBjYW5kaWRhdGU7IG5vIHNjaGVtYSBtaWdyYXRpb24uIiIiCmltcG9ydCBhcmdwYXJzZQppbXBvcnQgb3MKaW1wb3J0IHNpZ25hbAppbXBvcnQgc3lzCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9zZW5kX3N1cGVydmlzb3JfY2FuZGlkYXRlIGltcG9ydCBpbnN0YWxsZWQsIHN1cGVydmlzZQoKCmRlZiBzZXJ2ZShob3N0LCBwb3J0KToKICAgIGlmIG5vdCBpbnN0YWxsZWQoKToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ1N1cGVydmlzb3IgcmVxdWlyZWQnKQogICAgaW1wb3J0IHV2aWNvcm4KICAgICMgTm8gcmVsb2FkLCBtdWx0aXdvcmtlciBtYW5hZ2VyLCBwcm94eSB0cnVzdCBvciB3ZWJzb2NrZXQgdHJhbnNwb3J0LgogICAgdXZpY29ybi5ydW4oJ2FwcC5tYWluOmFwcCcsIGhvc3Q9aG9zdCwgcG9ydD1wb3J0LCB3b3JrZXJzPTEsIHJlbG9hZD1GYWxzZSwKICAgICAgICAgICAgICAgIHByb3h5X2hlYWRlcnM9RmFsc2UsIGxpZmVzcGFuPSdvbicsIHdzPSdub25lJywgYWNjZXNzX2xvZz1GYWxzZSwKICAgICAgICAgICAgICAgIGxvZ19sZXZlbD0nd2FybmluZycsIHRpbWVvdXRfZ3JhY2VmdWxfc2h1dGRvd249MikKCgpkZWYgbWFpbigpOgogICAgcGFyc2VyID0gYXJncGFyc2UuQXJndW1lbnRQYXJzZXIoKQogICAgcGFyc2VyLmFkZF9hcmd1bWVudCgnLS1jYW5kaWRhdGUtbG9vcGJhY2snLCBhY3Rpb249J3N0b3JlX3RydWUnKQogICAgcGFyc2VyLmFkZF9hcmd1bWVudCgnLS1wb3J0JywgdHlwZT1pbnQsIGRlZmF1bHQ9ODAwMCkKICAgIGFyZ3MgPSBwYXJzZXIucGFyc2VfYXJncygpCiAgICBpZiBub3QgMSA8PSBhcmdzLnBvcnQgPD0gNjU1MzU6CiAgICAgICAgcGFyc2VyLmVycm9yKCdJbnZhbGlkIHBvcnQnKQogICAgZnJvbSBzcWxhbGNoZW15LmVuZ2luZSBpbXBvcnQgbWFrZV91cmwKICAgIHVybCA9IG9zLmdldGVudignQ09VUExFSlVER0VfREFUQUJBU0VfVVJMJywnJykKICAgIGlmIGFyZ3MuY2FuZGlkYXRlX2xvb3BiYWNrOgogICAgICAgIGlmIHVybDoKICAgICAgICAgICAgdSA9IG1ha2VfdXJsKHVybCkKICAgICAgICAgICAgaWYgdS5kcml2ZXJuYW1lICE9ICdteXNxbCtweW15c3FsJyBvciB1Lmhvc3QgIT0gJzEyNy4wLjAuMScgb3IgdS5kYXRhYmFzZSAhPSAnYnR3bl9iNF9zeW50aGV0aWMnOgogICAgICAgICAgICAgICAgcGFyc2VyLmVycm9yKCdPbmx5IG93bmVkIHN5bnRoZXRpYyBsb29wYmFjayBNeVNRTCBhbGxvd2VkJykKICAgICAgICBob3N0ID0gJzEyNy4wLjAuMScKICAgIGVsc2U6CiAgICAgICAgaWYgc3lzLnBsYXRmb3JtICE9ICdsaW51eCc6CiAgICAgICAgICAgIHBhcnNlci5lcnJvcignRGVwbG95bWVudCBjYW5kaWRhdGUgcmVxdWlyZXMgTGludXggY29udGFpbm1lbnQnKQogICAgICAgIGlmIG5vdCB1cmwgb3IgbWFrZV91cmwodXJsKS5kcml2ZXJuYW1lICE9ICdteXNxbCtweW15c3FsJzoKICAgICAgICAgICAgcGFyc2VyLmVycm9yKCdFeHBsaWNpdCBNeVNRTCBjb25maWd1cmF0aW9uIHJlcXVpcmVkJykKICAgICAgICBob3N0ID0gJzAuMC4wLjAnCiAgICAjIFBhcmVudCBvd25zIHdvcmtlciBhbmQga2lsbHMvam9pbnMgaXQgb24gYSBzZXJ2aWNlIHN0b3AuIE5vIGF1dG9tYXRpYyByZXN0YXJ0LgogICAgZGVmIHN0b3Aoc2lnbnVtLCBmcmFtZSk6CiAgICAgICAgcmFpc2UgU3lzdGVtRXhpdCgxMjggKyBzaWdudW0pCiAgICBzaWduYWwuc2lnbmFsKHNpZ25hbC5TSUdURVJNLCBzdG9wKQogICAgc2lnbmFsLnNpZ25hbChzaWduYWwuU0lHSU5ULCBzdG9wKQogICAgcmVzdWx0ID0gc3VwZXJ2aXNlKHNlcnZlLCAoaG9zdCxhcmdzLnBvcnQpLCBsaWZldGltZT1Ob25lLAogICAgICAgICAgICAgICAgICAgICAgIG9uX3N0YXJ0PWxhbWJkYSBwaWQ6cHJpbnQoJ1NVUEVSVklTRURfV09SS0VSX1BJRDonLHBpZCxmbHVzaD1UcnVlKSkKICAgIHByaW50KCdTVVBFUlZJU09SX0VYSVQ6JyxyZXN1bHRbJ3JlYXNvbiddLGZsdXNoPVRydWUpCiAgICByZXR1cm4gMCBpZiByZXN1bHRbJ3JlYXNvbiddPT0nY2hpbGRfZXhpdCcgZWxzZSA3MAoKCmlmIF9fbmFtZV9fID09ICdfX21haW5fXyc6CiAgICByYWlzZSBTeXN0ZW1FeGl0KG1haW4oKSkK', 'Dockerfile.supervised-candidate': 'RlJPTSBweXRob246My4xMy1zbGltCkVOViBQWVRIT05ET05UV1JJVEVCWVRFQ09ERT0xIFBZVEhPTlVOQlVGRkVSRUQ9MQpXT1JLRElSIC9hcHAKQ09QWSByZXF1aXJlbWVudHMudHh0IHJlcXVpcmVtZW50cy1teXNxbC50eHQgLi8KUlVOIHB5dGhvbiAtbSBwaXAgaW5zdGFsbCAtLW5vLWNhY2hlLWRpciAtciByZXF1aXJlbWVudHMtbXlzcWwudHh0ClJVTiB1c2VyYWRkIC0tY3JlYXRlLWhvbWUgLS11aWQgMTAwMDEgYXBwdXNlcgpDT1BZIC0tY2hvd249YXBwdXNlcjphcHB1c2VyIGFwcCAuL2FwcApVU0VSIGFwcHVzZXIKRVhQT1NFIDgwMDAKQ01EIFsicHl0aG9uIiwgIi1tIiwgImFwcC5zdXBlcnZpc2VkX2VudHJ5IiwgIi0tcG9ydCIsICI4MDAwIl0K'}

def patch(b):
    for k,v in PATCH.items():
        f=b/k
        f.write_bytes(base64.b64decode(v))
    for f in b.rglob('*.py'):compile(f.read_bytes(),str(f),'exec')

def free_port():
    import socket
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]


def start_server(b,run,site,vendor,name,url=None):
    port=free_port();log=run/(name+'.log')
    env=dict(os.environ);env.pop('COUPLEJUDGE_DATABASE_URL',None)
    if url:env['COUPLEJUDGE_DATABASE_URL']=url
    code='import sys;sys.path[:0]='+repr([str(b),str(site),str(vendor)])+';from app.supervised_entry import main;raise SystemExit(main())'
    with log.open('wb') as f:
        proc=subprocess.Popen([sys.executable,'-I','-B','-u','-c',code,'--candidate-loopback','--port',str(port)],cwd=run,env=env,stdout=f,stderr=subprocess.STDOUT)
    return proc,port,log


def ready(proc,port,log):
    import time,re,httpx
    deadline=time.monotonic()+25
    while time.monotonic()<deadline and proc.poll() is None:
        try:
            r=httpx.get(f'http://127.0.0.1:{port}/health',timeout=.5,trust_env=False)
            match=re.search(r'^SUPERVISED_WORKER_PID: (\d+)$',log.read_text(errors='replace'),re.M)
            if r.status_code==200 and r.json().get('phase')=='B4.8B-supervised' and match:return int(match.group(1))
        except (httpx.HTTPError,ValueError):pass
        time.sleep(.1)
    raise RuntimeError('STOP: supervised health not ready; inspect '+log.name)


def stop_parent(proc):
    if proc.poll() is None:proc.kill()
    proc.wait(timeout=10)


def death_check(pid):
    # Obtain the process handle before killing the parent; no PID-reuse ambiguity on Windows.
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        k=ctypes.WinDLL('kernel32',use_last_error=True)
        k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
        k.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];k.WaitForSingleObject.restype=wintypes.DWORD
        k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
        h=k.OpenProcess(0x00100000,False,pid);need(bool(h),'cannot open owned worker handle')
        def wait():
            try:return k.WaitForSingleObject(h,10000)==0
            finally:k.CloseHandle(h)
        return wait
    import time
    path=Path('/proc')/str(pid)/'stat'
    need(path.is_file(),'owned worker missing before parent stop')
    def wait():
        end=time.monotonic()+10
        while time.monotonic()<end:
            try:
                if path.read_text().rsplit(')',1)[1].split()[0]=='Z':return True
            except FileNotFoundError:return True
            time.sleep(.1)
        return False
    return wait


def local_entry(b,run,site,vendor):
    import asyncio,httpx
    from app.main import app
    from app.services.g01_send_supervisor_candidate import arm
    try:arm(.1)
    except RuntimeError:pass
    else:raise RuntimeError('STOP: uninstalled managed send allowed')
    async def direct():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
            for path in ('/health','/api/v1/couples/me'):
                need((await c.get(path)).status_code==503,'direct HTTP bypass')
        sent=[]
        async def receive():return {'type':'lifespan.startup'}
        async def send(m):sent.append(m)
        await app({'type':'lifespan','asgi':{'version':'3.0','spec_version':'2.0'}},receive,send)
        need(len(sent)==1 and sent[0]['type']=='lifespan.startup.failed','direct startup bypass')
    asyncio.run(direct());say('PASS: DIRECT_MAIN_AND_UNSUPERVISED_SEND_REJECTED')
    proc,port,log=start_server(b,run,site,vendor,'local_supervised')
    try:
        pid=ready(proc,port,log);check=death_check(pid)
        say('PASS: SUPERVISED_UVICORN_LOOPBACK_HEALTH')
        stop_parent(proc);need(check(),'worker did not exit after parent death')
        say('PASS: SUPERVISOR_PARENT_DEATH_WORKER_EXIT_CONFIRMED')
    finally:stop_parent(proc)


def mysql_exercise(engine,b,migrate,run,site,vendor):
    import httpx
    from sqlalchemy.orm import sessionmaker
    from app.models import User,AuthSession,Couple,CurrentCoupleMembership
    from app.services.couple_linking import create_couple_invite,accept_couple_invite
    from app.services.g01_mysql_f02_stage_v1 import mysql_f02_single_user_scope,mysql_f02_accept_scope
    from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
    from app.services.couple_unlink import safety_exit
    need(engine.url.host=='127.0.0.1' and engine.url.database=='btwn_b4_synthetic','not owned test DB')
    migrate(engine,b)
    factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    uid=lambda i:UUID(int=i)
    token=uuid4().hex+uuid4().hex[:11];now=datetime.now(timezone.utc).replace(tzinfo=None)
    with factory.begin() as db:
        for i in (1,2):db.add(User(user_id=uid(i),user_name='synthetic',wechat_openid='b48b-'+str(i),role='user',is_couple_linked=False,long_distance=False))
        db.flush();db.add(AuthSession(user_id=uid(1),token_hash=hashlib.sha256(token.encode()).hexdigest(),created_at=now,expires_at=now+timedelta(hours=1)))
    with factory() as db:
        with mysql_f02_single_user_scope(db,uid(1),'create'):code=create_couple_invite(db,inviter_user_id=uid(1),ttl_minutes=30)
    with factory() as db:
        with mysql_f02_accept_scope(db,uid(1),uid(2)):cid=accept_couple_invite(db,code=code,acceptor_user_id=uid(2)).couple_id
    proc,port,log=start_server(b,run,site,vendor,'mysql_supervised',engine.url.render_as_string(hide_password=False))
    try:
        pid=ready(proc,port,log);check=death_check(pid)
        with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False,timeout=12) as c:
            path='/api/v1/couples/me';headers={'Authorization':'Bearer '+token}
            need(c.get(path).status_code==401,'unauthenticated GET')
            response=c.get(path,headers=headers);need(response.status_code==200 and response.json().get('couple_id')==str(cid),'supervised private GET')
            need(response.headers.get('Cache-Control')=='no-store','cache policy')
            say('PASS: MYSQL_SUPERVISED_UVICORN_PRIVATE_GET')
            with factory() as db:
                with mysql_unlink_write_scope(db,uid(2)):
                    result=safety_exit(db,actor=uid(2),idempotency_key=uuid4().hex,confirm=True);need(result.status=='unlinked','unlink result')
            need(c.get(path,headers=headers).status_code==404,'post-unlink GET')
            say('PASS: MYSQL_SUPERVISED_UVICORN_POST_UNLINK_404')
        stop_parent(proc);need(check(),'mysql worker did not exit after parent death')
        say('PASS: MYSQL_SUPERVISED_UVICORN_PARENT_DEATH_WORKER_EXIT')
    finally:stop_parent(proc)

def main():
    root,site,vendor=[Path(x).resolve(strict=True) for x in sys.argv[1:4]]
    need(not any(os.getenv(k) for k in ('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH','CJ_B4_CLI_URL','CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE')),'ambient database configuration')
    source=root/'Development/Stage/B4_4B1_WRITE_R1_20261125_214448_9e73ab2a'
    prior=root/'Testing/Runs/B4_4B1_WRITE_R1_20261125_214448_9e73ab2a'
    gate=json.loads((prior/'b4_4b1_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_write_passed','mysql_write_passed','source_unchanged','candidate_unchanged','container_removed')) and gate.get('production_migration_applied') is False,'previous write gate')
    prevfile=prior/'b4_4b1_write_r1.py';need(digest(prevfile)=='30d75fc9a9c99cf4793ad7ae2300de559a8dd6b3e1765d37a1828d56a6a26564','previous write runner hash');priorpatch=load(prevfile)
    cli=root/'Development/Stage/B4_3C2B_CLI_R1_20261125_213717_bb32f156'
    r2=root/'Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01'
    prev=root/'Testing/Runs/B4_4A_F02_R1_20261125_214059_ea106452'
    evidence=json.loads((prev/'b4_4a_result.json').read_text(encoding='utf-8-sig'));need(all(evidence.get(k) is True for k in ('sqlite_f02_passed','mysql_f02_passed','container_removed','source_unchanged','candidate_unchanged')) and evidence.get('production_migration_applied') is False,'prior F02 gate')
    f02file=prev/'b4_4a_f02_r1.py';need(digest(f02file)=='dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6','F02 runner hash');f02=load(f02file)
    for name,h in f02.OWNER_HASHES.items():need(digest(r2/name)==h,'R2 component mismatch: '+name)
    baseline={**json.loads((r2/'baseline.json').read_text()),**json.loads((r2/'changes.json').read_text())}
    need(len(baseline)==62 and manifest(r2/'backend')==baseline,'R2 baseline mismatch')
    original_cli=manifest(cli/'backend');need(original_cli==json.loads((cli/'cli_manifest.json').read_text()),'CLI manifest mismatch');need(all(original_cli.get(k)==v for k,v in baseline.items()),'CLI baseline mismatch')
    for k,v in f02.EXTRA_HASHES.items():need(original_cli.get(k)==v,'CLI addition mismatch: '+k)
    need(set(original_cli)==set(baseline)|set(f02.EXTRA_HASHES)|set(f02.CONFIG_HASHES),'unexpected CLI files')
    def blob(data):return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
    for k,v in f02.CONFIG_HASHES.items():
        data=(cli/'backend'/k).read_bytes();need(blob(data)==v or blob(data.replace(b'\r\n',b'\n'))==v,'CLI config mismatch: '+k)
    expected={**original_cli,**{k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in f02.PATCH.items()}}
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in priorpatch.PATCH.items()})
    last=root/'Development/Stage/B4_4B2A_HTTP_R1_20261125_214711_ddafd2b4'
    evidence=root/'Testing/Runs/B4_4B2A_HTTP_R1_20261125_214711_ddafd2b4'
    gate=json.loads((evidence/'b4_4b2a_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_http_passed','mysql_http_passed','source_unchanged','candidate_unchanged','container_removed')) and gate.get('production_migration_applied') is False,'previous HTTP gate')
    prev=evidence/'b4_4b2a_http_r1.py';need(digest(prev)=='43a3af934b7087ca5267a7af7ea50a2f67ec94a0d529f0938c01ea29984bffff','previous HTTP patch hash');b2a=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in b2a.PATCH.items()})
    last=root/'Development/Stage/B4_4B2B_TERMINAL_R1_20261125_214942_4064e3d0'
    evidence=root/'Testing/Runs/B4_4B2B_TERMINAL_R1_20261125_214942_4064e3d0'
    gate=json.loads((evidence/'b4_4b2b_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_http_passed','mysql_http_passed','source_unchanged','candidate_unchanged','container_removed','terminal_http_tested')) and gate.get('production_migration_applied') is False,'previous terminal gate')
    prev=evidence/'b4_4b2b_terminal_r1.py';need(digest(prev)=='eb534444133a319b30beb6ab2d03ebf8fd756bde29ce1250a945ccbd02100e73','previous terminal patch hash');terminal=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in terminal.PATCH.items()})
    last=root/'Development/Stage/B4_5A_SAFE_SEND_R1_20261125_215329_2de4f0b5'
    evidence=root/'Testing/Runs/B4_5A_SAFE_SEND_R1_20261125_215329_2de4f0b5'
    gate=json.loads((evidence/'b4_5a_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_negative_and_bridge_passed','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'previous safe send gate')
    prev=evidence/'b4_5a_safe_send_r1.py';need(digest(prev)=='cd53b669573bb200f2217d4ce36c0bfc829e3d489d7a44327d4cdec95ed4aa04','previous safe send patch hash');safe=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in safe.PATCH.items()})
    last=root/'Development/Stage/B4_5B_MAIN_R1_20261125_215643_12766559'
    evidence=root/'Testing/Runs/B4_5B_MAIN_R1_20261125_215643_12766559'
    gate=json.loads((evidence/'b4_5b_result.json').read_text());need(all(gate.get(k) is True for k in ('restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'previous restricted main gate')
    prev=evidence/'b4_5b_main_r1.py';need(digest(prev)=='ac458929054a60df1a01419631c77575ec02b5517b6d7aab288e86e9d1dc6d19','previous restricted main patch hash');mainpatch=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in mainpatch.PATCH.items()})
    last=root/'Development/Stage/B4_6A_PRIVATE_GET_R1_20261125_220017_26b44551'
    evidence=root/'Testing/Runs/B4_6A_PRIVATE_GET_R1_20261125_220017_26b44551'
    gate=json.loads((evidence/'b4_6a_result.json').read_text());need(all(gate.get(k) is True for k in ('private_gets_tested','restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6A previous gate')
    prev=evidence/'b4_6a_private_get_r1.py';need(digest(prev)=='6dbc50e89deccee11e5f6992802d4d1e1083845edd9e6177a56570d9e2a5b050','6A runner hash');priorget=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in priorget.PATCH.items()})
    last=root/'Development/Stage/B4_6B1_PENDING_R1_20261125_220255_f2712e98'
    evidence=root/'Testing/Runs/B4_6B1_PENDING_R1_20261125_220255_f2712e98'
    gate=json.loads((evidence/'b4_6b1_result.json').read_text());need(all(gate.get(k) is True for k in ('pending_get_tested','private_gets_tested','restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6B1 previous gate')
    prev=evidence/'b4_6b1_pending_r1.py';need(digest(prev)=='786ced395d1e01ec06e55da3a36feaa3e12d8b1d53fcaf1f1f513eabe0d4904a','6B1 runner hash');pending=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in pending.PATCH.items()})
    last=root/'Development/Stage/B4_6B2_WRITE_SEND_R1_20261125_220628_7d7b7330'
    evidence=root/'Testing/Runs/B4_6B2_WRITE_SEND_R1_20261125_220628_7d7b7330'
    gate=json.loads((evidence/'b4_6b2_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_write_boundary_passed','mysql_write_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6B2 previous gate')
    prev=evidence/'b4_6b2_write_send_r1.py';need(digest(prev)=='4e0f8b7a2ecf7e6159bd43becd129290cb269128dc104453277b2de4cfa432f6','6B2 runner hash');write_send=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in write_send.PATCH.items()})
    last=root/'Development/Stage/B4_6C1_ACCOUNT_INVITE_R1_20261125_220918_f6cf59fd'
    evidence=root/'Testing/Runs/B4_6C1_ACCOUNT_INVITE_R1_20261125_220918_f6cf59fd'
    gate=json.loads((evidence/'b4_6c1_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_account_boundary_passed','mysql_account_invite_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6C1 previous gate')
    prev=evidence/'b4_6c1_account_invite_r1.py';need(digest(prev)=='8c5e53b4ff8baecf06858a77fd10f0416a040ee75934c6f2fe1e1f9910d3f5c9','6C1 runner hash');account=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in account.PATCH.items()})
    last=root/'Development/Stage/B4_6C2_UNLINK_R1_20261125_221211_61dea108'
    evidence=root/'Testing/Runs/B4_6C2_UNLINK_R1_20261125_221211_61dea108'
    gate=json.loads((evidence/'b4_6c2_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_unlink_boundary_passed','mysql_unlink_boundary_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False and gate.get('production_migration_applied') is False,'6C2 previous gate')
    prev=evidence/'b4_6c2_unlink_r1.py';need(digest(prev)=='f069aba13edbfcd2cf88008e8b8425e103cd7f4e50601848d9c9f87a0a75f793','6C2 runner hash');unlink=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in unlink.PATCH.items()})
    source=last
    b6=source/'backend';need(manifest(b6)==expected==json.loads((source/'candidate_manifest.json').read_text()),'6C2 exact baseline mismatch')
    source=root/'Development/Stage/B4_7_REGRESSION_R1_20261125_221536_097243d2'
    evidence=root/'Testing/Runs/B4_7_REGRESSION_R1_20261125_221536_097243d2'
    gate=json.loads((evidence/'b4_7_result.json').read_text());need(all(gate.get(k) is True for k in ('full_app_tested','all_30_routes_tested','concurrent_terminal_replay_tested','mysql_full_main_regression_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_migration_applied') is False and gate.get('release_status')=='V1_NO_GO','B4.7 gate')
    need(digest(evidence/'b4_7_regression_r1.py')=='6c1d5eb3f5f74a73b3e4501edbfbc6afc5d495c770b939f6ca393b4f58cdbe21','B4.7 runner hash')
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'B4.7 exact baseline mismatch')
    source=root/'Development/Stage/B4_8A_SUPERVISOR_R1_20261125_221841_f9960a9d'
    evidence=root/'Testing/Runs/B4_8A_SUPERVISOR_R1_20261125_221841_f9960a9d'
    gate=json.loads((evidence/'b4_8a_result.json').read_text());need(all(gate.get(k) is True for k in ('local_supervisor_passed','mysql_noncooperative_supervisor_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_supervisor_installed') is False and gate.get('release_status')=='V1_NO_GO','B4.8A gate')
    prev=evidence/'b4_8a_supervisor_r1.py';need(digest(prev)=='1dd96c2474bb58d93f69eaffdfad214fd96d0fd9e2ad24780fa1d5c05019088d','8A runner hash');a8=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in a8.PATCH.items()})
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'8A exact baseline mismatch')
    say('PASS: B4_8A_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_8B_ENTRY_R1_'+stamp);run=root/'Testing/Runs'/('B4_8B_ENTRY_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_8b_entry_r1.py')
    b=target/'backend';shutil.copytree(b0,b);patch(b);built=manifest(b)
    need(built=={**original,**{k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in PATCH.items()}},'unexpected patch changes')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.8B supervised Uvicorn candidate; not release-ready.\nV1_NO_GO\n');say('PASS: B4_8B_CANDIDATE_BUILT')
    sys.path.insert(0,str(b))
    report=dict(local_entry_passed=False,mysql_supervised_uvicorn_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_supervisor_installed=False,docker_image_built=False,external_network_tested=False,release_status='V1_NO_GO')
    try:
        local_entry(b,run,site,vendor);report['local_entry_passed']=True
        owner.test=lambda engine,backend,new:mysql_exercise(engine,b,f02.migrate,run,site,vendor)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_supervised_uvicorn_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_8b_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('local_entry_passed','mysql_supervised_uvicorn_passed','container_removed','source_unchanged','candidate_unchanged')),'B4.8B gate failed');say('PASS: B4_8B_SUPERVISED_ENTRY_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
