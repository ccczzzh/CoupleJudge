"""B4.8A external single-worker supervisor candidate; not production."""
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

PATCH = {'app/services/g01_couple_me_safe_send_candidate.py': 'IiIiQjQuNUEgaXNvbGF0ZWQgTXlTUUwgL2NvdXBsZXMvbWUgQVNHSSBjYW5kaWRhdGU7IG5vdCBwcm9kdWN0aW9uIHdpcmluZy4KQSBzdHVjayBkb3duc3RyZWFtIHNlbmQgcmVxdWlyZXMgZXh0ZXJuYWwgZmFpbC1zdG9wIHN1cGVydmlzaW9uIChub3QgaGVyZSkuCk5vIHByaXZhdGUgcmVzcG9uc2UgaXMgY29uc3RydWN0ZWQgb3V0c2lkZSB0aGUgcmVsYXRpb25zaGlwIHRyYW5zYWN0aW9uLgoiIiIKaW1wb3J0IGFzeW5jaW8KaW1wb3J0IGhhc2hsaWIKaW1wb3J0IHRpbWUKZnJvbSBkYXRldGltZSBpbXBvcnQgZGF0ZXRpbWUsIHRpbWV6b25lCmZyb20gdXVpZCBpbXBvcnQgVVVJRApmcm9tIGFueWlvIGltcG9ydCBDYW5jZWxTY29wZSwgZmFpbF9hZnRlciwgZnJvbV90aHJlYWQsIHRvX3RocmVhZApmcm9tIGZhc3RhcGkucmVzcG9uc2VzIGltcG9ydCBKU09OUmVzcG9uc2UKZnJvbSBmYXN0YXBpIGltcG9ydCBIVFRQRXhjZXB0aW9uCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9wcml2YXRlX2dldF9yZWdpc3RyeV9jYW5kaWRhdGUgaW1wb3J0IHJvdXRlX2ZvciwgcXVlcnlfZm9yLCBkdG9fZm9yCmZyb20gc3FsYWxjaGVteSBpbXBvcnQgc2VsZWN0CmZyb20gc3FsYWxjaGVteS5vcm0gaW1wb3J0IFNlc3Npb24KZnJvbSBhcHAubW9kZWxzIGltcG9ydCBBdXRoU2Vzc2lvbgpmcm9tIGFwcC5zY2hlbWFzLmNvdXBsZXMgaW1wb3J0IENvdXBsZVJlc3VsdApmcm9tIGFwcC5zZXJ2aWNlcy5jb3VwbGVfYWNjZXNzIGltcG9ydCBHMDFNZW1iZXJzaGlwQ29uZmxpY3QsIEcwMVJlbGF0aW9uc2hpcFVuYXZhaWxhYmxlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9teXNxbF9yZWFkX3Njb3BlX3YxIGltcG9ydCBteXNxbF9jdXJyZW50X3JlYWRfc2NvcGUKCgpkZWYgZGlnZXN0X2JlYXJlcihzY29wZSk6CiAgICB2YWxzID0gW3YgZm9yIGssIHYgaW4gc2NvcGUuZ2V0KCdoZWFkZXJzJywgW10pIGlmIGsubG93ZXIoKSA9PSBiJ2F1dGhvcml6YXRpb24nXQogICAgaWYgbGVuKHZhbHMpICE9IDEgb3Igbm90IHZhbHNbMF0uc3RhcnRzd2l0aChiJ0JlYXJlciAnKToKICAgICAgICByZXR1cm4gTm9uZQogICAgdG9rZW4gPSB2YWxzWzBdWzc6XQogICAgaWYgbGVuKHRva2VuKSAhPSA0MyBvciBhbnkoYyBub3QgaW4gYidBQkNERUZHSElKS0xNTk9QUVJTVFVWV1hZWmFiY2RlZmdoaWprbG1ub3BxcnN0dXZ3eHl6MDEyMzQ1Njc4OS1fJyBmb3IgYyBpbiB0b2tlbik6CiAgICAgICAgcmV0dXJuIE5vbmUKICAgIHJldHVybiBoYXNobGliLnNoYTI1Nih0b2tlbikuaGV4ZGlnZXN0KCkKCgpkZWYgbm93KCk6CiAgICByZXR1cm4gZGF0ZXRpbWUubm93KHRpbWV6b25lLnV0YykucmVwbGFjZSh0emluZm89Tm9uZSkKCgphc3luYyBkZWYgbWFuYWdlZF9zZW5kKHNlbmQsIG1lc3NhZ2UsIGFib3J0LCBzZWNvbmRzKToKICAgIGZyb20gYXBwLnNlcnZpY2VzLmcwMV9zZW5kX3N1cGVydmlzb3JfY2FuZGlkYXRlIGltcG9ydCBhcm0sIGRpc2FybQogICAgbGVhc2UgPSBhcm0oc2Vjb25kcykKICAgIHRyeToKICAgICAgICByZXR1cm4gYXdhaXQgX21hbmFnZWRfc2VuZF9pbm5lcihzZW5kLCBtZXNzYWdlLCBhYm9ydCwgc2Vjb25kcykKICAgIGZpbmFsbHk6CiAgICAgICAgZGlzYXJtKGxlYXNlKQoKCmFzeW5jIGRlZiBfbWFuYWdlZF9zZW5kX2lubmVyKHNlbmQsIG1lc3NhZ2UsIGFib3J0LCBzZWNvbmRzKToKICAgIGlmIGFib3J0LmlzX3NldCgpOgogICAgICAgIHJhaXNlIGFzeW5jaW8uQ2FuY2VsbGVkRXJyb3IoKQogICAgdGFzayA9IGFzeW5jaW8uY3JlYXRlX3Rhc2soc2VuZChtZXNzYWdlKSkKICAgIHdhdGNoZXIgPSBhc3luY2lvLmNyZWF0ZV90YXNrKGFib3J0LndhaXQoKSkKICAgIHRyeToKICAgICAgICB3aXRoIGZhaWxfYWZ0ZXIoc2Vjb25kcyk6CiAgICAgICAgICAgIGRvbmUsIF8gPSBhd2FpdCBhc3luY2lvLndhaXQoKHRhc2ssIHdhdGNoZXIpLCByZXR1cm5fd2hlbj1hc3luY2lvLkZJUlNUX0NPTVBMRVRFRCkKICAgICAgICAgICAgaWYgd2F0Y2hlciBpbiBkb25lIG9yIGFib3J0LmlzX3NldCgpOgogICAgICAgICAgICAgICAgcmFpc2UgYXN5bmNpby5DYW5jZWxsZWRFcnJvcigpCiAgICAgICAgICAgIGF3YWl0IHRhc2sKICAgIGZpbmFsbHk6CiAgICAgICAgIyBOZXZlciBsZXQgYW4gb3duZWQgZG93bnN0cmVhbSBzZW5kIG91dGxpdmUgdGhlIGxvY2suIFRoaXMgbWF5CiAgICAgICAgIyBpbnRlbnRpb25hbGx5IHdhaXQgZm9yZXZlciBmb3IgYSBub25jb29wZXJhdGl2ZSBzZW5kZXI7IHN1cGVydmlzb3IgcGVuZGluZy4KICAgICAgICBmb3IgdCBpbiAodGFzaywgd2F0Y2hlcik6CiAgICAgICAgICAgIGlmIG5vdCB0LmRvbmUoKToKICAgICAgICAgICAgICAgIHQuY2FuY2VsKCkKICAgICAgICB3aXRoIENhbmNlbFNjb3BlKHNoaWVsZD1UcnVlKToKICAgICAgICAgICAgYXdhaXQgYXN5bmNpby5nYXRoZXIodGFzaywgd2F0Y2hlciwgcmV0dXJuX2V4Y2VwdGlvbnM9VHJ1ZSkKCgpjbGFzcyBDb3VwbGVNZVNhZmVTZW5kQ2FuZGlkYXRlOgogICAgZGVmIF9faW5pdF9fKHNlbGYsIHNlc3Npb25fZmFjdG9yeSwgKiwgc2VuZF93aW5kb3dfc2Vjb25kcz01LjApOgogICAgICAgIGlmIG5vdCBjYWxsYWJsZShzZXNzaW9uX2ZhY3RvcnkpIG9yIG5vdCAwLjEgPD0gc2VuZF93aW5kb3dfc2Vjb25kcyA8PSAxMDoKICAgICAgICAgICAgcmFpc2UgVmFsdWVFcnJvcignSW52YWxpZCBjYW5kaWRhdGUgY29uZmlndXJhdGlvbicpCiAgICAgICAgc2VsZi5mYWN0b3J5ID0gc2Vzc2lvbl9mYWN0b3J5CiAgICAgICAgc2VsZi53aW5kb3cgPSBmbG9hdChzZW5kX3dpbmRvd19zZWNvbmRzKQoKICAgIGRlZiBfZm9yd2FyZChzZWxmLCBkaWdlc3QsIHNlbmQsIGFib3J0LCByb3V0ZSwgcXVlcnkpOgogICAgICAgIHN0YXJ0ZWQgPSBGYWxzZQogICAgICAgIHRyeToKICAgICAgICAgICAgd2l0aCBzZWxmLmZhY3RvcnkoKSBhcyBsb29rdXA6CiAgICAgICAgICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShsb29rdXAsIFNlc3Npb24pIG9yIGxvb2t1cC5nZXRfYmluZCgpLmRpYWxlY3QubmFtZSAhPSAnbXlzcWwnOgogICAgICAgICAgICAgICAgICAgIHJldHVybiA1MDMKICAgICAgICAgICAgICAgIGFjdG9yID0gbG9va3VwLnNjYWxhcihzZWxlY3QoQXV0aFNlc3Npb24udXNlcl9pZCkud2hlcmUoCiAgICAgICAgICAgICAgICAgICAgQXV0aFNlc3Npb24udG9rZW5faGFzaCA9PSBkaWdlc3QsIEF1dGhTZXNzaW9uLnJldm9rZWRfYXQuaXNfKE5vbmUpLCBBdXRoU2Vzc2lvbi5leHBpcmVzX2F0ID4gbm93KCkpKQogICAgICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShhY3RvciwgVVVJRCk6CiAgICAgICAgICAgICAgICByZXR1cm4gNDAxCiAgICAgICAgICAgIHdpdGggc2VsZi5mYWN0b3J5KCkgYXMgZGI6CiAgICAgICAgICAgICAgICB3aXRoIG15c3FsX2N1cnJlbnRfcmVhZF9zY29wZShkYiwgYWN0b3IsIGFsbG93X3BhdXNlZD0ocm91dGVbMF09PSd1bmxpbmtfcGVuZGluZycpKSBhcyBjdXJyZW50OgogICAgICAgICAgICAgICAgICAgIGNyZWRlbnRpYWwgPSBkYi5zY2FsYXIoc2VsZWN0KEF1dGhTZXNzaW9uLnNlc3Npb25faWQpLndoZXJlKAogICAgICAgICAgICAgICAgICAgICAgICBBdXRoU2Vzc2lvbi50b2tlbl9oYXNoID09IGRpZ2VzdCwgQXV0aFNlc3Npb24udXNlcl9pZCA9PSBhY3RvciwKICAgICAgICAgICAgICAgICAgICAgICAgQXV0aFNlc3Npb24ucmV2b2tlZF9hdC5pc18oTm9uZSksIEF1dGhTZXNzaW9uLmV4cGlyZXNfYXQgPiBub3coKSkud2l0aF9mb3JfdXBkYXRlKHJlYWQ9VHJ1ZSkpCiAgICAgICAgICAgICAgICAgICAgaWYgY3JlZGVudGlhbCBpcyBOb25lOgogICAgICAgICAgICAgICAgICAgICAgICByZXR1cm4gNDAxCiAgICAgICAgICAgICAgICAgICAgIyBDb25zdHJ1Y3QgYW5kIGVuY29kZSB0aGUgYXBwcm92ZWQgRFRPIGluIHRoZSBzYW1lIHRyYW5zYWN0aW9uLgogICAgICAgICAgICAgICAgICAgIGR0byA9IGR0b19mb3IoZGIsIGFjdG9yLCBjdXJyZW50LCByb3V0ZSwgcXVlcnkpCiAgICAgICAgICAgICAgICAgICAgaWYgZHRvIGlzIE5vbmUgYW5kIHJvdXRlWzBdIT0ndW5saW5rX3BlbmRpbmcnOnJhaXNlIFJ1bnRpbWVFcnJvcignVW5leHBlY3RlZCBudWxsIHByaXZhdGUgRFRPJykKICAgICAgICAgICAgICAgICAgICByZXNwb25zZSA9IEpTT05SZXNwb25zZShOb25lIGlmIGR0byBpcyBOb25lIGVsc2UgZHRvLm1vZGVsX2R1bXAobW9kZT0nanNvbicpLCBoZWFkZXJzPXsnQ2FjaGUtQ29udHJvbCc6J25vLXN0b3JlJ30pCiAgICAgICAgICAgICAgICAgICAgZGVhZGxpbmUgPSB0aW1lLm1vbm90b25pYygpICsgc2VsZi53aW5kb3cKICAgICAgICAgICAgICAgICAgICAjIERlbGliZXJhdGVseSB1c2UgdHdvIG5vbmVtcHR5IGJvZHkgZnJhbWVzIHRvIGV4ZXJjaXNlIHRoZQogICAgICAgICAgICAgICAgICAgICMgYWN0dWFsIG11bHRpLWZyYW1lIGNvbnRyYWN0IG9uIHRoaXMgY2FuZGlkYXRlLiBObyBzdHJlYW1pbmcgaW5wdXQuCiAgICAgICAgICAgICAgICAgICAgYm9keSA9IHJlc3BvbnNlLmJvZHk7IGhhbGYgPSBsZW4oYm9keSkvLzIKICAgICAgICAgICAgICAgICAgICBmcmFtZXMgPSBbeyd0eXBlJzonaHR0cC5yZXNwb25zZS5zdGFydCcsJ3N0YXR1cyc6MjAwLCdoZWFkZXJzJzpyZXNwb25zZS5yYXdfaGVhZGVyc30sCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHsndHlwZSc6J2h0dHAucmVzcG9uc2UuYm9keScsJ2JvZHknOmJvZHlbOmhhbGZdLCdtb3JlX2JvZHknOlRydWV9LAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICB7J3R5cGUnOidodHRwLnJlc3BvbnNlLmJvZHknLCdib2R5Jzpib2R5W2hhbGY6XSwnbW9yZV9ib2R5JzpGYWxzZX1dCiAgICAgICAgICAgICAgICAgICAgZm9yIGZyYW1lIGluIGZyYW1lczoKICAgICAgICAgICAgICAgICAgICAgICAgcmVtYWluaW5nID0gZGVhZGxpbmUgLSB0aW1lLm1vbm90b25pYygpCiAgICAgICAgICAgICAgICAgICAgICAgIGlmIHJlbWFpbmluZyA8PSAwOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgcmFpc2UgVGltZW91dEVycm9yKCdTZW5kIHdpbmRvdyBleHBpcmVkJykKICAgICAgICAgICAgICAgICAgICAgICAgc3RhcnRlZCA9IFRydWUKICAgICAgICAgICAgICAgICAgICAgICAgZnJvbV90aHJlYWQucnVuKG1hbmFnZWRfc2VuZCwgc2VuZCwgZnJhbWUsIGFib3J0LCByZW1haW5pbmcpCiAgICAgICAgICAgIHJldHVybiBOb25lCiAgICAgICAgZXhjZXB0IChHMDFNZW1iZXJzaGlwQ29uZmxpY3QsIEcwMVJlbGF0aW9uc2hpcFVuYXZhaWxhYmxlKToKICAgICAgICAgICAgaWYgc3RhcnRlZDoKICAgICAgICAgICAgICAgIHJhaXNlCiAgICAgICAgICAgIHJldHVybiA0MDQKCiAgICAgICAgZXhjZXB0IEhUVFBFeGNlcHRpb24gYXMgZXhjOgogICAgICAgICAgICBpZiBzdGFydGVkOnJhaXNlCiAgICAgICAgICAgIHJldHVybiBleGMuc3RhdHVzX2NvZGUgaWYgZXhjLnN0YXR1c19jb2RlIGluICg0MDQsNDA5LDQyMikgZWxzZSA0MDQKCiAgICBhc3luYyBkZWYgX19jYWxsX18oc2VsZiwgc2NvcGUsIHJlY2VpdmUsIHNlbmQpOgogICAgICAgIGlmIHNjb3BlLmdldCgndHlwZScpICE9ICdodHRwJzoKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdIVFRQIG9ubHkgY2FuZGlkYXRlJykKICAgICAgICBhc3luYyBkZWYgZGVueShzdGF0dXMpOgogICAgICAgICAgICBhd2FpdCBKU09OUmVzcG9uc2UoeydkZXRhaWwnOidVbmF2YWlsYWJsZSd9LCBzdGF0dXNfY29kZT1zdGF0dXMsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBoZWFkZXJzPXsnQ2FjaGUtQ29udHJvbCc6J25vLXN0b3JlJywgKiooeydXV1ctQXV0aGVudGljYXRlJzonQmVhcmVyJ30gaWYgc3RhdHVzPT00MDEgZWxzZSB7fSl9KShzY29wZSxyZWNlaXZlLHNlbmQpCiAgICAgICAgcm91dGUgPSByb3V0ZV9mb3Ioc2NvcGUpCiAgICAgICAgaWYgcm91dGUgaXMgTm9uZToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IGRlbnkoNDA0KQogICAgICAgIGRpZ2VzdCA9IGRpZ2VzdF9iZWFyZXIoc2NvcGUpCiAgICAgICAgaWYgZGlnZXN0IGlzIE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBkZW55KDQwMSkKICAgICAgICB0cnk6cXVlcnkgPSBxdWVyeV9mb3Ioc2NvcGUscm91dGUpCiAgICAgICAgZXhjZXB0IEhUVFBFeGNlcHRpb24gYXMgZXhjOnJldHVybiBhd2FpdCBkZW55KGV4Yy5zdGF0dXNfY29kZSkKICAgICAgICBhYm9ydCA9IGFzeW5jaW8uRXZlbnQoKQogICAgICAgIGFzeW5jIGRlZiB3b3JrZXIoKToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHRvX3RocmVhZC5ydW5fc3luYyhzZWxmLl9mb3J3YXJkLCBkaWdlc3QsIHNlbmQsIGFib3J0LCByb3V0ZSwgcXVlcnksIGFiYW5kb25fb25fY2FuY2VsPUZhbHNlKQogICAgICAgIHRhc2sgPSBhc3luY2lvLmNyZWF0ZV90YXNrKHdvcmtlcigpKQogICAgICAgIHRyeToKICAgICAgICAgICAgZGVuaWFsID0gYXdhaXQgYXN5bmNpby5zaGllbGQodGFzaykKICAgICAgICBleGNlcHQgYXN5bmNpby5DYW5jZWxsZWRFcnJvcjoKICAgICAgICAgICAgYWJvcnQuc2V0KCkKICAgICAgICAgICAgIyBSZXF1ZXN0IGNhbmNlbGxhdGlvbiBpcyBub3QgcGVybWlzc2lvbiB0byBhYmFuZG9uIGEgREIgd29ya2VyLgogICAgICAgICAgICB3aGlsZSBub3QgdGFzay5kb25lKCk6CiAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgYXdhaXQgYXN5bmNpby5zaGllbGQodGFzaykKICAgICAgICAgICAgICAgIGV4Y2VwdCBhc3luY2lvLkNhbmNlbGxlZEVycm9yOgogICAgICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICAgICAgICAgICAgICBicmVhawogICAgICAgICAgICBpZiB0YXNrLmRvbmUoKToKICAgICAgICAgICAgICAgIHRyeTogdGFzay5yZXN1bHQoKQogICAgICAgICAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb246IHBhc3MKICAgICAgICAgICAgcmFpc2UKICAgICAgICBpZiBkZW5pYWwgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIGF3YWl0IGRlbnkoZGVuaWFsKQo=', 'app/services/g01_send_supervisor_candidate.py': 'IiIiQjQuOEEgc2luZ2xlLXdvcmtlciBleHRlcm5hbCBzZW5kIHdhdGNoZG9nIGNhbmRpZGF0ZSwgbm90IGRlcGxveW1lbnQgd2lyaW5nLiIiIgppbXBvcnQgbXVsdGlwcm9jZXNzaW5nIGFzIG1wCmltcG9ydCBvcwppbXBvcnQgdGltZQppbXBvcnQgdXVpZAppbXBvcnQgdGhyZWFkaW5nCgpfY2hhbm5lbCA9IE5vbmUKCgpkZWYgaW5zdGFsbF9jaGlsZChjaGFubmVsKToKICAgIGdsb2JhbCBfY2hhbm5lbAogICAgaWYgX2NoYW5uZWwgaXMgbm90IE5vbmU6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdTdXBlcnZpc29yIGFscmVhZHkgaW5zdGFsbGVkJykKICAgIF9jaGFubmVsID0gY2hhbm5lbAogICAgIyBBIHNlY29uZCBjb250YWlubWVudCBsYXllciBmb3IgcGFyZW50IGRpc2FwcGVhcmFuY2UuIERlcGxveW1lbnQgbXVzdAogICAgIyBhZGRpdGlvbmFsbHkgdXNlIE9TIHByb2Nlc3MtZ3JvdXAvY29udGFpbmVyIGNvbnRhaW5tZW50LgogICAgcGFyZW50ID0gbXAucGFyZW50X3Byb2Nlc3MoKQogICAgaWYgcGFyZW50IGlzIE5vbmU6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdNaXNzaW5nIHBhcmVudCBwcm9jZXNzJykKICAgIGRlZiBtb25pdG9yX3BhcmVudCgpOgogICAgICAgIHdoaWxlIHBhcmVudC5pc19hbGl2ZSgpOgogICAgICAgICAgICB0aW1lLnNsZWVwKC4xKQogICAgICAgIG9zLl9leGl0KDc0KQogICAgdGhyZWFkaW5nLlRocmVhZCh0YXJnZXQ9bW9uaXRvcl9wYXJlbnQsIGRhZW1vbj1UcnVlKS5zdGFydCgpCgoKZGVmIF9leGNoYW5nZShtZXNzYWdlKToKICAgICMgT25seSB0aGUgZXZlbnQtbG9vcCB0aHJlYWQgY2FsbHMgdGhpcyBzeW5jaHJvbm91cyBib3VuZGVkIElQQyBoYW5kc2hha2UuCiAgICB0cnk6CiAgICAgICAgX2NoYW5uZWwuc2VuZChtZXNzYWdlKQogICAgICAgIGlmIG5vdCBfY2hhbm5lbC5wb2xsKDIpIG9yIF9jaGFubmVsLnJlY3YoKSAhPSAoJ2FjaycsIG1lc3NhZ2VbMV0pOgogICAgICAgICAgICBvcy5fZXhpdCg3MykKICAgIGV4Y2VwdCBCYXNlRXhjZXB0aW9uOgogICAgICAgIG9zLl9leGl0KDczKQoKCmRlZiBhcm0oc2Vjb25kcyk6CiAgICBpZiBfY2hhbm5lbCBpcyBOb25lOgogICAgICAgIHJldHVybiBOb25lICAjIHVuc3VwZXJ2aXNlZCBjYW5kaWRhdGUgdGVzdHMgb25seTsgZGVwbG95bWVudCBzdGlsbCBjbG9zZWQKICAgIGlmIG5vdCAwIDwgc2Vjb25kcyA8PSAxMDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ0ludmFsaWQgc2VuZCBsZWFzZScpCiAgICBsZWFzZSA9IHV1aWQudXVpZDQoKS5oZXgKICAgIF9leGNoYW5nZSgoJ2FybScsIGxlYXNlLCBmbG9hdChzZWNvbmRzKSkpCiAgICByZXR1cm4gbGVhc2UKCgpkZWYgZGlzYXJtKGxlYXNlKToKICAgIGlmIGxlYXNlIGlzIG5vdCBOb25lOgogICAgICAgIF9leGNoYW5nZSgoJ2RvbmUnLCBsZWFzZSkpCgoKZGVmIF9jaGlsZChjaGFubmVsLCB0YXJnZXQsIGFyZ3MpOgogICAgaW5zdGFsbF9jaGlsZChjaGFubmVsKQogICAgdHJ5OgogICAgICAgIHRhcmdldCgqYXJncykKICAgIGZpbmFsbHk6CiAgICAgICAgY2hhbm5lbC5jbG9zZSgpCgoKZGVmIHN1cGVydmlzZSh0YXJnZXQsIGFyZ3M9KCksICosIGdyYWNlPS43NSwgbGlmZXRpbWU9NDUsIG9ic2VydmVyPU5vbmUpOgogICAgIiIiT3duIGV4YWN0bHkgb25lIHNwYXduZWQgY2hpbGQuIE5vIGF1dG9tYXRpYyByZXN0YXJ0LiBPYnNlcnZlciBpcyB0ZXN0LW9ubHkuCgogICAgQUNLIHByZWNlZGVzIGRvd25zdHJlYW0gc2VuZC4gUGFyZW50IHVzZXMgaXRzIG93biBtb25vdG9uaWMgY2xvY2ssIG5ldmVyIGEKICAgIGNoaWxkIHRpbWVzdGFtcC4gTm8gcmVuZXdhbC4gQW55IGV4cGlyZWQgbGVhc2UgdGVybWluYXRlcyB0aGUgd2hvbGUgd29ya2VyLgogICAgIiIiCiAgICBpZiBub3QgMCA8IGdyYWNlIDw9IDIgb3Igbm90IDAgPCBsaWZldGltZSA8PSAzNjAwOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ0ludmFsaWQgd2F0Y2hkb2cgcG9saWN5JykKICAgIGN0eCA9IG1wLmdldF9jb250ZXh0KCdzcGF3bicpCiAgICBwYXJlbnQsIGNoaWxkID0gY3R4LlBpcGUoZHVwbGV4PVRydWUpCiAgICBwcm9jID0gY3R4LlByb2Nlc3ModGFyZ2V0PV9jaGlsZCwgYXJncz0oY2hpbGQsIHRhcmdldCwgdHVwbGUoYXJncykpKQogICAgbGVhc2VzID0ge307IGFybWVkID0gZG9uZSA9IDA7IHJlYXNvbiA9IE5vbmUKICAgIHN0YXJ0ZWQgPSB0aW1lLm1vbm90b25pYygpOyBwcm9jLnN0YXJ0KCk7IGNoaWxkLmNsb3NlKCkKICAgIHRyeToKICAgICAgICB3aGlsZSBUcnVlOgogICAgICAgICAgICBub3cgPSB0aW1lLm1vbm90b25pYygpCiAgICAgICAgICAgIGlmIGFueShub3cgPj0gZCBmb3IgZCBpbiBsZWFzZXMudmFsdWVzKCkpOgogICAgICAgICAgICAgICAgcmVhc29uID0gJ3NlbmRfbGVhc2VfZXhwaXJlZCc7IGJyZWFrCiAgICAgICAgICAgIGlmIG5vdy1zdGFydGVkID49IGxpZmV0aW1lOgogICAgICAgICAgICAgICAgcmVhc29uID0gJ3dvcmtlcl9saWZldGltZV9leHBpcmVkJzsgYnJlYWsKICAgICAgICAgICAgaWYgcGFyZW50LnBvbGwoLjAyNSk6CiAgICAgICAgICAgICAgICB0cnk6IG1zZyA9IHBhcmVudC5yZWN2KCkKICAgICAgICAgICAgICAgIGV4Y2VwdCAoRU9GRXJyb3IsIE9TRXJyb3IpOgogICAgICAgICAgICAgICAgICAgICMgRU9GIGFsb25lIGlzIG5vdCBwcm9vZiB0aGF0IHRoZSBjaGlsZCBoYXMgZXhpdGVkLgogICAgICAgICAgICAgICAgICAgIHByb2Muam9pbigyIGlmIG5vdCBsZWFzZXMgZWxzZSAwKQogICAgICAgICAgICAgICAgICAgIHJlYXNvbiA9ICdjaGlsZF9leGl0JyBpZiBub3QgcHJvYy5pc19hbGl2ZSgpIGFuZCBub3QgbGVhc2VzIGFuZCBwcm9jLmV4aXRjb2RlID09IDAgZWxzZSAnY29udHJvbF9jaGFubmVsX2xvc3QnCiAgICAgICAgICAgICAgICAgICAgYnJlYWsKICAgICAgICAgICAgICAgIGlmIG5vdCBpc2luc3RhbmNlKG1zZywgdHVwbGUpIG9yIGxlbihtc2cpIG5vdCBpbiAoMiwzKToKICAgICAgICAgICAgICAgICAgICByZWFzb24gPSAnaW52YWxpZF9jb250cm9sX21lc3NhZ2UnOyBicmVhawogICAgICAgICAgICAgICAgb3AsIGlkZW50ID0gbXNnWzoyXQogICAgICAgICAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UoaWRlbnQsc3RyKSBvciBsZW4oaWRlbnQpIT0zMjoKICAgICAgICAgICAgICAgICAgICByZWFzb24gPSAnaW52YWxpZF9jb250cm9sX21lc3NhZ2UnOyBicmVhawogICAgICAgICAgICAgICAgaWYgb3A9PSdhcm0nIGFuZCBsZW4obXNnKT09MyBhbmQgaWRlbnQgbm90IGluIGxlYXNlcyBhbmQgdHlwZShtc2dbMl0pIGlzIGZsb2F0IGFuZCAwPG1zZ1syXTw9MTAgYW5kIGxlbihsZWFzZXMpPDQwOTY6CiAgICAgICAgICAgICAgICAgICAgbGVhc2VzW2lkZW50XSA9IHRpbWUubW9ub3RvbmljKCkrbXNnWzJdK2dyYWNlOyBhcm1lZCs9MQogICAgICAgICAgICAgICAgZWxpZiBvcD09J2RvbmUnIGFuZCBsZW4obXNnKT09MiBhbmQgaWRlbnQgaW4gbGVhc2VzOgogICAgICAgICAgICAgICAgICAgICMgTmV2ZXIgYWNjZXB0IGEgbGF0ZSBkaXNhcm0gYXMgc3VjY2Vzcy4KICAgICAgICAgICAgICAgICAgICBpZiB0aW1lLm1vbm90b25pYygpID49IGxlYXNlc1tpZGVudF06CiAgICAgICAgICAgICAgICAgICAgICAgIHJlYXNvbj0nc2VuZF9sZWFzZV9leHBpcmVkJzticmVhawogICAgICAgICAgICAgICAgICAgIGRlbCBsZWFzZXNbaWRlbnRdO2RvbmUrPTEKICAgICAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAgICAgcmVhc29uPSdpbnZhbGlkX2NvbnRyb2xfbWVzc2FnZSc7YnJlYWsKICAgICAgICAgICAgICAgIHBhcmVudC5zZW5kKCgnYWNrJyxpZGVudCkpCiAgICAgICAgICAgICAgICBpZiBvYnNlcnZlciBpcyBub3QgTm9uZTpvYnNlcnZlcihvcCxhcm1lZCxkb25lKQogICAgICAgICAgICBlbGlmIG5vdCBwcm9jLmlzX2FsaXZlKCk6CiAgICAgICAgICAgICAgICByZWFzb249J2NoaWxkX2V4aXQnIGlmIG5vdCBsZWFzZXMgYW5kIHByb2MuZXhpdGNvZGU9PTAgZWxzZSAndW5leHBlY3RlZF9jaGlsZF9leGl0JzticmVhawogICAgZmluYWxseToKICAgICAgICBpZiBwcm9jLmlzX2FsaXZlKCk6CiAgICAgICAgICAgIHByb2Mua2lsbCgpCiAgICAgICAgcHJvYy5qb2luKDUpCiAgICAgICAgcGFyZW50LmNsb3NlKCkKICAgICAgICBpZiBwcm9jLmlzX2FsaXZlKCk6cmFpc2UgUnVudGltZUVycm9yKCdXb3JrZXIgdGVybWluYXRpb24gbm90IGNvbmZpcm1lZCcpCiAgICByZXR1cm4gZGljdChyZWFzb249cmVhc29uLGV4aXRjb2RlPXByb2MuZXhpdGNvZGUsYXJtZWQ9YXJtZWQsY29tcGxldGVkPWRvbmUsd29ya2VyX2RlYWQ9bm90IHByb2MuaXNfYWxpdmUoKSkK'}

