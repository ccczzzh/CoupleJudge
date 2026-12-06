PATCH={'app/main.py': 'IiIiQjQuNUIgcmVzdHJpY3RlZCBmdWxsIGFwcGxpY2F0aW9uIGNhbmRpZGF0ZS4gTk9UIGEgcmVsZWFzZSBlbnRyeXBvaW50LiIiIgpmcm9tIGZhc3RhcGkgaW1wb3J0IEZhc3RBUEkKZnJvbSBmYXN0YXBpLnJlc3BvbnNlcyBpbXBvcnQgSlNPTlJlc3BvbnNlCmZyb20gYXBwLmRhdGFiYXNlIGltcG9ydCBfc2Vzc2lvbl9mYWN0b3J5CmZyb20gYXBwLnNlcnZpY2VzLmcwMV9jb3VwbGVfbWVfc2FmZV9zZW5kX2NhbmRpZGF0ZSBpbXBvcnQgQ291cGxlTWVTYWZlU2VuZENhbmRpZGF0ZQpmcm9tIGFwcC5hcGkuYXV0aCBpbXBvcnQgcm91dGVyIGFzIGF1dGhfcm91dGVyCmZyb20gYXBwLmFwaS5jb3VwbGVzIGltcG9ydCByb3V0ZXIgYXMgY291cGxlc19yb3V0ZXIKZnJvbSBhcHAuYXBpLmRlY2lzaW9ucyBpbXBvcnQgcm91dGVyIGFzIGRlY2lzaW9uc19yb3V0ZXIKZnJvbSBhcHAuYXBpLm91dGNvbWVzIGltcG9ydCByb3V0ZXIgYXMgb3V0Y29tZXNfcm91dGVyCmZyb20gYXBwLmFwaS5vdXRjb21lX3Jldmlld3MgaW1wb3J0IHJvdXRlciBhcyBvdXRjb21lX3Jldmlld3Nfcm91dGVyCmZyb20gYXBwLmFwaS5vdXRjb21lX3JldmlzaW9ucyBpbXBvcnQgcm91dGVyIGFzIG91dGNvbWVfcmV2aXNpb25zX3JvdXRlcgpmcm9tIGFwcC5hcGkubG92ZV9iYW5rIGltcG9ydCByb3V0ZXIgYXMgbG92ZV9iYW5rX3JvdXRlcgpmcm9tIGFwcC5hcGkucmVjb21tZW5kYXRpb25zIGltcG9ydCByb3V0ZXIgYXMgcmVjb21tZW5kYXRpb25zX3JvdXRlcgpmcm9tIGFwcC5hcGkuZGVjaXNpb25fY29uc3RyYWludHMgaW1wb3J0IHJvdXRlciBhcyBjb25zdHJhaW50X3JvdXRlcgpmcm9tIGFwcC5hcGkuZGVjaXNpb25faW52aXRhdGlvbnMgaW1wb3J0IHJvdXRlciBhcyBpbnZpdGF0aW9uX3JvdXRlcgpmcm9tIGFwcC5hcGkuZzAxX3VubGlua19jYW5kaWRhdGUgaW1wb3J0IHJvdXRlciBhcyB1bmxpbmtfcm91dGVyCgpjbGFzcyBSZXN0cmljdGVkU2FmZVNlbmRCb3VuZGFyeToKICAgIGRlZiBfX2luaXRfXyhzZWxmLCBhcHApOgogICAgICAgIHNlbGYuYXBwID0gYXBwCiAgICAgICAgc2VsZi5ndWFyZCA9IENvdXBsZU1lU2FmZVNlbmRDYW5kaWRhdGUobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSwgc2VuZF93aW5kb3dfc2Vjb25kcz04KQoKICAgIGFzeW5jIGRlZiBfX2NhbGxfXyhzZWxmLCBzY29wZSwgcmVjZWl2ZSwgc2VuZCk6CiAgICAgICAga2luZCA9IHNjb3BlLmdldCgndHlwZScpCiAgICAgICAgaWYga2luZCA9PSAnbGlmZXNwYW4nOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VsZi5hcHAoc2NvcGUsIHJlY2VpdmUsIHNlbmQpCiAgICAgICAgaWYga2luZCA9PSAnd2Vic29ja2V0JzoKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbmQoeyd0eXBlJzond2Vic29ja2V0LmNsb3NlJywnY29kZSc6MTAwOH0pCiAgICAgICAgaWYga2luZCAhPSAnaHR0cCc6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignVW5zdXBwb3J0ZWQgc2NvcGUnKQogICAgICAgIHBhdGggPSBzY29wZS5nZXQoJ3BhdGgnKQogICAgICAgIHJhdyA9IHNjb3BlLmdldCgncmF3X3BhdGgnKQogICAgICAgIGV4YWN0ID0gbm90IHNjb3BlLmdldCgncm9vdF9wYXRoJykgYW5kIHNjb3BlLmdldCgnbWV0aG9kJykgPT0gJ0dFVCcKICAgICAgICBpZiBleGFjdCBhbmQgcGF0aCA9PSAnL2FwaS92MS9jb3VwbGVzL21lJyBhbmQgcmF3IGluIChOb25lLGInL2FwaS92MS9jb3VwbGVzL21lJyk6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLmd1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIGV4YWN0IGFuZCBwYXRoID09ICcvaGVhbHRoJyBhbmQgcmF3IGluIChOb25lLGInL2hlYWx0aCcpOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VsZi5hcHAoc2NvcGUsIHJlY2VpdmUsIHNlbmQpCiAgICAgICAgcmV0dXJuIGF3YWl0IEpTT05SZXNwb25zZSh7J2RldGFpbCc6J1VuYXZhaWxhYmxlJ30sc3RhdHVzX2NvZGU9NDA0LGhlYWRlcnM9eydDYWNoZS1Db250cm9sJzonbm8tc3RvcmUnfSkoc2NvcGUscmVjZWl2ZSxzZW5kKQoKYXBwID0gRmFzdEFQSSh0aXRsZT0nQ291cGxlSnVkZ2UgcmVzdHJpY3RlZCBCNC41QiBjYW5kaWRhdGUnLGRvY3NfdXJsPU5vbmUscmVkb2NfdXJsPU5vbmUsb3BlbmFwaV91cmw9Tm9uZSkKZm9yIHJvdXRlciBpbiAoYXV0aF9yb3V0ZXIsY291cGxlc19yb3V0ZXIsZGVjaXNpb25zX3JvdXRlcixvdXRjb21lc19yb3V0ZXIsb3V0Y29tZV9yZXZpZXdzX3JvdXRlcixvdXRjb21lX3JldmlzaW9uc19yb3V0ZXIsbG92ZV9iYW5rX3JvdXRlcixyZWNvbW1lbmRhdGlvbnNfcm91dGVyLGNvbnN0cmFpbnRfcm91dGVyLGludml0YXRpb25fcm91dGVyLHVubGlua19yb3V0ZXIpOgogICAgYXBwLmluY2x1ZGVfcm91dGVyKHJvdXRlcixwcmVmaXg9Jy9hcGkvdjEnKQoKQGFwcC5nZXQoJy9oZWFsdGgnKQpkZWYgaGVhbHRoKCk6CiAgICByZXR1cm4geydzdGF0dXMnOidvaycsJ3BoYXNlJzonQjQuNUItcmVzdHJpY3RlZCcsJ3JlbGVhc2VfcmVhZHknOkZhbHNlfQoKIyBOZXZlciByb3V0ZSBhIHByaXZhdGUgcmVxdWVzdCB0aHJvdWdoIHRoZSByZWd1bGFyIEZhc3RBUEkgc2VyaWFsaXplci4KYXBwLmFkZF9taWRkbGV3YXJlKFJlc3RyaWN0ZWRTYWZlU2VuZEJvdW5kYXJ5KQo=', 'app/api/couples.py': 'IiIiQXV0aGVudGljYXRlZCBjb3VwbGUgZW5kcG9pbnRzIChhdXRoIHByb3ZpZGVyIGltcGxlbWVudGVkIG5leHQgc3RlcCkuIiIiCmZyb20gdXVpZCBpbXBvcnQgVVVJRApmcm9tIGNvbnRleHRsaWIgaW1wb3J0IGNvbnRleHRtYW5hZ2VyCmZyb20gaGFzaGxpYiBpbXBvcnQgc2hhMjU2Cgpmcm9tIGZhc3RhcGkgaW1wb3J0IEFQSVJvdXRlciwgRGVwZW5kcywgSFRUUEV4Y2VwdGlvbgpmcm9tIHNxbGFsY2hlbXkgaW1wb3J0IHNlbGVjdApmcm9tIHNxbGFsY2hlbXkub3JtIGltcG9ydCBTZXNzaW9uCgpmcm9tIGFwcC5kYXRhYmFzZSBpbXBvcnQgZ2V0X2RiCmZyb20gYXBwLmRlcGVuZGVuY2llcyBpbXBvcnQgZ2V0X2N1cnJlbnRfdXNlcl9pZApmcm9tIGFwcC5tb2RlbHMgaW1wb3J0IENvdXBsZSwgQ291cGxlSW52aXRlCmZyb20gYXBwLnNjaGVtYXMuY291cGxlcyBpbXBvcnQgQ291cGxlUmVzdWx0LCBJbnZpdGVDb2RlLCBJbnZpdGVDcmVhdGUsIEludml0ZVJlc3VsdApmcm9tIGFwcC5zZXJ2aWNlcy5jb3VwbGVfYWNjZXNzIGltcG9ydCBHMDFNZW1iZXJzaGlwQ29uZmxpY3QsIEcwMVJlbGF0aW9uc2hpcFVuYXZhaWxhYmxlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9teXNxbF9mMDJfc3RhZ2VfdjEgaW1wb3J0ICgKICAgIG15c3FsX2YwMl9zaW5nbGVfdXNlcl9zY29wZSwgbXlzcWxfZjAyX2FjY2VwdF9zY29wZSwKKQpmcm9tIGFwcC5zZXJ2aWNlcy5jb3VwbGVfbGlua2luZyBpbXBvcnQgKAogICAgYWNjZXB0X2NvdXBsZV9pbnZpdGUsIGNyZWF0ZV9jb3VwbGVfaW52aXRlLCByZXZva2VfY291cGxlX2ludml0ZSwKKQoKcm91dGVyID0gQVBJUm91dGVyKHByZWZpeD0iL2NvdXBsZXMiLCB0YWdzPVsiY291cGxlcyJdKQoKCkBjb250ZXh0bWFuYWdlcgpkZWYgX2ludml0ZV9zY29wZShkYiwgYWN0b3IsIG1vZGUsIGNvZGU9Tm9uZSk6CiAgICBkaWFsZWN0ID0gZGIuZ2V0X2JpbmQoKS5kaWFsZWN0Lm5hbWUKICAgIGlmIGRpYWxlY3QgPT0gInNxbGl0ZSI6CiAgICAgICAgd2l0aCBkYi5iZWdpbigpOgogICAgICAgICAgICB5aWVsZAogICAgICAgIHJldHVybgogICAgaWYgZGlhbGVjdCAhPSAibXlzcWwiOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigiU1RPUDogdW5zdXBwb3J0ZWQgRjAyIGRpYWxlY3QiKQogICAgaWYgbW9kZSAhPSAiYWNjZXB0IjoKICAgICAgICB3aXRoIG15c3FsX2YwMl9zaW5nbGVfdXNlcl9zY29wZShkYiwgYWN0b3IsIG1vZGUpOgogICAgICAgICAgICB5aWVsZAogICAgICAgIHJldHVybgogICAgIyBEaXNjb3ZlcnkgaXMgb25seSBhIGhpbnQsIG5ldmVyIGF1dGhvcml6YXRpb24uIFRoZSBzY2FsYXIgbG9va3VwCiAgICAjIGhhcyBubyBPUk0gaWRlbnRpdHktbWFwIG9iamVjdHMgYW5kIGNvbXBsZXRlcyBiZWZvcmUgcGFpciBsb2NraW5nLgogICAgbm9ybWFsaXplZCA9IGNvZGUuc3RyaXAoKS51cHBlcigpCiAgICBpZiBsZW4obm9ybWFsaXplZCkgIT0gMTIgb3IgYW55KGMgbm90IGluICJBQkNERUZHSEpLTE1OUFFSU1RVVldYWVoyMzQ1Njc4OSIgZm9yIGMgaW4gbm9ybWFsaXplZCk6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigi6YKA6K+356CB5peg5pWI5oiW5LiN5Y+v5L2/55SoIikKICAgIHdpdGggZGIuYmVnaW4oKToKICAgICAgICBpbnZpdGVyID0gZGIuc2NhbGFyKHNlbGVjdChDb3VwbGVJbnZpdGUuaW52aXRlcl91c2VyX2lkKS53aGVyZSgKICAgICAgICAgICAgQ291cGxlSW52aXRlLmNvZGVfaGFzaCA9PSBzaGEyNTYobm9ybWFsaXplZC5lbmNvZGUoImFzY2lpIikpLmhleGRpZ2VzdCgpKSkKICAgIGlmIGludml0ZXIgaXMgTm9uZToKICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCLpgoDor7fnoIHml6DmlYjmiJblt7Lov4fmnJ8iKQogICAgd2l0aCBteXNxbF9mMDJfYWNjZXB0X3Njb3BlKGRiLCBpbnZpdGVyLCBhY3Rvcik6CiAgICAgICAgeWllbGQKCgoKZGVmIF9yZXN1bHQoY291cGxlOiBDb3VwbGUpIC0+IENvdXBsZVJlc3VsdDoKICAgIHJldHVybiBDb3VwbGVSZXN1bHQoCiAgICAgICAgY291cGxlX2lkPWNvdXBsZS5jb3VwbGVfaWQsIHBhcnRuZXJfYV9pZD1jb3VwbGUucGFydG5lcl9hX2lkLAogICAgICAgIHBhcnRuZXJfYl9pZD1jb3VwbGUucGFydG5lcl9iX2lkLCBzdGF0dXM9Y291cGxlLnN0YXR1cywKICAgICkKCgpAcm91dGVyLnBvc3QoIi9pbnZpdGVzIiwgcmVzcG9uc2VfbW9kZWw9SW52aXRlUmVzdWx0LCBzdGF0dXNfY29kZT0yMDEpCmRlZiBjcmVhdGVfaW52aXRlKAogICAgcGF5bG9hZDogSW52aXRlQ3JlYXRlLAogICAgYWN0b3I6IFVVSUQgPSBEZXBlbmRzKGdldF9jdXJyZW50X3VzZXJfaWQpLAogICAgZGI6IFNlc3Npb24gPSBEZXBlbmRzKGdldF9kYiksCik6CiAgICB0cnk6CiAgICAgICAgd2l0aCBfaW52aXRlX3Njb3BlKGRiLCBhY3RvciwgImNyZWF0ZSIpOgogICAgICAgICAgICBjb2RlID0gY3JlYXRlX2NvdXBsZV9pbnZpdGUoZGIsIGludml0ZXJfdXNlcl9pZD1hY3RvciwgdHRsX21pbnV0ZXM9cGF5bG9hZC50dGxfbWludXRlcykKICAgICAgICByZXR1cm4gSW52aXRlUmVzdWx0KGNvZGU9Y29kZSwgZXhwaXJlc19pbl9taW51dGVzPXBheWxvYWQudHRsX21pbnV0ZXMpCiAgICBleGNlcHQgKEcwMU1lbWJlcnNoaXBDb25mbGljdCwgRzAxUmVsYXRpb25zaGlwVW5hdmFpbGFibGUpIGFzIGV4YzoKICAgICAgICByYWlzZSBIVFRQRXhjZXB0aW9uKHN0YXR1c19jb2RlPTQwMCwgZGV0YWlsPSLpgoDor7fnoIHmiJbmg4XkvqPnirbmgIHkuI3lj6/nlKgiKSBmcm9tIGV4YwogICAgZXhjZXB0IFZhbHVlRXJyb3IgYXMgZXhjOgogICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oc3RhdHVzX2NvZGU9NDAwLCBkZXRhaWw9c3RyKGV4YykpIGZyb20gZXhjCgoKQHJvdXRlci5wb3N0KCIvaW52aXRlcy9hY2NlcHQiLCByZXNwb25zZV9tb2RlbD1Db3VwbGVSZXN1bHQpCmRlZiBhY2NlcHRfaW52aXRlKAogICAgcGF5bG9hZDogSW52aXRlQ29kZSwKICAgIGFjdG9yOiBVVUlEID0gRGVwZW5kcyhnZXRfY3VycmVudF91c2VyX2lkKSwKICAgIGRiOiBTZXNzaW9uID0gRGVwZW5kcyhnZXRfZGIpLAopOgogICAgdHJ5OgogICAgICAgIHdpdGggX2ludml0ZV9zY29wZShkYiwgYWN0b3IsICJhY2NlcHQiLCBwYXlsb2FkLmNvZGUpOgogICAgICAgICAgICBjb3VwbGUgPSBhY2NlcHRfY291cGxlX2ludml0ZShkYiwgY29kZT1wYXlsb2FkLmNvZGUsIGFjY2VwdG9yX3VzZXJfaWQ9YWN0b3IpCiAgICAgICAgICAgIHJlc3VsdCA9IF9yZXN1bHQoY291cGxlKQogICAgICAgIHJldHVybiByZXN1bHQKICAgIGV4Y2VwdCAoRzAxTWVtYmVyc2hpcENvbmZsaWN0LCBHMDFSZWxhdGlvbnNoaXBVbmF2YWlsYWJsZSkgYXMgZXhjOgogICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oc3RhdHVzX2NvZGU9NDAwLCBkZXRhaWw9IumCgOivt+eggeaIluaDheS+o+eKtuaAgeS4jeWPr+eUqCIpIGZyb20gZXhjCiAgICBleGNlcHQgVmFsdWVFcnJvciBhcyBleGM6CiAgICAgICAgcmFpc2UgSFRUUEV4Y2VwdGlvbihzdGF0dXNfY29kZT00MDAsIGRldGFpbD1zdHIoZXhjKSkgZnJvbSBleGMKCgpAcm91dGVyLnBvc3QoIi9pbnZpdGVzL3Jldm9rZSIsIHN0YXR1c19jb2RlPTIwNCkKZGVmIHJldm9rZV9pbnZpdGUoCiAgICBwYXlsb2FkOiBJbnZpdGVDb2RlLAogICAgYWN0b3I6IFVVSUQgPSBEZXBlbmRzKGdldF9jdXJyZW50X3VzZXJfaWQpLAogICAgZGI6IFNlc3Npb24gPSBEZXBlbmRzKGdldF9kYiksCik6CiAgICB0cnk6CiAgICAgICAgd2l0aCBfaW52aXRlX3Njb3BlKGRiLCBhY3RvciwgInJldm9rZSIpOgogICAgICAgICAgICByZXZva2VfY291cGxlX2ludml0ZShkYiwgY29kZT1wYXlsb2FkLmNvZGUsIGFjdG9yX3VzZXJfaWQ9YWN0b3IpCiAgICAgICAgcmV0dXJuIE5vbmUKICAgIGV4Y2VwdCBQZXJtaXNzaW9uRXJyb3IgYXMgZXhjOgogICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oc3RhdHVzX2NvZGU9NDAzLCBkZXRhaWw9c3RyKGV4YykpIGZyb20gZXhjCiAgICBleGNlcHQgKEcwMU1lbWJlcnNoaXBDb25mbGljdCwgRzAxUmVsYXRpb25zaGlwVW5hdmFpbGFibGUpIGFzIGV4YzoKICAgICAgICByYWlzZSBIVFRQRXhjZXB0aW9uKHN0YXR1c19jb2RlPTQwMCwgZGV0YWlsPSLpgoDor7fnoIHmiJbmg4XkvqPnirbmgIHkuI3lj6/nlKgiKSBmcm9tIGV4YwogICAgZXhjZXB0IFZhbHVlRXJyb3IgYXMgZXhjOgogICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oc3RhdHVzX2NvZGU9NDAwLCBkZXRhaWw9c3RyKGV4YykpIGZyb20gZXhjCgo='}
"""B4.5B: restricted main application integration; not production."""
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

