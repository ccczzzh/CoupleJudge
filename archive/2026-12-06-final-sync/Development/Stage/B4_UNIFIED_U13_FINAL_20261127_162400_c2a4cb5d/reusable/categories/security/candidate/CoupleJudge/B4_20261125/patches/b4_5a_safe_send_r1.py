PATCH={'app/services/g01_mysql_read_scope_v1.py': '77u/IiIiUDgtRjZJLjNDLTRDLTE6IGV4cGVyaW1lbnRhbCBNeVNRTCBzaGFyZWQgR0VUIHNjb3BlLgoKU1RBR0UgT05MWS4gTm90IGNvbm5lY3RlZCB0byBleGlzdGluZyBBUEkgcm91dGVzLgoKQ2FsbCBhdCB0aGUgdmVyeSBiZWdpbm5pbmcgb2YgZWFjaCByZWdpc3RlcmVkIHByaXZhdGUgR0VULgpBbGwgcHJpdmF0ZSBxdWVyaWVzLCByZXNwb25zZSBEVE8gY29uc3RydWN0aW9uIGFuZCBzZW5zaXRpdmUKZmllbGQgc2VsZWN0aW9uIG11c3QgdGFrZSBwbGFjZSBJTlNJREUgdGhpcyBzY29wZS4KCkNhbGxlciBtdXN0IHVzZSBhIGZyZXNoIFNlc3Npb24gdHJhbnNhY3Rpb24gYW5kIG11c3Qgbm90CnJldHVybiBPUk0gb2JqZWN0cyByZXF1aXJpbmcgbGF0ZXIgZGF0YWJhc2UgYWNjZXNzLgoKVGhpcyBkb2VzIE5PVCBhdXRob3JpemUgd3JpdGUgb3BlcmF0aW9ucy4KIiIiCgpmcm9tIGNvbnRleHRsaWIgaW1wb3J0IGNvbnRleHRtYW5hZ2VyCmZyb20gdXVpZCBpbXBvcnQgVVVJRAoKZnJvbSBzcWxhbGNoZW15Lm9ybSBpbXBvcnQgU2Vzc2lvbgoKZnJvbSBhcHAuc2VydmljZXMuY291cGxlX2FjY2VzcyBpbXBvcnQgKAogICAgQ3VycmVudENvdXBsZUNvbnRleHQsCiAgICBHMDFSZWxhdGlvbnNoaXBVbmF2YWlsYWJsZSwKKQoKZnJvbSBhcHAuc2VydmljZXMuZzAxX215c3FsX2xvY2tfdjIgaW1wb3J0ICgKICAgIE15U1FMU3RhZ2VQcm90b2NvbEVycm9yLAogICAgbG9ja19jdXJyZW50X3BhaXIsCikKCgpkZWYgX2Fzc2VydF9teXNxbChzZXNzaW9uOiBTZXNzaW9uKSAtPiBOb25lOgogICAgaWYgc2Vzc2lvbi5nZXRfYmluZCgpLmRpYWxlY3QubmFtZSAhPSAibXlzcWwiOgogICAgICAgIHJhaXNlIE15U1FMU3RhZ2VQcm90b2NvbEVycm9yKAogICAgICAgICAgICAiTXlTUUwgc2hhcmVkLXJlYWQgc2NvcGUgb25seSIKICAgICAgICApCgoKZGVmIHJlcXVpcmVfbG9ja2VkX3RhcmdldCgKICAgIHNlc3Npb246IFNlc3Npb24sCiAgICBjb250ZXh0OiBDdXJyZW50Q291cGxlQ29udGV4dCwKICAgIHJlcXVlc3RlZF9jb3VwbGVfaWQ6IFVVSUQsCikgLT4gQ3VycmVudENvdXBsZUNvbnRleHQ6CiAgICAiIiJDaGVjayBhbiBleGFjdCB0YXJnZXQgd2hpbGUgdGhlIHNoYXJlZCBsb2NrIGlzIHN0aWxsIGhlbGQuIiIiCiAgICBpZiBub3QgaXNpbnN0YW5jZShyZXF1ZXN0ZWRfY291cGxlX2lkLCBVVUlEKToKICAgICAgICByYWlzZSBUeXBlRXJyb3IoIlRhcmdldCBjb3VwbGUgSUQgbXVzdCBiZSBVVUlEIikKCiAgICBpZiBub3QgaXNpbnN0YW5jZShjb250ZXh0LCBDdXJyZW50Q291cGxlQ29udGV4dCk6CiAgICAgICAgcmFpc2UgVHlwZUVycm9yKCJDdXJyZW50Q291cGxlQ29udGV4dCByZXF1aXJlZCIpCgogICAgdHhuID0gc2Vzc2lvbi5nZXRfdHJhbnNhY3Rpb24oKQogICAgY2xhaW0gPSBzZXNzaW9uLmluZm8uZ2V0KCJfcDhmNmlfbXlzcWxfY2xhaW0iKQoKICAgIGlmICgKICAgICAgICB0eG4gaXMgTm9uZQogICAgICAgIG9yIG5vdCB0eG4uaXNfYWN0aXZlCiAgICAgICAgb3Igbm90IGlzaW5zdGFuY2UoY2xhaW0sIHR1cGxlKQogICAgICAgIG9yIGxlbihjbGFpbSkgIT0gMwogICAgICAgIG9yIGNsYWltWzBdIGlzIG5vdCB0eG4KICAgICAgICBvciBjbGFpbVsxXSAhPSAic2hhcmVkIgogICAgICAgIG9yIGNsYWltWzJdICE9IGNvbnRleHQuY291cGxlX2lkCiAgICApOgogICAgICAgIHJhaXNlIE15U1FMU3RhZ2VQcm90b2NvbEVycm9yKAogICAgICAgICAgICAiQWN0aXZlIHNoYXJlZCBNeVNRTCBsb2NrIGNsYWltIHJlcXVpcmVkIgogICAgICAgICkKCiAgICBpZiByZXF1ZXN0ZWRfY291cGxlX2lkICE9IGNvbnRleHQuY291cGxlX2lkOgogICAgICAgIHJhaXNlIEcwMVJlbGF0aW9uc2hpcFVuYXZhaWxhYmxlKAogICAgICAgICAgICAi5YWx5Lqr6LWE5rqQ5LiN5a2Y5ZyoIgogICAgICAgICkKCiAgICByZXR1cm4gY29udGV4dAoKCkBjb250ZXh0bWFuYWdlcgpkZWYgbXlzcWxfY3VycmVudF9yZWFkX3Njb3BlKAogICAgc2Vzc2lvbjogU2Vzc2lvbiwKICAgIGFjdG9yOiBVVUlELAogICAgKiwKICAgIHJlcXVlc3RlZF9jb3VwbGVfaWQ6IFVVSUQgfCBOb25lID0gTm9uZSwKICAgIGFsbG93X3BhdXNlZDogYm9vbCA9IEZhbHNlLAopOgogICAgIiIiSG9sZCBNeVNRTCBzaGFyZWQgbG9ja3MgdGhyb3VnaG91dCBhIHByaXZhdGUgR0VUIG9wZXJhdGlvbi4KCiAgICBGb3IgY2FzZV9pZCByb3V0ZXM6CiAgICAgIDEuIEVudGVyIHRoaXMgc2NvcGUgQkVGT1JFIGZldGNoaW5nIHRoZSBjYXNlLgogICAgICAyLiBGZXRjaCBEZWNpc2lvbiBpbnNpZGUgdGhlIHNjb3BlLgogICAgICAzLiBDYWxsIHJlcXVpcmVfbG9ja2VkX3RhcmdldCB3aXRoIERlY2lzaW9uLmNvdXBsZV9pZC4KICAgICAgNC4gQnVpbGQgdGhlIGNvbXBsZXRlIHJlc3BvbnNlIERUTyBpbnNpZGUgdGhlIHNjb3BlLgoKICAgIEZvciBjb3VwbGVfaWQgcm91dGVzLCBwYXNzIHRoZSByZXF1ZXN0ZWQgY291cGxlIElEIGRpcmVjdGx5LgoKICAgIFRoaXMgZnVuY3Rpb24gb3ducyB0aGUgcmVhZCB0cmFuc2FjdGlvbiwgbm90IGF1dGhlbnRpY2F0aW9uLgogICAgIiIiCiAgICBpZiBub3QgaXNpbnN0YW5jZShzZXNzaW9uLCBTZXNzaW9uKToKICAgICAgICByYWlzZSBUeXBlRXJyb3IoIlNRTEFsY2hlbXkgU2Vzc2lvbiByZXF1aXJlZCIpCgogICAgaWYgbm90IGlzaW5zdGFuY2UoYWN0b3IsIFVVSUQpOgogICAgICAgIHJhaXNlIFR5cGVFcnJvcigiQXV0aGVudGljYXRlZCBhY3RvciBVVUlEIHJlcXVpcmVkIikKCiAgICBpZiAoCiAgICAgICAgcmVxdWVzdGVkX2NvdXBsZV9pZCBpcyBub3QgTm9uZQogICAgICAgIGFuZCBub3QgaXNpbnN0YW5jZShyZXF1ZXN0ZWRfY291cGxlX2lkLCBVVUlEKQogICAgKToKICAgICAgICByYWlzZSBUeXBlRXJyb3IoIlJlcXVlc3RlZCBjb3VwbGUgSUQgbXVzdCBiZSBVVUlEIikKCiAgICBpZiB0eXBlKGFsbG93X3BhdXNlZCkgaXMgbm90IGJvb2w6CiAgICAgICAgcmFpc2UgVHlwZUVycm9yKCJhbGxvd19wYXVzZWQgbXVzdCBiZSBib29sIikKCiAgICBpZiAoCiAgICAgICAgc2Vzc2lvbi5nZXRfdHJhbnNhY3Rpb24oKSBpcyBub3QgTm9uZQogICAgICAgIG9yIHNlc3Npb24uaW5fbmVzdGVkX3RyYW5zYWN0aW9uKCkKICAgICk6CiAgICAgICAgcmFpc2UgTXlTUUxTdGFnZVByb3RvY29sRXJyb3IoCiAgICAgICAgICAgICJGcmVzaCBvdXRlciByZWFkIHRyYW5zYWN0aW9uIHJlcXVpcmVkIgogICAgICAgICkKCiAgICBpZiAoCiAgICAgICAgc2Vzc2lvbi5uZXcKICAgICAgICBvciBzZXNzaW9uLmRpcnR5CiAgICAgICAgb3Igc2Vzc2lvbi5kZWxldGVkCiAgICAgICAgb3Igc2Vzc2lvbi5pZGVudGl0eV9tYXAKICAgICk6CiAgICAgICAgcmFpc2UgTXlTUUxTdGFnZVByb3RvY29sRXJyb3IoCiAgICAgICAgICAgICJSZWFkIHNjb3BlIHJlcXVpcmVzIGEgZnJlc2ggT1JNIHN0YXRlIgogICAgICAgICkKCiAgICBfYXNzZXJ0X215c3FsKHNlc3Npb24pCgogICAgd2l0aCBzZXNzaW9uLmJlZ2luKCk6CiAgICAgICAgY3VycmVudCA9IGxvY2tfY3VycmVudF9wYWlyKAogICAgICAgICAgICBzZXNzaW9uLAogICAgICAgICAgICBhY3RvciwKICAgICAgICAgICAgZXhjbHVzaXZlPUZhbHNlLAogICAgICAgICkKCiAgICAgICAgaWYgY3VycmVudC5zdGF0dXMgIT0gImFjdGl2ZSIgYW5kIG5vdCAoCiAgICAgICAgICAgIGFsbG93X3BhdXNlZCBhbmQgY3VycmVudC5zdGF0dXMgPT0gInBhdXNlZCIKICAgICAgICApOgogICAgICAgICAgICByYWlzZSBHMDFSZWxhdGlvbnNoaXBVbmF2YWlsYWJsZSgKICAgICAgICAgICAgICAgICLlhbHkuqvotYTmupDkuI3lrZjlnKgiCiAgICAgICAgICAgICkKCiAgICAgICAgaWYgcmVxdWVzdGVkX2NvdXBsZV9pZCBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmVxdWlyZV9sb2NrZWRfdGFyZ2V0KAogICAgICAgICAgICAgICAgc2Vzc2lvbiwKICAgICAgICAgICAgICAgIGN1cnJlbnQsCiAgICAgICAgICAgICAgICByZXF1ZXN0ZWRfY291cGxlX2lkLAogICAgICAgICAgICApCgogICAgICAgICMgTG9jayByZW1haW5zIGhlbGQgd2hpbGUgY2FsbGVyIHJlYWRzIGFuZCBidWlsZHMgaXRzIERUTy4KICAgICAgICB5aWVsZCBjdXJyZW50DQo=', 'app/services/g01_couple_me_safe_send_candidate.py': 'IiIiQjQuNUEgaXNvbGF0ZWQgTXlTUUwgL2NvdXBsZXMvbWUgQVNHSSBjYW5kaWRhdGU7IG5vdCBwcm9kdWN0aW9uIHdpcmluZy4KQSBzdHVjayBkb3duc3RyZWFtIHNlbmQgcmVxdWlyZXMgZXh0ZXJuYWwgZmFpbC1zdG9wIHN1cGVydmlzaW9uIChub3QgaGVyZSkuCk5vIHByaXZhdGUgcmVzcG9uc2UgaXMgY29uc3RydWN0ZWQgb3V0c2lkZSB0aGUgcmVsYXRpb25zaGlwIHRyYW5zYWN0aW9uLgoiIiIKaW1wb3J0IGFzeW5jaW8KaW1wb3J0IGhhc2hsaWIKaW1wb3J0IHRpbWUKZnJvbSBkYXRldGltZSBpbXBvcnQgZGF0ZXRpbWUsIHRpbWV6b25lCmZyb20gdXVpZCBpbXBvcnQgVVVJRApmcm9tIGFueWlvIGltcG9ydCBDYW5jZWxTY29wZSwgZmFpbF9hZnRlciwgZnJvbV90aHJlYWQsIHRvX3RocmVhZApmcm9tIGZhc3RhcGkucmVzcG9uc2VzIGltcG9ydCBKU09OUmVzcG9uc2UKZnJvbSBzcWxhbGNoZW15IGltcG9ydCBzZWxlY3QKZnJvbSBzcWxhbGNoZW15Lm9ybSBpbXBvcnQgU2Vzc2lvbgpmcm9tIGFwcC5tb2RlbHMgaW1wb3J0IEF1dGhTZXNzaW9uCmZyb20gYXBwLnNjaGVtYXMuY291cGxlcyBpbXBvcnQgQ291cGxlUmVzdWx0CmZyb20gYXBwLnNlcnZpY2VzLmNvdXBsZV9hY2Nlc3MgaW1wb3J0IEcwMU1lbWJlcnNoaXBDb25mbGljdCwgRzAxUmVsYXRpb25zaGlwVW5hdmFpbGFibGUKZnJvbSBhcHAuc2VydmljZXMuZzAxX215c3FsX3JlYWRfc2NvcGVfdjEgaW1wb3J0IG15c3FsX2N1cnJlbnRfcmVhZF9zY29wZQoKCmRlZiBkaWdlc3RfYmVhcmVyKHNjb3BlKToKICAgIHZhbHMgPSBbdiBmb3IgaywgdiBpbiBzY29wZS5nZXQoJ2hlYWRlcnMnLCBbXSkgaWYgay5sb3dlcigpID09IGInYXV0aG9yaXphdGlvbiddCiAgICBpZiBsZW4odmFscykgIT0gMSBvciBub3QgdmFsc1swXS5zdGFydHN3aXRoKGInQmVhcmVyICcpOgogICAgICAgIHJldHVybiBOb25lCiAgICB0b2tlbiA9IHZhbHNbMF1bNzpdCiAgICBpZiBsZW4odG9rZW4pICE9IDQzIG9yIGFueShjIG5vdCBpbiBiJ0FCQ0RFRkdISUpLTE1OT1BRUlNUVVZXWFlaYWJjZGVmZ2hpamtsbW5vcHFyc3R1dnd4eXowMTIzNDU2Nzg5LV8nIGZvciBjIGluIHRva2VuKToKICAgICAgICByZXR1cm4gTm9uZQogICAgcmV0dXJuIGhhc2hsaWIuc2hhMjU2KHRva2VuKS5oZXhkaWdlc3QoKQoKCmRlZiBub3coKToKICAgIHJldHVybiBkYXRldGltZS5ub3codGltZXpvbmUudXRjKS5yZXBsYWNlKHR6aW5mbz1Ob25lKQoKCmFzeW5jIGRlZiBtYW5hZ2VkX3NlbmQoc2VuZCwgbWVzc2FnZSwgYWJvcnQsIHNlY29uZHMpOgogICAgaWYgYWJvcnQuaXNfc2V0KCk6CiAgICAgICAgcmFpc2UgYXN5bmNpby5DYW5jZWxsZWRFcnJvcigpCiAgICB0YXNrID0gYXN5bmNpby5jcmVhdGVfdGFzayhzZW5kKG1lc3NhZ2UpKQogICAgd2F0Y2hlciA9IGFzeW5jaW8uY3JlYXRlX3Rhc2soYWJvcnQud2FpdCgpKQogICAgdHJ5OgogICAgICAgIHdpdGggZmFpbF9hZnRlcihzZWNvbmRzKToKICAgICAgICAgICAgZG9uZSwgXyA9IGF3YWl0IGFzeW5jaW8ud2FpdCgodGFzaywgd2F0Y2hlciksIHJldHVybl93aGVuPWFzeW5jaW8uRklSU1RfQ09NUExFVEVEKQogICAgICAgICAgICBpZiB3YXRjaGVyIGluIGRvbmUgb3IgYWJvcnQuaXNfc2V0KCk6CiAgICAgICAgICAgICAgICByYWlzZSBhc3luY2lvLkNhbmNlbGxlZEVycm9yKCkKICAgICAgICAgICAgYXdhaXQgdGFzawogICAgZmluYWxseToKICAgICAgICAjIE5ldmVyIGxldCBhbiBvd25lZCBkb3duc3RyZWFtIHNlbmQgb3V0bGl2ZSB0aGUgbG9jay4gVGhpcyBtYXkKICAgICAgICAjIGludGVudGlvbmFsbHkgd2FpdCBmb3JldmVyIGZvciBhIG5vbmNvb3BlcmF0aXZlIHNlbmRlcjsgc3VwZXJ2aXNvciBwZW5kaW5nLgogICAgICAgIGZvciB0IGluICh0YXNrLCB3YXRjaGVyKToKICAgICAgICAgICAgaWYgbm90IHQuZG9uZSgpOgogICAgICAgICAgICAgICAgdC5jYW5jZWwoKQogICAgICAgIHdpdGggQ2FuY2VsU2NvcGUoc2hpZWxkPVRydWUpOgogICAgICAgICAgICBhd2FpdCBhc3luY2lvLmdhdGhlcih0YXNrLCB3YXRjaGVyLCByZXR1cm5fZXhjZXB0aW9ucz1UcnVlKQoKCmNsYXNzIENvdXBsZU1lU2FmZVNlbmRDYW5kaWRhdGU6CiAgICBkZWYgX19pbml0X18oc2VsZiwgc2Vzc2lvbl9mYWN0b3J5LCAqLCBzZW5kX3dpbmRvd19zZWNvbmRzPTUuMCk6CiAgICAgICAgaWYgbm90IGNhbGxhYmxlKHNlc3Npb25fZmFjdG9yeSkgb3Igbm90IDAuMSA8PSBzZW5kX3dpbmRvd19zZWNvbmRzIDw9IDEwOgogICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCdJbnZhbGlkIGNhbmRpZGF0ZSBjb25maWd1cmF0aW9uJykKICAgICAgICBzZWxmLmZhY3RvcnkgPSBzZXNzaW9uX2ZhY3RvcnkKICAgICAgICBzZWxmLndpbmRvdyA9IGZsb2F0KHNlbmRfd2luZG93X3NlY29uZHMpCgogICAgZGVmIF9mb3J3YXJkKHNlbGYsIGRpZ2VzdCwgc2VuZCwgYWJvcnQpOgogICAgICAgIHN0YXJ0ZWQgPSBGYWxzZQogICAgICAgIHRyeToKICAgICAgICAgICAgd2l0aCBzZWxmLmZhY3RvcnkoKSBhcyBsb29rdXA6CiAgICAgICAgICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShsb29rdXAsIFNlc3Npb24pIG9yIGxvb2t1cC5nZXRfYmluZCgpLmRpYWxlY3QubmFtZSAhPSAnbXlzcWwnOgogICAgICAgICAgICAgICAgICAgIHJldHVybiA1MDMKICAgICAgICAgICAgICAgIGFjdG9yID0gbG9va3VwLnNjYWxhcihzZWxlY3QoQXV0aFNlc3Npb24udXNlcl9pZCkud2hlcmUoCiAgICAgICAgICAgICAgICAgICAgQXV0aFNlc3Npb24udG9rZW5faGFzaCA9PSBkaWdlc3QsIEF1dGhTZXNzaW9uLnJldm9rZWRfYXQuaXNfKE5vbmUpLCBBdXRoU2Vzc2lvbi5leHBpcmVzX2F0ID4gbm93KCkpKQogICAgICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShhY3RvciwgVVVJRCk6CiAgICAgICAgICAgICAgICByZXR1cm4gNDAxCiAgICAgICAgICAgIHdpdGggc2VsZi5mYWN0b3J5KCkgYXMgZGI6CiAgICAgICAgICAgICAgICB3aXRoIG15c3FsX2N1cnJlbnRfcmVhZF9zY29wZShkYiwgYWN0b3IpIGFzIGN1cnJlbnQ6CiAgICAgICAgICAgICAgICAgICAgY3JlZGVudGlhbCA9IGRiLnNjYWxhcihzZWxlY3QoQXV0aFNlc3Npb24uc2Vzc2lvbl9pZCkud2hlcmUoCiAgICAgICAgICAgICAgICAgICAgICAgIEF1dGhTZXNzaW9uLnRva2VuX2hhc2ggPT0gZGlnZXN0LCBBdXRoU2Vzc2lvbi51c2VyX2lkID09IGFjdG9yLAogICAgICAgICAgICAgICAgICAgICAgICBBdXRoU2Vzc2lvbi5yZXZva2VkX2F0LmlzXyhOb25lKSwgQXV0aFNlc3Npb24uZXhwaXJlc19hdCA+IG5vdygpKS53aXRoX2Zvcl91cGRhdGUocmVhZD1UcnVlKSkKICAgICAgICAgICAgICAgICAgICBpZiBjcmVkZW50aWFsIGlzIE5vbmU6CiAgICAgICAgICAgICAgICAgICAgICAgIHJldHVybiA0MDEKICAgICAgICAgICAgICAgICAgICAjIENvbnN0cnVjdCBhbmQgZW5jb2RlIHRoZSBhcHByb3ZlZCBEVE8gaW4gdGhlIHNhbWUgdHJhbnNhY3Rpb24uCiAgICAgICAgICAgICAgICAgICAgZHRvID0gQ291cGxlUmVzdWx0KGNvdXBsZV9pZD1jdXJyZW50LmNvdXBsZV9pZCwgcGFydG5lcl9hX2lkPWN1cnJlbnQucGFydG5lcl9hX2lkLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBwYXJ0bmVyX2JfaWQ9Y3VycmVudC5wYXJ0bmVyX2JfaWQsIHN0YXR1cz1jdXJyZW50LnN0YXR1cykKICAgICAgICAgICAgICAgICAgICByZXNwb25zZSA9IEpTT05SZXNwb25zZShkdG8ubW9kZWxfZHVtcChtb2RlPSdqc29uJyksIGhlYWRlcnM9eydDYWNoZS1Db250cm9sJzonbm8tc3RvcmUnfSkKICAgICAgICAgICAgICAgICAgICBkZWFkbGluZSA9IHRpbWUubW9ub3RvbmljKCkgKyBzZWxmLndpbmRvdwogICAgICAgICAgICAgICAgICAgICMgRGVsaWJlcmF0ZWx5IHVzZSB0d28gbm9uZW1wdHkgYm9keSBmcmFtZXMgdG8gZXhlcmNpc2UgdGhlCiAgICAgICAgICAgICAgICAgICAgIyBhY3R1YWwgbXVsdGktZnJhbWUgY29udHJhY3Qgb24gdGhpcyBjYW5kaWRhdGUuIE5vIHN0cmVhbWluZyBpbnB1dC4KICAgICAgICAgICAgICAgICAgICBib2R5ID0gcmVzcG9uc2UuYm9keTsgaGFsZiA9IGxlbihib2R5KS8vMgogICAgICAgICAgICAgICAgICAgIGZyYW1lcyA9IFt7J3R5cGUnOidodHRwLnJlc3BvbnNlLnN0YXJ0Jywnc3RhdHVzJzoyMDAsJ2hlYWRlcnMnOnJlc3BvbnNlLnJhd19oZWFkZXJzfSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgeyd0eXBlJzonaHR0cC5yZXNwb25zZS5ib2R5JywnYm9keSc6Ym9keVs6aGFsZl0sJ21vcmVfYm9keSc6VHJ1ZX0sCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHsndHlwZSc6J2h0dHAucmVzcG9uc2UuYm9keScsJ2JvZHknOmJvZHlbaGFsZjpdLCdtb3JlX2JvZHknOkZhbHNlfV0KICAgICAgICAgICAgICAgICAgICBmb3IgZnJhbWUgaW4gZnJhbWVzOgogICAgICAgICAgICAgICAgICAgICAgICByZW1haW5pbmcgPSBkZWFkbGluZSAtIHRpbWUubW9ub3RvbmljKCkKICAgICAgICAgICAgICAgICAgICAgICAgaWYgcmVtYWluaW5nIDw9IDA6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICByYWlzZSBUaW1lb3V0RXJyb3IoJ1NlbmQgd2luZG93IGV4cGlyZWQnKQogICAgICAgICAgICAgICAgICAgICAgICBzdGFydGVkID0gVHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICBmcm9tX3RocmVhZC5ydW4obWFuYWdlZF9zZW5kLCBzZW5kLCBmcmFtZSwgYWJvcnQsIHJlbWFpbmluZykKICAgICAgICAgICAgcmV0dXJuIE5vbmUKICAgICAgICBleGNlcHQgKEcwMU1lbWJlcnNoaXBDb25mbGljdCwgRzAxUmVsYXRpb25zaGlwVW5hdmFpbGFibGUpOgogICAgICAgICAgICBpZiBzdGFydGVkOgogICAgICAgICAgICAgICAgcmFpc2UKICAgICAgICAgICAgcmV0dXJuIDQwNAoKICAgIGFzeW5jIGRlZiBfX2NhbGxfXyhzZWxmLCBzY29wZSwgcmVjZWl2ZSwgc2VuZCk6CiAgICAgICAgaWYgc2NvcGUuZ2V0KCd0eXBlJykgIT0gJ2h0dHAnOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ0hUVFAgb25seSBjYW5kaWRhdGUnKQogICAgICAgIGFzeW5jIGRlZiBkZW55KHN0YXR1cyk6CiAgICAgICAgICAgIGF3YWl0IEpTT05SZXNwb25zZSh7J2RldGFpbCc6J1VuYXZhaWxhYmxlJ30sIHN0YXR1c19jb2RlPXN0YXR1cywKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGhlYWRlcnM9eydDYWNoZS1Db250cm9sJzonbm8tc3RvcmUnLCAqKih7J1dXVy1BdXRoZW50aWNhdGUnOidCZWFyZXInfSBpZiBzdGF0dXM9PTQwMSBlbHNlIHt9KX0pKHNjb3BlLHJlY2VpdmUsc2VuZCkKICAgICAgICBpZiAoc2NvcGUuZ2V0KCdtZXRob2QnKSwgc2NvcGUuZ2V0KCdwYXRoJyksIHNjb3BlLmdldCgncm9vdF9wYXRoJywnJykpICE9ICgnR0VUJywnL2FwaS92MS9jb3VwbGVzL21lJywnJyk6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBkZW55KDQwNCkKICAgICAgICBkaWdlc3QgPSBkaWdlc3RfYmVhcmVyKHNjb3BlKQogICAgICAgIGlmIGRpZ2VzdCBpcyBOb25lOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgZGVueSg0MDEpCiAgICAgICAgYWJvcnQgPSBhc3luY2lvLkV2ZW50KCkKICAgICAgICBhc3luYyBkZWYgd29ya2VyKCk6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCB0b190aHJlYWQucnVuX3N5bmMoc2VsZi5fZm9yd2FyZCwgZGlnZXN0LCBzZW5kLCBhYm9ydCwgYWJhbmRvbl9vbl9jYW5jZWw9RmFsc2UpCiAgICAgICAgdGFzayA9IGFzeW5jaW8uY3JlYXRlX3Rhc2sod29ya2VyKCkpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBkZW5pYWwgPSBhd2FpdCBhc3luY2lvLnNoaWVsZCh0YXNrKQogICAgICAgIGV4Y2VwdCBhc3luY2lvLkNhbmNlbGxlZEVycm9yOgogICAgICAgICAgICBhYm9ydC5zZXQoKQogICAgICAgICAgICAjIFJlcXVlc3QgY2FuY2VsbGF0aW9uIGlzIG5vdCBwZXJtaXNzaW9uIHRvIGFiYW5kb24gYSBEQiB3b3JrZXIuCiAgICAgICAgICAgIHdoaWxlIG5vdCB0YXNrLmRvbmUoKToKICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICBhd2FpdCBhc3luY2lvLnNoaWVsZCh0YXNrKQogICAgICAgICAgICAgICAgZXhjZXB0IGFzeW5jaW8uQ2FuY2VsbGVkRXJyb3I6CiAgICAgICAgICAgICAgICAgICAgY29udGludWUKICAgICAgICAgICAgICAgIGV4Y2VwdCBCYXNlRXhjZXB0aW9uOgogICAgICAgICAgICAgICAgICAgIGJyZWFrCiAgICAgICAgICAgIGlmIHRhc2suZG9uZSgpOgogICAgICAgICAgICAgICAgdHJ5OiB0YXNrLnJlc3VsdCgpCiAgICAgICAgICAgICAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjogcGFzcwogICAgICAgICAgICByYWlzZQogICAgICAgIGlmIGRlbmlhbCBpcyBub3QgTm9uZToKICAgICAgICAgICAgYXdhaXQgZGVueShkZW5pYWwpCg=='}
"""B4.5A: isolated MySQL direct locked ASGI send candidate."""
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
        p=b/name; need(not p.exists(), "candidate module already exists: "+name); p.write_bytes(base64.b64decode(encoded))
    for p in b.rglob('*.py'):compile(p.read_bytes(),str(p),'exec')