def patch(b):
    for k,v in PATCH.items():
        f=b/k
        if k.endswith("g01_send_supervisor_candidate.py"):need(not f.exists(),"unexpected existing supervisor")
        f.write_bytes(base64.b64decode(v))
    for f in b.rglob("*.py"):compile(f.read_bytes(),str(f),"exec")

def bridge_child(mode):
    import asyncio
    from app.services.g01_couple_me_safe_send_candidate import managed_send
    async def run():
        abort=asyncio.Event()
        async def send(m):
            if mode=='normal':return
            if mode=='event_loop_stall':
                import time
                time.sleep(60)
            while True:
                try:await asyncio.sleep(60)
                except asyncio.CancelledError:continue
        await managed_send(send,{'type':'http.response.body','body':b'synthetic'},abort,.4)
    asyncio.run(run())


def mysql_child(url,token,position):
    import asyncio
    os.environ['COUPLEJUDGE_DATABASE_URL']=url
    from app.main import app
    path='/api/v1/couples/me'
    scope=dict(type='http',method='GET',path=path,raw_path=path.encode(),root_path='',query_string=b'',headers=[(b'authorization',('Bearer '+token).encode())],asgi={'version':'3.0','spec_version':'2.4'},http_version='1.1',scheme='http',server=('test',80),client=('127.0.0.1',1))
    async def run():
        frames=[]
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        async def send(m):
            if len(frames)==position:
                while True:
                    try:await asyncio.sleep(60)
                    except asyncio.CancelledError:continue
            frames.append(m)
        await app(scope,receive,send)
        raise RuntimeError('Unexpected private request completion')
    asyncio.run(run())