def patch(b):
    for name,encoded in PATCH.items():
        q=b/name;need(q.is_file(),'missing patch target: '+name);q.write_bytes(base64.b64decode(encoded))
    for q in b.rglob('*.py'):compile(q.read_bytes(),str(q),'exec')

def exercise_inner(engine,b,migrate):
    import asyncio
    import sqlalchemy as sa
    from sqlalchemy.orm import sessionmaker
    from anyio import from_thread
    from app.models import User,AuthSession,Couple,CurrentCoupleMembership
    from app.services.couple_linking import create_couple_invite,accept_couple_invite
    from app.services.g01_mysql_f02_stage_v1 import mysql_f02_single_user_scope,mysql_f02_accept_scope
    from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
    from app.services.couple_unlink import safety_exit
    from app.services.g01_couple_me_safe_send_candidate import CoupleMeSafeSendCandidate,managed_send
    kind=engine.dialect.name.upper();migrate(engine,b)
    factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    uid=lambda i:UUID(int=i);tokens={i:uuid4().hex+uuid4().hex[:11] for i in range(1,9)}
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    with factory.begin() as db:
        for i in tokens:db.add(User(user_id=uid(i),user_name='synthetic',wechat_openid='safe-send-'+str(i),role='user',is_couple_linked=False,long_distance=False))
        db.flush()
        for i,t in tokens.items():db.add(AuthSession(user_id=uid(i),token_hash=hashlib.sha256(t.encode()).hexdigest(),created_at=now,expires_at=now+timedelta(hours=1)))
    def scope(i,*,path='/api/v1/couples/me',duplicate=False):
        h=[] if i is None else [(b'authorization',('Bearer '+tokens[i]).encode())]
        if duplicate:h=h+h
        return dict(type='http',method='GET',path=path,root_path='',headers=h,asgi={'version':'3.0','spec_version':'2.4'},http_version='1.1',query_string=b'')
    async def receive():return {'type':'http.request','body':b'','more_body':False}
    from app.main import app
    async def request(i,**kw):
        frames=[]
        async def send(m):frames.append(m)
        await app(scope(i,**kw),receive,send)
        need(len(frames)>=2 and frames[0]['type']=='http.response.start','missing response')
        need((b'cache-control',b'no-store') in frames[0]['headers'],'missing no-store')
        return frames[0]['status'],json.loads(b''.join(m.get('body',b'') for m in frames[1:]))
    async def unit_bridge():
        # Exercise the cancellation/join mechanism via a real AnyIO worker,
        # without claiming SQLite supports the MySQL locking protocol.
        entered=asyncio.Event();cleaned=asyncio.Event();release=asyncio.Event();abort=asyncio.Event()
        async def send(m):
            entered.set()
            try:await asyncio.Future()
            finally:
                await release.wait();cleaned.set()
        class Bridge(CoupleMeSafeSendCandidate):
            def _forward(self,digest,send,abort):
                from_thread.run(managed_send,send,{'type':'http.response.start','status':200,'headers':[]},abort,8)
        probe=Bridge(factory);task=asyncio.create_task(probe(scope(1),receive,send));await asyncio.wait_for(entered.wait(),3)
        task.cancel();await asyncio.sleep(.1);need(not task.done() and not cleaned.is_set(),'worker abandoned during downstream cleanup');release.set()
        try:await asyncio.wait_for(task,3)
        except asyncio.CancelledError:pass
        else:raise RuntimeError('STOP: cancellation swallowed')
        need(cleaned.is_set(),'downstream cleanup missing');say('PASS: '+kind+'_COOPERATIVE_SEND_CANCEL_JOIN')
    async def boundary_checks():
        import httpx
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            health=await client.get('/health');need(health.status_code==200 and health.json().get('release_ready') is False,'health failed')
            headers={'Authorization':'Bearer '+tokens[1]}
            for method,path in [('GET','/docs'),('GET','/openapi.json'),('GET','/api/v1/decisions'),('POST','/api/v1/couples/invites'),('POST','/api/v1/couples/unlink/safety-exit'),('HEAD','/api/v1/couples/me'),('GET','/api/v1/couples/me/'),('GET','/api/v1/couples/%6de')]:
                r=await client.request(method,path,headers=headers);need(r.status_code==404,'boundary route exposed: '+method+' '+path)
        # raw path/root_path mismatch and websocket cannot fall through.
        for overrides in ({'root_path':'/proxy'},{'raw_path':b'/api/v1/couples/%6de'}):
            frames=[]
            async def capture(m):frames.append(m)
            await app(dict(scope(1),**overrides),receive,capture)
            need(frames[0]['status']==404,'ASGI alias exposed')
        frames=[]
        async def capture_ws(m):frames.append(m)
        await app({'type':'websocket','path':'/api/v1/couples/me'},receive,capture_ws)
        need(frames==[{'type':'websocket.close','code':1008}],'websocket exposed')
        # Exercise the exported application's real lifespan path, not a dummy ASGI app.
        lifecycle=iter([{'type':'lifespan.startup'},{'type':'lifespan.shutdown'}]);messages=[]
        async def life_receive():return next(lifecycle)
        async def life_send(m):messages.append(m)
        await app({'type':'lifespan','asgi':{'version':'3.0','spec_version':'2.0'},'state':{}},life_receive,life_send)
        need([m['type'] for m in messages]==['lifespan.startup.complete','lifespan.shutdown.complete'],'lifespan failed')
        say('PASS: '+kind+'_MAIN_BOUNDARY_HEALTH_AND_UNPROTECTED_ROUTES_DENIED')
        say('PASS: '+kind+'_MAIN_LIFESPAN')
    async def basic():
        need((await request(None))[0]==401,'missing auth');need((await request(1,duplicate=True))[0]==401,'duplicate auth')
        need((await request(1,path='/api/v1/decisions'))[0]==404,'unprotected route exposed')
        need((await request(1,path='/api/v1/couples/me/'))[0]==404,'alias exposed')
        if kind=='SQLITE':need((await request(1))[0]==503,'SQLite not fail-closed')
        else:need((await request(1))[0]==404,'unlinked request returned private data')
        say('PASS: '+kind+'_SAFE_SEND_ENTRY_FAIL_CLOSED')
        await boundary_checks()
        await unit_bridge()
    asyncio.run(basic())
    if kind!='MYSQL':return
    def bind(a,z):
        with factory() as db:
            with mysql_f02_single_user_scope(db,uid(a),'create'):
                code=create_couple_invite(db,inviter_user_id=uid(a),ttl_minutes=30)
        with factory() as db:
            with mysql_f02_accept_scope(db,uid(a),uid(z)):
                pair=accept_couple_invite(db,code=code,acceptor_user_id=uid(z));cid=pair.couple_id
        return cid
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
        except sa.exc.OperationalError as exc:return getattr(exc.orig,'args',(None,))[0]
    def verify_terminal(cid,a,z):
        with factory() as db:
            need(db.get(Couple,cid).status=='unlinked','terminal state')
            need(all(db.get(CurrentCoupleMembership,uid(i)) is None for i in (a,z)),'membership remains')
    async def run_case(a,z,position):
        cid=bind(a,z);entered=asyncio.Event();release=asyncio.Event();frames=[]
        async def send(m):
            if len(frames)==position:
                entered.set();await release.wait()
            frames.append(m)
        task=asyncio.create_task(app(scope(a),receive,send))
        try:
            await asyncio.wait_for(entered.wait(),4)
            need(await asyncio.to_thread(unlink,z)==1205,'unlink did not wait for actual send lock')
            with factory() as db:need(db.get(Couple,cid).status=='active','unlink committed while send paused')
        finally:release.set()
        await asyncio.wait_for(task,8)
        need([m['type'] for m in frames]==['http.response.start','http.response.body','http.response.body'],'frame sequence mismatch')
        need(frames[0]['status']==200 and all(m.get('body') for m in frames[1:]),'private body frames missing')
        need(frames[1]['more_body'] is True and frames[2]['more_body'] is False,'body termination')
        dto=json.loads(b''.join(m['body'] for m in frames[1:]));need(dto==dict(couple_id=str(cid),partner_a_id=str(uid(a)),partner_b_id=str(uid(z)),status='active'),'wrong locked DTO')
        need(await asyncio.to_thread(unlink,z)=='committed','unlink did not commit after send');verify_terminal(cid,a,z)
        need((await request(a))[0]==404 and (await request(z))[0]==404,'post-unlink GET leaked')
        say('PASS: MYSQL_LOCK_HELD_AT_'+('START' if position==0 else 'SECOND_BODY')+'_UNTIL_SEND_COMPLETE_AND_UNLINK_404')
    async def cancel_case():
        cid=bind(5,6);entered=asyncio.Event();cleaning=asyncio.Event();release=asyncio.Event();frames=[]
        async def send(m):
            if m['type']=='http.response.body':
                entered.set()
                try:await asyncio.Future()
                finally:cleaning.set();await release.wait()
            frames.append(m)
        task=asyncio.create_task(app(scope(5),receive,send))
        try:
            await asyncio.wait_for(entered.wait(),4);task.cancel();await asyncio.wait_for(cleaning.wait(),4)
            need(not task.done(),'request abandoned');need(await asyncio.to_thread(unlink,6)==1205,'lock released before canceled send cleaned')
        finally:release.set()
        try:await asyncio.wait_for(task,8)
        except asyncio.CancelledError:pass
        else:raise RuntimeError('STOP: cancellation swallowed')
        need(len(frames)==1 and frames[0]['type']=='http.response.start','body accepted after cancellation')
        need(await asyncio.to_thread(unlink,6)=='committed','cancelled worker lock not released');verify_terminal(cid,5,6)
        need((await request(5))[0]==404,'post-cancel unlink leak');say('PASS: MYSQL_CANCEL_CLEANUP_LOCK_HELD_THEN_UNLINK_404')
    async def revoked():
        cid=bind(7,8)
        with factory.begin() as db:db.execute(sa.update(AuthSession).where(AuthSession.user_id==uid(7)).values(revoked_at=now))
        need((await request(7))[0]==401,'revoked bearer received private data')
        status,dto=await request(8);need(status==200 and dto['couple_id']==str(cid),'valid partner denied')
        say('PASS: MYSQL_REVOKED_BEARER_DENIED_VALID_PARTNER_ALLOWED')
    try:
        asyncio.run(run_case(1,2,0));asyncio.run(run_case(3,4,2));asyncio.run(cancel_case());asyncio.run(revoked())
    finally:competitor.dispose()