def exercise(engine,b,migrate):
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
    app=CoupleMeSafeSendCandidate(factory,send_window_seconds=8)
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
    async def basic():
        need((await request(None))[0]==401,'missing auth');need((await request(1,duplicate=True))[0]==401,'duplicate auth')
        need((await request(1,path='/api/v1/decisions'))[0]==404,'unprotected route exposed')
        need((await request(1,path='/api/v1/couples/me/'))[0]==404,'alias exposed')
        if kind=='SQLITE':need((await request(1))[0]==503,'SQLite not fail-closed')
        else:need((await request(1))[0]==404,'unlinked request returned private data')
        say('PASS: '+kind+'_SAFE_SEND_ENTRY_FAIL_CLOSED')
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
    source=last
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'B2B exact baseline mismatch')
    say('PASS: B2B_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_5A_SAFE_SEND_R1_'+stamp);run=root/'Testing/Runs'/('B4_5A_SAFE_SEND_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_5a_safe_send_r1.py')
    b=target/'backend';shutil.copytree(b0,b);patch(b);built=manifest(b)
    need({k for k in set(original)|set(built) if original.get(k)!=built.get(k)}==set(PATCH),'unexpected patch difference')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.5A isolated direct locked ASGI GET; not wired in main. SQLite denied, other routes denied. No network or supervisor certification.\nV1_NO_GO\n');say('PASS: B4_5A_CANDIDATE_BUILT')
    sys.path.insert(0,str(b))
    report=dict(sqlite_negative_and_bridge_passed=False,mysql_safe_send_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_safe_send_installed=False,external_network_tested=False,noncooperative_supervisor_tested=False,full_app_tested=False,release_status='V1_NO_GO')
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
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_5a_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_negative_and_bridge_passed','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')),'B4.5A gate failed');say('PASS: B4_5A_ISOLATED_SEND_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