def local_bridge():
    from app.services.g01_send_supervisor_candidate import supervise
    normal=supervise(bridge_child,('normal',),lifetime=20)
    need(normal==dict(reason='child_exit',exitcode=0,armed=1,completed=1,worker_dead=True),'normal lease lifecycle '+str(normal))
    say('PASS: SUPERVISOR_NORMAL_SEND_ARM_ACK_DISARM')
    for mode in ('ignore_cancel','event_loop_stall'):
        r=supervise(bridge_child,(mode,),lifetime=20)
        need(r['reason']=='send_lease_expired' and r['armed']==1 and r['completed']==0 and r['worker_dead'] and r['exitcode']!=0,'watchdog failed '+str(r))
        say('PASS: SUPERVISOR_HARD_STOP_'+mode.upper())


def mysql_exercise(engine,b,migrate):
    import asyncio, threading
    import sqlalchemy as sa
    from sqlalchemy.orm import sessionmaker
    from app.models import User,AuthSession,Couple,CurrentCoupleMembership
    from app.services.couple_linking import create_couple_invite,accept_couple_invite
    from app.services.g01_mysql_f02_stage_v1 import mysql_f02_single_user_scope,mysql_f02_accept_scope
    from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
    from app.services.couple_unlink import safety_exit
    from app.services.g01_send_supervisor_candidate import supervise
    from app.main import app
    need(engine.url.host=='127.0.0.1' and engine.url.database=='btwn_b4_synthetic','not owned test DB')
    migrate(engine,b)
    factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    uid=lambda i:UUID(int=i)
    tokens={i:uuid4().hex+uuid4().hex[:11] for i in range(1,5)}
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    with factory.begin() as db:
        for i in tokens:db.add(User(user_id=uid(i),user_name='synthetic',wechat_openid='b48-'+str(i),role='user',is_couple_linked=False,long_distance=False))
        db.flush()
        for i,t in tokens.items():db.add(AuthSession(user_id=uid(i),token_hash=hashlib.sha256(t.encode()).hexdigest(),created_at=now,expires_at=now+timedelta(hours=1)))
    competitor=sa.create_engine(engine.url,isolation_level='READ COMMITTED',hide_parameters=True,connect_args={'connect_timeout':3,'read_timeout':8,'write_timeout':8})
    @sa.event.listens_for(competitor,'connect')
    def configure(conn,record):
        cursor=conn.cursor();cursor.execute('SET SESSION innodb_lock_wait_timeout=1');cursor.close()
    competing=sessionmaker(bind=competitor,autoflush=False,expire_on_commit=False)
    def unlink(i):
        try:
            with competing() as db:
                with mysql_unlink_write_scope(db,uid(i)):
                    result=safety_exit(db,actor=uid(i),idempotency_key=uuid4().hex,confirm=True)
                    need(result.status=='unlinked','unlink result')
            return 'committed'
        except sa.exc.OperationalError as exc:return exc.orig.args[0]
    try:
        for a,z,position in ((1,2,0),(3,4,2)):
            with factory() as db:
                with mysql_f02_single_user_scope(db,uid(a),'create'):
                    code=create_couple_invite(db,inviter_user_id=uid(a),ttl_minutes=30)
            with factory() as db:
                with mysql_f02_accept_scope(db,uid(a),uid(z)):
                    cid=accept_couple_invite(db,code=code,acceptor_user_id=uid(z)).couple_id
            ready=threading.Event();results=[]
            def observe(op,armed,done):
                if op=='arm' and armed==position+1:ready.set()
            def probe():
                try:
                    need(ready.wait(20),'no send lease')
                    results.append(unlink(z))
                except BaseException as exc:results.append(type(exc).__name__)
            t=threading.Thread(target=probe,daemon=True);t.start()
            r=supervise(mysql_child,(engine.url.render_as_string(hide_password=False),tokens[a],position),lifetime=30,observer=observe)
            t.join(10)
            need(not t.is_alive() and results==[1205],'unlink failed to observe live lock: '+str(results))
            need(r['reason']=='send_lease_expired' and r['armed']==position+1 and r['completed']==position and r['worker_dead'] and r['exitcode']!=0,'hard stop not confirmed '+str(r))
            # TCP disconnect rollback may be asynchronous after confirmed death.
            import time
            deadline=time.monotonic()+8
            while True:
                result=unlink(z)
                if result=='committed':break
                need(result==1205 and time.monotonic()<deadline,'lock not released after worker death')
            with factory() as db:
                need(db.get(Couple,cid).status=='unlinked' and all(db.get(CurrentCoupleMembership,uid(i)) is None for i in (a,z)),'terminal state')
            async def fresh():
                import httpx
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
                    for i in (a,z):
                        response=await c.get('/api/v1/couples/me',headers={'Authorization':'Bearer '+tokens[i]})
                        need(response.status_code==404,'fresh private GET after unlink')
            from app.database import _session_factory
            _session_factory.cache_clear();os.environ['COUPLEJUDGE_DATABASE_URL']=engine.url.render_as_string(hide_password=False)
            try:asyncio.run(fresh())
            finally:
                _session_factory().kw['bind'].dispose();_session_factory.cache_clear();os.environ.pop('COUPLEJUDGE_DATABASE_URL',None)
            say('PASS: MYSQL_NONCOOPERATIVE_'+('START' if position==0 else 'SECOND_BODY')+'_LOCK_1205_HARD_STOP_UNLINK_404')
    finally:competitor.dispose()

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
    say('PASS: B4_7_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_8A_SUPERVISOR_R1_'+stamp);run=root/'Testing/Runs'/('B4_8A_SUPERVISOR_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_8a_supervisor_r1.py')
    b=target/'backend';shutil.copytree(b0,b);patch(b);built=manifest(b)
    need(built=={**original,**{k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in PATCH.items()}},'unexpected patch changes')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.8A supervisor candidate; not release-ready.\nV1_NO_GO\n');say('PASS: B4_8A_CANDIDATE_BUILT')
    sys.path.insert(0,str(b))
    report=dict(local_supervisor_passed=False,mysql_noncooperative_supervisor_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_safe_send_installed=False,production_supervisor_installed=False,external_network_tested=False,release_status='V1_NO_GO')
    try:
        local_bridge();report['local_supervisor_passed']=True
        owner.test=lambda engine,backend,new:mysql_exercise(engine,b,f02.migrate)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_noncooperative_supervisor_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(b6)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_8a_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('local_supervisor_passed','mysql_noncooperative_supervisor_passed','container_removed','source_unchanged','candidate_unchanged')),'B4.8A gate failed');say('PASS: B4_8A_SUPERVISOR_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