def exercise(engine,b,migrate):
    from app.database import _session_factory
    need(not os.getenv('COUPLEJUDGE_DATABASE_URL'),'ambient application DB URL')
    url=engine.url
    need((url.get_backend_name()=='sqlite' and Path(url.database).resolve().name=='send_synthetic.sqlite3') or (url.get_backend_name()=='mysql' and url.host=='127.0.0.1'),'not isolated target')
    _session_factory.cache_clear()
    os.environ['COUPLEJUDGE_DATABASE_URL']=url.render_as_string(hide_password=False)
    try:
        factory=_session_factory()
        need(factory.kw['bind'].url==url,'actual factory URL mismatch')
        if url.get_backend_name()=='mysql':
            with factory.kw['bind'].connect() as c:need(c.get_isolation_level()=='READ COMMITTED','actual factory isolation mismatch')
        exercise_inner(engine,b,migrate)
    finally:
        try:_session_factory().kw['bind'].dispose()
        finally:
            _session_factory.cache_clear();os.environ.pop('COUPLEJUDGE_DATABASE_URL',None)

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
    source=last
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'5A exact baseline mismatch')
    say('PASS: SAFE_SEND_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_5B_MAIN_R1_'+stamp);run=root/'Testing/Runs'/('B4_5B_MAIN_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_5b_main_r1.py')
    b=target/'backend';shutil.copytree(b0,b);patch(b);built=manifest(b)
    need({k for k in set(original)|set(built) if original.get(k)!=built.get(k)}==set(PATCH),'unexpected patch difference')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.5B restricted app.main; only health and locked MySQL GET. No network or supervisor certification.\nV1_NO_GO\n');say('PASS: B4_5B_CANDIDATE_BUILT')
    sys.path.insert(0,str(b))
    report=dict(sqlite_negative_and_bridge_passed=False,mysql_safe_send_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_safe_send_installed=False,external_network_tested=False,noncooperative_supervisor_tested=False,full_app_tested=False,restricted_main_tested=False,release_status='V1_NO_GO')
    try:
        engine=sa.create_engine(sa.engine.URL.create('sqlite+pysqlite',database=str(run/'send_synthetic.sqlite3')))
        @sa.event.listens_for(engine,'connect')
        def fk(conn,record):conn.execute('PRAGMA foreign_keys=ON')
        try:exercise(engine,b,f02.migrate)
        finally:engine.dispose()
        report['sqlite_negative_and_bridge_passed']=True
        owner.test=lambda engine,backend,new:exercise(engine,b,f02.migrate)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_safe_send_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
        report['restricted_main_tested']=report['sqlite_negative_and_bridge_passed'] and report['mysql_safe_send_passed']
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_5b_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_negative_and_bridge_passed','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged','restricted_main_tested')),'B4.5B gate failed');say('PASS: B4_5B_RESTRICTED_MAIN_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
