PATCH={'app/main.py': 'IiIiQjQuNUIgcmVzdHJpY3RlZCBmdWxsIGFwcGxpY2F0aW9uIGNhbmRpZGF0ZS4gTk9UIGEgcmVsZWFzZSBlbnRyeXBvaW50LiIiIgpmcm9tIGZhc3RhcGkgaW1wb3J0IEZhc3RBUEkKZnJvbSBmYXN0YXBpLnJlc3BvbnNlcyBpbXBvcnQgSlNPTlJlc3BvbnNlCmZyb20gYXBwLmRhdGFiYXNlIGltcG9ydCBfc2Vzc2lvbl9mYWN0b3J5CmZyb20gYXBwLnNlcnZpY2VzLmcwMV91bmxpbmtfYm91bmRhcnlfY2FuZGlkYXRlIGltcG9ydCBVbmxpbmtCb3VuZGFyeSwgdW5saW5rX3JvdXRlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9hY2NvdW50X2ludml0ZV9ib3VuZGFyeV9jYW5kaWRhdGUgaW1wb3J0IEFjY291bnRJbnZpdGVCb3VuZGFyeSwgYWNjb3VudF9yb3V0ZQpmcm9tIGFwcC5zZXJ2aWNlcy5nMDFfYnVzaW5lc3Nfd3JpdGVfc2FmZV9zZW5kX2NhbmRpZGF0ZSBpbXBvcnQgQnVzaW5lc3NXcml0ZVNhZmVTZW5kLCB3cml0ZV9yb3V0ZQpmcm9tIGFwcC5zZXJ2aWNlcy5nMDFfcHJpdmF0ZV9nZXRfcmVnaXN0cnlfY2FuZGlkYXRlIGltcG9ydCByb3V0ZV9mb3IKZnJvbSBhcHAuc2VydmljZXMuZzAxX2NvdXBsZV9tZV9zYWZlX3NlbmRfY2FuZGlkYXRlIGltcG9ydCBDb3VwbGVNZVNhZmVTZW5kQ2FuZGlkYXRlCmZyb20gYXBwLmFwaS5hdXRoIGltcG9ydCByb3V0ZXIgYXMgYXV0aF9yb3V0ZXIKZnJvbSBhcHAuYXBpLmNvdXBsZXMgaW1wb3J0IHJvdXRlciBhcyBjb3VwbGVzX3JvdXRlcgpmcm9tIGFwcC5hcGkuZGVjaXNpb25zIGltcG9ydCByb3V0ZXIgYXMgZGVjaXNpb25zX3JvdXRlcgpmcm9tIGFwcC5hcGkub3V0Y29tZXMgaW1wb3J0IHJvdXRlciBhcyBvdXRjb21lc19yb3V0ZXIKZnJvbSBhcHAuYXBpLm91dGNvbWVfcmV2aWV3cyBpbXBvcnQgcm91dGVyIGFzIG91dGNvbWVfcmV2aWV3c19yb3V0ZXIKZnJvbSBhcHAuYXBpLm91dGNvbWVfcmV2aXNpb25zIGltcG9ydCByb3V0ZXIgYXMgb3V0Y29tZV9yZXZpc2lvbnNfcm91dGVyCmZyb20gYXBwLmFwaS5sb3ZlX2JhbmsgaW1wb3J0IHJvdXRlciBhcyBsb3ZlX2Jhbmtfcm91dGVyCmZyb20gYXBwLmFwaS5yZWNvbW1lbmRhdGlvbnMgaW1wb3J0IHJvdXRlciBhcyByZWNvbW1lbmRhdGlvbnNfcm91dGVyCmZyb20gYXBwLmFwaS5kZWNpc2lvbl9jb25zdHJhaW50cyBpbXBvcnQgcm91dGVyIGFzIGNvbnN0cmFpbnRfcm91dGVyCmZyb20gYXBwLmFwaS5kZWNpc2lvbl9pbnZpdGF0aW9ucyBpbXBvcnQgcm91dGVyIGFzIGludml0YXRpb25fcm91dGVyCmZyb20gYXBwLmFwaS5nMDFfdW5saW5rX2NhbmRpZGF0ZSBpbXBvcnQgcm91dGVyIGFzIHVubGlua19yb3V0ZXIKCmNsYXNzIFJlc3RyaWN0ZWRTYWZlU2VuZEJvdW5kYXJ5OgogICAgZGVmIF9faW5pdF9fKHNlbGYsIGFwcCk6CiAgICAgICAgc2VsZi5hcHAgPSBhcHAKICAgICAgICBzZWxmLnVubGlua19ndWFyZCA9IFVubGlua0JvdW5kYXJ5KGxhbWJkYTogX3Nlc3Npb25fZmFjdG9yeSgpKCkpCiAgICAgICAgc2VsZi5hY2NvdW50X2d1YXJkID0gQWNjb3VudEludml0ZUJvdW5kYXJ5KGxhbWJkYTogX3Nlc3Npb25fZmFjdG9yeSgpKCkpCiAgICAgICAgc2VsZi53cml0ZV9ndWFyZCA9IEJ1c2luZXNzV3JpdGVTYWZlU2VuZChsYW1iZGE6IF9zZXNzaW9uX2ZhY3RvcnkoKSgpKQogICAgICAgIHNlbGYuZ3VhcmQgPSBDb3VwbGVNZVNhZmVTZW5kQ2FuZGlkYXRlKGxhbWJkYTogX3Nlc3Npb25fZmFjdG9yeSgpKCksIHNlbmRfd2luZG93X3NlY29uZHM9OCkKCiAgICBhc3luYyBkZWYgX19jYWxsX18oc2VsZiwgc2NvcGUsIHJlY2VpdmUsIHNlbmQpOgogICAgICAgIGtpbmQgPSBzY29wZS5nZXQoJ3R5cGUnKQogICAgICAgIGlmIGtpbmQgPT0gJ2xpZmVzcGFuJzoKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbGYuYXBwKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIGtpbmQgPT0gJ3dlYnNvY2tldCc6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZW5kKHsndHlwZSc6J3dlYnNvY2tldC5jbG9zZScsJ2NvZGUnOjEwMDh9KQogICAgICAgIGlmIGtpbmQgIT0gJ2h0dHAnOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ1Vuc3VwcG9ydGVkIHNjb3BlJykKICAgICAgICBwYXRoID0gc2NvcGUuZ2V0KCdwYXRoJykKICAgICAgICByYXcgPSBzY29wZS5nZXQoJ3Jhd19wYXRoJykKICAgICAgICBleGFjdCA9IG5vdCBzY29wZS5nZXQoJ3Jvb3RfcGF0aCcpIGFuZCBzY29wZS5nZXQoJ21ldGhvZCcpID09ICdHRVQnCiAgICAgICAgaWYgdW5saW5rX3JvdXRlKHNjb3BlKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbGYudW5saW5rX2d1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIGFjY291bnRfcm91dGUoc2NvcGUpIGlzIG5vdCBOb25lOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VsZi5hY2NvdW50X2d1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIHdyaXRlX3JvdXRlKHNjb3BlKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbGYud3JpdGVfZ3VhcmQoc2NvcGUsIHJlY2VpdmUsIHNlbmQpCiAgICAgICAgaWYgcm91dGVfZm9yKHNjb3BlKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbGYuZ3VhcmQoc2NvcGUsIHJlY2VpdmUsIHNlbmQpCiAgICAgICAgaWYgZXhhY3QgYW5kIHBhdGggPT0gJy9oZWFsdGgnIGFuZCByYXcgaW4gKE5vbmUsYicvaGVhbHRoJyk6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLmFwcChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICByZXR1cm4gYXdhaXQgSlNPTlJlc3BvbnNlKHsnZGV0YWlsJzonVW5hdmFpbGFibGUnfSxzdGF0dXNfY29kZT00MDQsaGVhZGVycz17J0NhY2hlLUNvbnRyb2wnOiduby1zdG9yZSd9KShzY29wZSxyZWNlaXZlLHNlbmQpCgphcHAgPSBGYXN0QVBJKHRpdGxlPSdDb3VwbGVKdWRnZSByZXN0cmljdGVkIEI0LjVCIGNhbmRpZGF0ZScsZG9jc191cmw9Tm9uZSxyZWRvY191cmw9Tm9uZSxvcGVuYXBpX3VybD1Ob25lKQpmb3Igcm91dGVyIGluIChhdXRoX3JvdXRlcixjb3VwbGVzX3JvdXRlcixkZWNpc2lvbnNfcm91dGVyLG91dGNvbWVzX3JvdXRlcixvdXRjb21lX3Jldmlld3Nfcm91dGVyLG91dGNvbWVfcmV2aXNpb25zX3JvdXRlcixsb3ZlX2Jhbmtfcm91dGVyLHJlY29tbWVuZGF0aW9uc19yb3V0ZXIsY29uc3RyYWludF9yb3V0ZXIsaW52aXRhdGlvbl9yb3V0ZXIsdW5saW5rX3JvdXRlcik6CiAgICBhcHAuaW5jbHVkZV9yb3V0ZXIocm91dGVyLHByZWZpeD0nL2FwaS92MScpCgpAYXBwLmdldCgnL2hlYWx0aCcpCmRlZiBoZWFsdGgoKToKICAgIHJldHVybiB7J3N0YXR1cyc6J29rJywncGhhc2UnOidCNC42QzItdW5saW5rJywncmVsZWFzZV9yZWFkeSc6RmFsc2V9CgojIE5ldmVyIHJvdXRlIGEgcHJpdmF0ZSByZXF1ZXN0IHRocm91Z2ggdGhlIHJlZ3VsYXIgRmFzdEFQSSBzZXJpYWxpemVyLgphcHAuYWRkX21pZGRsZXdhcmUoUmVzdHJpY3RlZFNhZmVTZW5kQm91bmRhcnkpCg==', 'app/api/g01_unlink_candidate.py': 'IiIiSXNvbGF0ZWQgbm9uLXRlcm1pbmFsIEcwMSBIVFRQIGNhbmRpZGF0ZS4gTmV2ZXIgcmVnaXN0ZXIgaW4gZGVwbG95ZWQgbWFpbi4iIiIKZnJvbSBjb250ZXh0bGliIGltcG9ydCBjb250ZXh0bWFuYWdlcgpmcm9tIGNvbnRleHR2YXJzIGltcG9ydCBDb250ZXh0VmFyCnVubGlua19yZXNwb25zZV9jYXB0dXJlID0gQ29udGV4dFZhcigidW5saW5rX3Jlc3BvbnNlX2NhcHR1cmUiLCBkZWZhdWx0PU5vbmUpCmZyb20gdXVpZCBpbXBvcnQgVVVJRAppbXBvcnQgcmUKZnJvbSBkYXRldGltZSBpbXBvcnQgZGF0ZXRpbWUsIHRpbWV6b25lCmZyb20gdHlwaW5nIGltcG9ydCBMaXRlcmFsCmZyb20gZmFzdGFwaSBpbXBvcnQgQVBJUm91dGVyLCBEZXBlbmRzLCBIZWFkZXIsIEhUVFBFeGNlcHRpb24sIFJlcXVlc3QKZnJvbSBmYXN0YXBpLmV4Y2VwdGlvbnMgaW1wb3J0IFJlcXVlc3RWYWxpZGF0aW9uRXJyb3IKZnJvbSBmYXN0YXBpLnJvdXRpbmcgaW1wb3J0IEFQSVJvdXRlCmZyb20gcHlkYW50aWMgaW1wb3J0IEJhc2VNb2RlbCwgQ29uZmlnRGljdCwgU2VjcmV0U3RyCmZyb20gc3FsYWxjaGVteS5vcm0gaW1wb3J0IFNlc3Npb24KZnJvbSBhcHAuZGF0YWJhc2UgaW1wb3J0IGdldF9kYgpmcm9tIGFwcC5kZXBlbmRlbmNpZXMgaW1wb3J0IGdldF9jdXJyZW50X3VzZXJfaWQsIHJlcXVpcmVfYmVhcmVyX3Rva2VuCmZyb20gYXBwLm1vZGVscyBpbXBvcnQgQ291cGxlVW5saW5rUmVxdWVzdApmcm9tIGFwcC5zY2hlbWFzLmNvdXBsZV91bmxpbmsgaW1wb3J0IFVubGlua1JlcXVlc3RDcmVhdGUsIFVubGlua1JlcXVlc3RSZXN1bHQsIFVubGlua1Jlc3BvbmRJbnB1dCwgVW5saW5rU2FmZXR5RXhpdElucHV0CmZyb20gYXBwLnNlcnZpY2VzLmNvdXBsZV9hY2Nlc3MgaW1wb3J0IEcwMU1lbWJlcnNoaXBDb25mbGljdCwgRzAxUmVsYXRpb25zaGlwVW5hdmFpbGFibGUsIGxvY2tfZzAxX3NxbGl0ZV90cmFuc2FjdGlvbgpmcm9tIGFwcC5zZXJ2aWNlcy5jb3VwbGVfdW5saW5rIGltcG9ydCBHMDFDb25mbGljdCwgY3JlYXRlX3VubGlua19yZXF1ZXN0LCByZXNwb25kX3VubGlua19yZXF1ZXN0LCBjYW5jZWxfdW5saW5rX3JlcXVlc3QKZnJvbSBhcHAuc2VydmljZXMuZzAxX215c3FsX3VubGlua19zY29wZV9zdGFnZV92MSBpbXBvcnQgbXlzcWxfdW5saW5rX3dyaXRlX3Njb3BlLCBjdXJyZW50X2NvdXBsZV9mb3JfdW5saW5rX3dyaXRlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9yZWNlbnRfYXV0aCBpbXBvcnQgZXhjaGFuZ2VfZzAxX3dlY2hhdF9wcm9vZiwgcmVxdWlyZV9nMDFfcmVjZW50X2F1dGgKCmZyb20gYXBwLnNlcnZpY2VzLmcwMV90ZXJtaW5hbF9kaXNwYXRjaF9jYW5kaWRhdGUgaW1wb3J0IEcwMUFjdGlvblJlc3VsdCwgZGlzcGF0Y2hfdW5saW5rX2ZpcnN0X29yX3JldHJ5CgpjbGFzcyBTYWZldHkoVW5saW5rU2FmZXR5RXhpdElucHV0KToKICAgIHdlY2hhdF9jb2RlOiBTZWNyZXRTdHIKCmRlZiB0ZXJtaW5hbChkYixhY3Rvcix0b2tlbixjb2RlLGtleSxhY3Rpb24sY29uZmlybSxyZXF1ZXN0X2lkPU5vbmUpOgogICAgaWYgbm90IGlzaW5zdGFuY2Uoa2V5LHN0cikgb3IgcmUuZnVsbG1hdGNoKHIiW0EtWmEtejAtOV8tXXsxNiwxMjh9IixrZXkpIGlzIE5vbmU6CiAgICAgICAgcmFpc2UgSFRUUEV4Y2VwdGlvbig0MDAsZGV0YWlsPSJJbnZhbGlkIGlkZW1wb3RlbmN5IGtleSIpCiAgICBvcD0idW5saW5rX3NhZmV0eV9leGl0IiBpZiBhY3Rpb249PSJzYWZldHlfZXhpdCIgZWxzZSAidW5saW5rX3JlcXVlc3RfYWNjZXB0IgogICAgcHJvb2Y9ZXhjaGFuZ2VfZzAxX3dlY2hhdF9wcm9vZihjb2RlPWNvZGUuZ2V0X3NlY3JldF92YWx1ZSgpLG9wZXJhdGlvbj1vcCkKICAgIHRyeToKICAgICAgICByZXR1cm4gZGlzcGF0Y2hfdW5saW5rX2ZpcnN0X29yX3JldHJ5KGRiLGFjdG9yPWFjdG9yLGJlYXJlcl90b2tlbj10b2tlbixwcm9vZj1wcm9vZixhY3Rpb249YWN0aW9uLGlkZW1wb3RlbmN5X2tleT1rZXksY29uZmlybT1jb25maXJtLHJlcXVlc3RfaWQ9cmVxdWVzdF9pZCkKICAgIGV4Y2VwdCBHMDFSZWxhdGlvbnNoaXBVbmF2YWlsYWJsZSBhcyBleGM6CiAgICAgICAgcmFpc2UgSFRUUEV4Y2VwdGlvbig0MDQsZGV0YWlsPSJVbmxpbmsgcmVxdWVzdCB1bmF2YWlsYWJsZSIpIGZyb20gZXhjCiAgICBleGNlcHQgKEcwMUNvbmZsaWN0LEcwMU1lbWJlcnNoaXBDb25mbGljdCkgYXMgZXhjOgogICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oNDA5LGRldGFpbD0iVW5saW5rIHN0YXRlIGNvbmZsaWN0IikgZnJvbSBleGMKICAgIGV4Y2VwdCBWYWx1ZUVycm9yIGFzIGV4YzoKICAgICAgICByYWlzZSBIVFRQRXhjZXB0aW9uKDQwMCxkZXRhaWw9IkludmFsaWQgdW5saW5rIHJlcXVlc3QiKSBmcm9tIGV4YwoKY2xhc3MgU2FmZVZhbGlkYXRpb25Sb3V0ZShBUElSb3V0ZSk6CiAgICBkZWYgZ2V0X3JvdXRlX2hhbmRsZXIoc2VsZik6CiAgICAgICAgaGFuZGxlciA9IHN1cGVyKCkuZ2V0X3JvdXRlX2hhbmRsZXIoKQogICAgICAgIGFzeW5jIGRlZiBzYWZlKHJlcXVlc3Q6IFJlcXVlc3QpOgogICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICByZXR1cm4gYXdhaXQgaGFuZGxlcihyZXF1ZXN0KQogICAgICAgICAgICBleGNlcHQgUmVxdWVzdFZhbGlkYXRpb25FcnJvcjoKICAgICAgICAgICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oNDIyLCBkZXRhaWw9IkludmFsaWQgdW5saW5rIHJlcXVlc3QiKSBmcm9tIE5vbmUKICAgICAgICByZXR1cm4gc2FmZQoKcm91dGVyPUFQSVJvdXRlcihwcmVmaXg9Ii9jb3VwbGVzIix0YWdzPVsiZzAxLXVubGluay1jYW5kaWRhdGUiXSxyb3V0ZV9jbGFzcz1TYWZlVmFsaWRhdGlvblJvdXRlKQpjbGFzcyBDcmVhdGUoVW5saW5rUmVxdWVzdENyZWF0ZSk6CiAgICB3ZWNoYXRfY29kZTogU2VjcmV0U3RyCmNsYXNzIFJlc3BvbmQoVW5saW5rUmVzcG9uZElucHV0KToKICAgIHdlY2hhdF9jb2RlOiBTZWNyZXRTdHIKY2xhc3MgQ2FuY2VsKEJhc2VNb2RlbCk6CiAgICBtb2RlbF9jb25maWc9Q29uZmlnRGljdChleHRyYT0iZm9yYmlkIikKICAgIHdlY2hhdF9jb2RlOiBTZWNyZXRTdHIKY2xhc3MgUmVjZWlwdChCYXNlTW9kZWwpOgogICAgc3RhdHVzOiBMaXRlcmFsWyJyZWplY3RlZCIsICJjYW5jZWxsZWQiXQogICAgcmVxdWVzdF9pZDogVVVJRAogICAgcmVwbGF5ZWQ6IGJvb2w9RmFsc2UKCkBjb250ZXh0bWFuYWdlcgpkZWYgYXV0aG9yaXplKGRiLGFjdG9yLHRva2VuLGNvZGUsb3BlcmF0aW9uLGtleSk6CiAgICBpZiBub3QgaXNpbnN0YW5jZShrZXksc3RyKSBvciByZS5mdWxsbWF0Y2gociJbQS1aYS16MC05Xy1dezE2LDEyOH0iLGtleSkgaXMgTm9uZToKICAgICAgICByYWlzZSBIVFRQRXhjZXB0aW9uKDQwMCxkZXRhaWw9IkludmFsaWQgaWRlbXBvdGVuY3kga2V5IikKICAgIHByb29mPWV4Y2hhbmdlX2cwMV93ZWNoYXRfcHJvb2YoY29kZT1jb2RlLmdldF9zZWNyZXRfdmFsdWUoKSxvcGVyYXRpb249b3BlcmF0aW9uKQogICAgQGNvbnRleHRtYW5hZ2VyCiAgICBkZWYgc3FsaXRlX3Njb3BlKCk6CiAgICAgICAgd2l0aCBkYi5iZWdpbigpOgogICAgICAgICAgICBsb2NrX2cwMV9zcWxpdGVfdHJhbnNhY3Rpb24oZGIpCiAgICAgICAgICAgIGN1cnJlbnRfY291cGxlX2Zvcl91bmxpbmtfd3JpdGUoZGIsYWN0b3IpCiAgICAgICAgICAgIHlpZWxkCiAgICBkaWFsZWN0PWRiLmdldF9iaW5kKCkuZGlhbGVjdC5uYW1lCiAgICBpZiBkaWFsZWN0IG5vdCBpbiAoInNxbGl0ZSIsIm15c3FsIik6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCJVbnN1cHBvcnRlZCB1bmxpbmsgZGlhbGVjdCIpCiAgICB0cnk6CiAgICAgICAgd2l0aCAoc3FsaXRlX3Njb3BlKCkgaWYgZGlhbGVjdD09InNxbGl0ZSIgZWxzZSBteXNxbF91bmxpbmtfd3JpdGVfc2NvcGUoZGIsYWN0b3IpKToKICAgICAgICAgICAgcmVxdWlyZV9nMDFfcmVjZW50X2F1dGgoZGIsYWN0b3I9YWN0b3IsYmVhcmVyX3Rva2VuPXRva2VuLHByb29mPXByb29mLG9wZXJhdGlvbj1vcGVyYXRpb24pCiAgICAgICAgICAgIGNhcHR1cmUgPSB1bmxpbmtfcmVzcG9uc2VfY2FwdHVyZS5nZXQoKQogICAgICAgICAgICBpZiBjYXB0dXJlIGlzIG5vdCBOb25lOiBjYXB0dXJlKGRiLCBhY3RvcikKICAgICAgICAgICAgeWllbGQKICAgIGV4Y2VwdCBHMDFSZWxhdGlvbnNoaXBVbmF2YWlsYWJsZSBhcyBleGM6CiAgICAgICAgcmFpc2UgSFRUUEV4Y2VwdGlvbig0MDQsZGV0YWlsPSJVbmxpbmsgcmVxdWVzdCB1bmF2YWlsYWJsZSIpIGZyb20gZXhjCiAgICBleGNlcHQgKEcwMUNvbmZsaWN0LEcwMU1lbWJlcnNoaXBDb25mbGljdCkgYXMgZXhjOgogICAgICAgIHJhaXNlIEhUVFBFeGNlcHRpb24oNDA5LGRldGFpbD0iVW5saW5rIHN0YXRlIGNvbmZsaWN0IikgZnJvbSBleGMKICAgIGV4Y2VwdCBWYWx1ZUVycm9yIGFzIGV4YzoKICAgICAgICByYWlzZSBIVFRQRXhjZXB0aW9uKDQwMCxkZXRhaWw9IkludmFsaWQgdW5saW5rIHJlcXVlc3QiKSBmcm9tIGV4YwoKZGVmIGNyZWF0ZShwYXlsb2FkOkNyZWF0ZSxrZXk6c3RyfE5vbmU9SGVhZGVyKE5vbmUsYWxpYXM9IklkZW1wb3RlbmN5LUtleSIpLGFjdG9yOlVVSUQ9RGVwZW5kcyhnZXRfY3VycmVudF91c2VyX2lkKSx0b2tlbjpzdHI9RGVwZW5kcyhyZXF1aXJlX2JlYXJlcl90b2tlbiksZGI6U2Vzc2lvbj1EZXBlbmRzKGdldF9kYikpOgogICAgd2l0aCBhdXRob3JpemUoZGIsYWN0b3IsdG9rZW4scGF5bG9hZC53ZWNoYXRfY29kZSwidW5saW5rX3JlcXVlc3RfY3JlYXRlIixrZXkpOgogICAgICAgIHI9Y3JlYXRlX3VubGlua19yZXF1ZXN0KGRiLGFjdG9yPWFjdG9yLGlkZW1wb3RlbmN5X2tleT1rZXksY29uZmlybT1wYXlsb2FkLmNvbmZpcm0pCiAgICAgICAgcm93PWRiLmdldChDb3VwbGVVbmxpbmtSZXF1ZXN0LHIucmVxdWVzdF9pZCkKICAgICAgICAjIEEgY3JlYXRlIHJlcGxheSBtdXN0IG5vdCBhZHZlcnRpc2UgYW4gYWxyZWFkeS1lbmRlZCByZXF1ZXN0IGFzIHBlbmRpbmcuCiAgICAgICAgaWYgcm93IGlzIE5vbmUgb3Igcm93LnN0YXR1cyE9InBlbmRpbmciIG9yIHJvdy5leHBpcmVzX2F0PD1kYXRldGltZS5ub3codGltZXpvbmUudXRjKS5yZXBsYWNlKHR6aW5mbz1Ob25lKToKICAgICAgICAgICAgcmFpc2UgRzAxQ29uZmxpY3QoIlJlcXVlc3Qgbm8gbG9uZ2VyIHBlbmRpbmciKQogICAgICAgIHJlc3VsdD1VbmxpbmtSZXF1ZXN0UmVzdWx0KHJlcXVlc3RfaWQ9ci5yZXF1ZXN0X2lkLHN0YXR1cz0icGVuZGluZyIsZXhwaXJlc19hdD1yb3cuZXhwaXJlc19hdCxyZXF1ZXN0ZXJfaXNfbWU9VHJ1ZSxjYW5fcmVzcG9uZD1GYWxzZSkKICAgIHJldHVybiByZXN1bHQKCmRlZiByZXNwb25kKHJlcXVlc3RfaWQ6VVVJRCxwYXlsb2FkOlJlc3BvbmQsa2V5OnN0cnxOb25lPUhlYWRlcihOb25lLGFsaWFzPSJJZGVtcG90ZW5jeS1LZXkiKSxhY3RvcjpVVUlEPURlcGVuZHMoZ2V0X2N1cnJlbnRfdXNlcl9pZCksdG9rZW46c3RyPURlcGVuZHMocmVxdWlyZV9iZWFyZXJfdG9rZW4pLGRiOlNlc3Npb249RGVwZW5kcyhnZXRfZGIpKToKICAgIGlmIHBheWxvYWQuYWN0aW9uPT0iYWNjZXB0IjoKICAgICAgICByZXR1cm4gdGVybWluYWwoZGIsYWN0b3IsdG9rZW4scGF5bG9hZC53ZWNoYXRfY29kZSxrZXksImFjY2VwdCIscGF5bG9hZC5jb25maXJtLHJlcXVlc3RfaWQpCiAgICB3aXRoIGF1dGhvcml6ZShkYixhY3Rvcix0b2tlbixwYXlsb2FkLndlY2hhdF9jb2RlLCJ1bmxpbmtfcmVxdWVzdF9yZWplY3QiLGtleSk6CiAgICAgICAgcj1yZXNwb25kX3VubGlua19yZXF1ZXN0KGRiLGFjdG9yPWFjdG9yLHJlcXVlc3RfaWQ9cmVxdWVzdF9pZCxhY3Rpb249InJlamVjdCIsY29uZmlybT1wYXlsb2FkLmNvbmZpcm0saWRlbXBvdGVuY3lfa2V5PWtleSkKICAgICAgICByZXN1bHQ9UmVjZWlwdChzdGF0dXM9ci5zdGF0dXMscmVxdWVzdF9pZD1yLnJlcXVlc3RfaWQscmVwbGF5ZWQ9ci5yZXBsYXllZCkKICAgIHJldHVybiByZXN1bHQKCmRlZiBjYW5jZWwocmVxdWVzdF9pZDpVVUlELHBheWxvYWQ6Q2FuY2VsLGtleTpzdHJ8Tm9uZT1IZWFkZXIoTm9uZSxhbGlhcz0iSWRlbXBvdGVuY3ktS2V5IiksYWN0b3I6VVVJRD1EZXBlbmRzKGdldF9jdXJyZW50X3VzZXJfaWQpLHRva2VuOnN0cj1EZXBlbmRzKHJlcXVpcmVfYmVhcmVyX3Rva2VuKSxkYjpTZXNzaW9uPURlcGVuZHMoZ2V0X2RiKSk6CiAgICB3aXRoIGF1dGhvcml6ZShkYixhY3Rvcix0b2tlbixwYXlsb2FkLndlY2hhdF9jb2RlLCJ1bmxpbmtfcmVxdWVzdF9jYW5jZWwiLGtleSk6CiAgICAgICAgcj1jYW5jZWxfdW5saW5rX3JlcXVlc3QoZGIsYWN0b3I9YWN0b3IscmVxdWVzdF9pZD1yZXF1ZXN0X2lkLGlkZW1wb3RlbmN5X2tleT1rZXkpCiAgICAgICAgcmVzdWx0PVJlY2VpcHQoc3RhdHVzPXIuc3RhdHVzLHJlcXVlc3RfaWQ9ci5yZXF1ZXN0X2lkLHJlcGxheWVkPXIucmVwbGF5ZWQpCiAgICByZXR1cm4gcmVzdWx0CgpkZWYgZXhpdF9zYWZldHkocGF5bG9hZDpTYWZldHksa2V5OnN0cnxOb25lPUhlYWRlcihOb25lLGFsaWFzPSJJZGVtcG90ZW5jeS1LZXkiKSxhY3RvcjpVVUlEPURlcGVuZHMoZ2V0X2N1cnJlbnRfdXNlcl9pZCksdG9rZW46c3RyPURlcGVuZHMocmVxdWlyZV9iZWFyZXJfdG9rZW4pLGRiOlNlc3Npb249RGVwZW5kcyhnZXRfZGIpKToKICAgIHJldHVybiB0ZXJtaW5hbChkYixhY3Rvcix0b2tlbixwYXlsb2FkLndlY2hhdF9jb2RlLGtleSwic2FmZXR5X2V4aXQiLHBheWxvYWQuY29uZmlybSkK', 'app/services/g01_unlink_boundary_candidate.py': 'IiIiQjQuNkMyIGlzb2xhdGVkIHVubGluayByZXNwb25zZSBib3VuZGFyeTsgcHJvZHVjdGlvbiBub3QgYXBwcm92ZWQuIiIiCmltcG9ydCBhc3luY2lvCmltcG9ydCByZQpmcm9tIHV1aWQgaW1wb3J0IFVVSUQKZnJvbSBhbnlpbyBpbXBvcnQgdG9fdGhyZWFkCmZyb20gZmFzdGFwaSBpbXBvcnQgSFRUUEV4Y2VwdGlvbgpmcm9tIGZhc3RhcGkucmVzcG9uc2VzIGltcG9ydCBKU09OUmVzcG9uc2UKZnJvbSBweWRhbnRpYyBpbXBvcnQgVmFsaWRhdGlvbkVycm9yCmZyb20gc3FsYWxjaGVteSBpbXBvcnQgc2VsZWN0CmZyb20gYXBwLmFwaSBpbXBvcnQgZzAxX3VubGlua19jYW5kaWRhdGUgYXMgYXBpCmZyb20gYXBwLm1vZGVscyBpbXBvcnQgQXV0aFNlc3Npb24sIFVzZXIsIENvdXBsZVVubGlua1JlcXVlc3QKZnJvbSBhcHAuc2VydmljZXMuY291cGxlX2FjY2VzcyBpbXBvcnQgRzAxUmVsYXRpb25zaGlwVW5hdmFpbGFibGUsIEcwMU1lbWJlcnNoaXBDb25mbGljdApmcm9tIGFwcC5zZXJ2aWNlcy5jb3VwbGVfbGlua2luZyBpbXBvcnQgX2VsaWdpYmxlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9teXNxbF9yZWFkX3Njb3BlX3YxIGltcG9ydCBteXNxbF9jdXJyZW50X3JlYWRfc2NvcGUKZnJvbSBhcHAuc2VydmljZXMuZzAxX2FjY291bnRfaW52aXRlX2JvdW5kYXJ5X2NhbmRpZGF0ZSBpbXBvcnQgQWNjb3VudEludml0ZUJvdW5kYXJ5LCBjcmVkZW50aWFsCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9idXNpbmVzc193cml0ZV9zYWZlX3NlbmRfY2FuZGlkYXRlIGltcG9ydCBwYXJzZV9wYXlsb2FkLCBJRApmcm9tIGFwcC5zZXJ2aWNlcy5nMDFfY291cGxlX21lX3NhZmVfc2VuZF9jYW5kaWRhdGUgaW1wb3J0IGRpZ2VzdF9iZWFyZXIsIG5vdwoKQkFTRT0nL2FwaS92MS9jb3VwbGVzL3VubGluaycKZGVmIHVubGlua19yb3V0ZShzY29wZSk6CiAgICBwPXNjb3BlLmdldCgncGF0aCcpCiAgICBpZiBzY29wZS5nZXQoJ3R5cGUnKSE9J2h0dHAnIG9yIHNjb3BlLmdldCgnbWV0aG9kJykhPSdQT1NUJyBvciBzY29wZS5nZXQoJ3Jvb3RfcGF0aCcpIG9yIG5vdCBpc2luc3RhbmNlKHAsc3RyKSBvciBub3QgcC5pc2FzY2lpKCkgb3Igc2NvcGUuZ2V0KCdyYXdfcGF0aCcpIG5vdCBpbiAoTm9uZSxwLmVuY29kZSgpKTpyZXR1cm4gTm9uZQogICAgaWYgcD09QkFTRSsnL3JlcXVlc3RzJzpyZXR1cm4gJ2NyZWF0ZScsYXBpLkNyZWF0ZSwyMDEsTm9uZQogICAgaWYgcD09QkFTRSsnL3NhZmV0eS1leGl0JzpyZXR1cm4gJ2V4aXQnLGFwaS5TYWZldHksMjAwLE5vbmUKICAgIG1hdGNoPXJlLmZ1bGxtYXRjaChCQVNFKycvcmVxdWVzdHMvKCcrSUQrJykvKHJlc3BvbmR8Y2FuY2VsKScscCkKICAgIGlmIG1hdGNoOnJldHVybiBtYXRjaFsyXSxhcGkuUmVzcG9uZCBpZiBtYXRjaFsyXT09J3Jlc3BvbmQnIGVsc2UgYXBpLkNhbmNlbCwyMDAsVVVJRChtYXRjaFsxXSkKICAgIHJldHVybiBOb25lCgpjbGFzcyBVbmxpbmtCb3VuZGFyeShBY2NvdW50SW52aXRlQm91bmRhcnkpOgogICAgZGVmIGRlbGl2ZXJfY3VycmVudChzZWxmLGFjdG9yLGRpZ2VzdCxjaWQscmVzdWx0LHN0YXR1cyxzZW5kLGFib3J0KToKICAgICAgICBzdGFydGVkPUZhbHNlCiAgICAgICAgdHJ5OgogICAgICAgICAgICB3aXRoIHNlbGYuZmFjdG9yeSgpIGFzIGRiOgogICAgICAgICAgICAgICAgd2l0aCBteXNxbF9jdXJyZW50X3JlYWRfc2NvcGUoZGIsYWN0b3IscmVxdWVzdGVkX2NvdXBsZV9pZD1jaWQsYWxsb3dfcGF1c2VkPVRydWUpOgogICAgICAgICAgICAgICAgICAgIGlmIG5vdCBjcmVkZW50aWFsKGRiLGFjdG9yLGRpZ2VzdCk6cmV0dXJuIDQwMQogICAgICAgICAgICAgICAgICAgIHJvdz1kYi5nZXQoQ291cGxlVW5saW5rUmVxdWVzdCxyZXN1bHQucmVxdWVzdF9pZCkKICAgICAgICAgICAgICAgICAgICBpZiByb3cgaXMgTm9uZSBvciByb3cuY291cGxlX2lkIT1jaWQgb3IgYWN0b3Igbm90IGluIChyb3cucmVxdWVzdGVyX3VzZXJfaWQscm93LnJlc3BvbmRlcl91c2VyX2lkKSBvciByb3cuc3RhdHVzIT1yZXN1bHQuc3RhdHVzOnJldHVybiA0MDQKICAgICAgICAgICAgICAgICAgICBpZiByZXN1bHQuc3RhdHVzPT0ncGVuZGluZycgYW5kIChyb3cucmVxdWVzdGVyX3VzZXJfaWQhPWFjdG9yIG9yIHJvdy5leHBpcmVzX2F0PD1ub3coKSk6cmV0dXJuIDQwNAogICAgICAgICAgICAgICAgICAgIGlmIHJlc3VsdC5zdGF0dXM9PSdwZW5kaW5nJzpyZXN1bHQ9cmVzdWx0Lm1vZGVsX2NvcHkodXBkYXRlPXsnZXhwaXJlc19hdCc6cm93LmV4cGlyZXNfYXR9KQogICAgICAgICAgICAgICAgICAgIHN0YXJ0ZWQ9VHJ1ZTtzZWxmLl9zZW5kKHJlc3VsdCxzdGF0dXMsc2VuZCxhYm9ydCkKICAgICAgICBleGNlcHQgKEcwMVJlbGF0aW9uc2hpcFVuYXZhaWxhYmxlLEcwMU1lbWJlcnNoaXBDb25mbGljdCk6CiAgICAgICAgICAgIGlmIHN0YXJ0ZWQ6cmFpc2UKICAgICAgICAgICAgcmV0dXJuIDQwNAogICAgZGVmIGRlbGl2ZXJfdGVybWluYWwoc2VsZixhY3RvcixkaWdlc3QscmVzdWx0LHNlbmQsYWJvcnQpOgogICAgICAgICMgVGhlIHRlcm1pbmFsIGRpc3BhdGNoZXIgYWxyZWFkeSB2ZXJpZmllZCB0aGUgcmVjZWlwdCdzIGhpc3RvcmljYWwKICAgICAgICAjIGxlZGdlciwgb3BlcmF0aW9uIGFuZCBvd25lcnNoaXAgKG9yIGNyZWF0ZWQgaXQgYXRvbWljYWxseSkuCiAgICAgICAgIyBIb2xkIHRoZSBhdXRob3JpdGF0aXZlIHVzZXIgcm93IGFnYWluc3QgRjAyIHJlYmluZCB0aHJvdWdoIHNlbmQuCiAgICAgICAgd2l0aCBzZWxmLmZhY3RvcnkoKSBhcyBkYixkYi5iZWdpbigpOgogICAgICAgICAgICB1c2VyPWRiLnNjYWxhcihzZWxlY3QoVXNlcikud2hlcmUoVXNlci51c2VyX2lkPT1hY3Rvcikud2l0aF9mb3JfdXBkYXRlKHJlYWQ9VHJ1ZSkpCiAgICAgICAgICAgIGlmIHVzZXIgaXMgTm9uZSBvciBub3QgY3JlZGVudGlhbChkYixhY3RvcixkaWdlc3QpOnJldHVybiA0MDEKICAgICAgICAgICAgdHJ5Ol9lbGlnaWJsZShkYixhY3RvcikKICAgICAgICAgICAgZXhjZXB0IFZhbHVlRXJyb3I6cmV0dXJuIDQwNAogICAgICAgICAgICBpZiB1c2VyLmlzX2NvdXBsZV9saW5rZWQgaXMgbm90IEZhbHNlOnJldHVybiA0MDQKICAgICAgICAgICAgc2VsZi5fc2VuZChyZXN1bHQsMjAwLHNlbmQsYWJvcnQpCiAgICBkZWYgX3VubGluayhzZWxmLHJvdXRlLGRpZ2VzdCx0b2tlbixrZXkscGF5bG9hZCxzZW5kLGFib3J0KToKICAgICAgICB3aXRoIHNlbGYuZmFjdG9yeSgpIGFzIGRiOgogICAgICAgICAgICBpZiBkYi5nZXRfYmluZCgpLmRpYWxlY3QubmFtZSE9J215c3FsJzpyZXR1cm4gNTAzCiAgICAgICAgICAgIGFjdG9yPWRiLnNjYWxhcihzZWxlY3QoQXV0aFNlc3Npb24udXNlcl9pZCkud2hlcmUoQXV0aFNlc3Npb24udG9rZW5faGFzaD09ZGlnZXN0LEF1dGhTZXNzaW9uLnJldm9rZWRfYXQuaXNfKE5vbmUpLEF1dGhTZXNzaW9uLmV4cGlyZXNfYXQ+bm93KCkpKQogICAgICAgIGlmIG5vdCBpc2luc3RhbmNlKGFjdG9yLFVVSUQpOnJldHVybiA0MDEKICAgICAgICBpZiBhYm9ydC5pc19zZXQoKTpyZXR1cm4gNTAzCiAgICAgICAgbW9kZSxtb2RlbCxzdGF0dXMscmlkPXJvdXRlCiAgICAgICAgdGVybWluYWw9bW9kZT09J2V4aXQnIG9yIChtb2RlPT0ncmVzcG9uZCcgYW5kIHBheWxvYWQuYWN0aW9uPT0nYWNjZXB0JykKICAgICAgICBjYXB0dXJlZD1bXQogICAgICAgIGRlZiBjYXB0dXJlKGRiLHdobyk6CiAgICAgICAgICAgIGlmIHdobyE9YWN0b3Igb3IgY2FwdHVyZWQ6cmFpc2UgUnVudGltZUVycm9yKCd1bmV4cGVjdGVkIHVubGluayBzY29wZScpCiAgICAgICAgICAgIGlmIGFib3J0LmlzX3NldCgpOnJhaXNlIEhUVFBFeGNlcHRpb24oNTAzLCdVbmF2YWlsYWJsZScpCiAgICAgICAgICAgIGNhcHR1cmVkLmFwcGVuZChhcGkuY3VycmVudF9jb3VwbGVfZm9yX3VubGlua193cml0ZShkYixhY3RvcikuY291cGxlX2lkKQogICAgICAgIG1hcmtlcj1hcGkudW5saW5rX3Jlc3BvbnNlX2NhcHR1cmUuc2V0KGNhcHR1cmUpCiAgICAgICAgdHJ5OgogICAgICAgICAgICB3aXRoIHNlbGYuZmFjdG9yeSgpIGFzIGRiOgogICAgICAgICAgICAgICAgYXJncz1kaWN0KHBheWxvYWQ9cGF5bG9hZCxrZXk9a2V5LGFjdG9yPWFjdG9yLHRva2VuPXRva2VuLGRiPWRiKQogICAgICAgICAgICAgICAgaWYgcmlkIGlzIG5vdCBOb25lOmFyZ3NbJ3JlcXVlc3RfaWQnXT1yaWQKICAgICAgICAgICAgICAgIHJlc3VsdD17J2NyZWF0ZSc6YXBpLmNyZWF0ZSwncmVzcG9uZCc6YXBpLnJlc3BvbmQsJ2NhbmNlbCc6YXBpLmNhbmNlbCwnZXhpdCc6YXBpLmV4aXRfc2FmZXR5fVttb2RlXSgqKmFyZ3MpCiAgICAgICAgZXhjZXB0IEhUVFBFeGNlcHRpb24gYXMgZXhjOnJldHVybiBleGMuc3RhdHVzX2NvZGUgaWYgZXhjLnN0YXR1c19jb2RlIGluICg0MDAsNDAxLDQwMyw0MDQsNDA5LDQyMiw1MDIsNTAzKSBlbHNlIDUwMwogICAgICAgIGZpbmFsbHk6YXBpLnVubGlua19yZXNwb25zZV9jYXB0dXJlLnJlc2V0KG1hcmtlcikKICAgICAgICBpZiB0ZXJtaW5hbDoKICAgICAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UocmVzdWx0LGFwaS5HMDFBY3Rpb25SZXN1bHQpIG9yIGNhcHR1cmVkOnJhaXNlIFJ1bnRpbWVFcnJvcigndW5leHBlY3RlZCB0ZXJtaW5hbCByZWNlaXB0JykKICAgICAgICAgICAgcmV0dXJuIHNlbGYuZGVsaXZlcl90ZXJtaW5hbChhY3RvcixkaWdlc3QscmVzdWx0LHNlbmQsYWJvcnQpCiAgICAgICAgaWYgbGVuKGNhcHR1cmVkKSE9MTpyYWlzZSBSdW50aW1lRXJyb3IoJ21pc3NpbmcgdW5saW5rIHJlc3BvbnNlIGF1dGhvcml6YXRpb24nKQogICAgICAgIHJldHVybiBzZWxmLmRlbGl2ZXJfY3VycmVudChhY3RvcixkaWdlc3QsY2FwdHVyZWRbMF0scmVzdWx0LHN0YXR1cyxzZW5kLGFib3J0KQogICAgYXN5bmMgZGVmIF9fY2FsbF9fKHNlbGYsc2NvcGUscmVjZWl2ZSxzZW5kKToKICAgICAgICBhc3luYyBkZWYgZGVueShzdGF0dXMpOgogICAgICAgICAgICBhd2FpdCBKU09OUmVzcG9uc2UoeydkZXRhaWwnOidVbmF2YWlsYWJsZSd9LHN0YXR1c19jb2RlPXN0YXR1cyxoZWFkZXJzPXsnQ2FjaGUtQ29udHJvbCc6J25vLXN0b3JlJywqKih7J1dXVy1BdXRoZW50aWNhdGUnOidCZWFyZXInfSBpZiBzdGF0dXM9PTQwMSBlbHNlIHt9KX0pKHNjb3BlLHJlY2VpdmUsc2VuZCkKICAgICAgICByb3V0ZT11bmxpbmtfcm91dGUoc2NvcGUpCiAgICAgICAgaWYgcm91dGUgaXMgTm9uZTpyZXR1cm4gYXdhaXQgZGVueSg0MDQpCiAgICAgICAgZGlnZXN0PWRpZ2VzdF9iZWFyZXIoc2NvcGUpCiAgICAgICAgaWYgZGlnZXN0IGlzIE5vbmU6cmV0dXJuIGF3YWl0IGRlbnkoNDAxKQogICAgICAgIHRva2VuPW5leHQodls3Ol0uZGVjb2RlKCdhc2NpaScpIGZvciBrLHYgaW4gc2NvcGUuZ2V0KCdoZWFkZXJzJyxbXSkgaWYgay5sb3dlcigpPT1iJ2F1dGhvcml6YXRpb24nKQogICAgICAgIGtleXM9W3YgZm9yIGssdiBpbiBzY29wZS5nZXQoJ2hlYWRlcnMnLFtdKSBpZiBrLmxvd2VyKCk9PWInaWRlbXBvdGVuY3kta2V5J10KICAgICAgICBpZiBsZW4oa2V5cykhPTEgb3IgcmUuZnVsbG1hdGNoKHJiJ1tBLVphLXowLTlfLV17MTYsMTI4fScsa2V5c1swXSkgaXMgTm9uZTpyZXR1cm4gYXdhaXQgZGVueSg0MDApCiAgICAgICAga2V5PWtleXNbMF0uZGVjb2RlKCdhc2NpaScpCiAgICAgICAgaWYgc2NvcGUuZ2V0KCdxdWVyeV9zdHJpbmcnLGInJyk6cmV0dXJuIGF3YWl0IGRlbnkoNDIyKQogICAgICAgIHJhdz1ieXRlYXJyYXkoKTt0eXBlcz1bdiBmb3Igayx2IGluIHNjb3BlLmdldCgnaGVhZGVycycsW10pIGlmIGsubG93ZXIoKT09Yidjb250ZW50LXR5cGUnXQogICAgICAgIGlmIGxlbih0eXBlcykhPTEgb3IgdHlwZXNbMF0uc3BsaXQoYic7JywxKVswXS5zdHJpcCgpLmxvd2VyKCkhPWInYXBwbGljYXRpb24vanNvbic6cmV0dXJuIGF3YWl0IGRlbnkoNDE1KQogICAgICAgIHdoaWxlIFRydWU6CiAgICAgICAgICAgIG1zZz1hd2FpdCByZWNlaXZlKCkKICAgICAgICAgICAgaWYgbXNnLmdldCgndHlwZScpPT0naHR0cC5kaXNjb25uZWN0JzpyZXR1cm4KICAgICAgICAgICAgaWYgbXNnLmdldCgndHlwZScpIT0naHR0cC5yZXF1ZXN0JzpyZXR1cm4gYXdhaXQgZGVueSg0MDApCiAgICAgICAgICAgIHJhdy5leHRlbmQobXNnLmdldCgnYm9keScsYicnKSkKICAgICAgICAgICAgaWYgbGVuKHJhdyk+NjU1MzY6cmV0dXJuIGF3YWl0IGRlbnkoNDEzKQogICAgICAgICAgICBpZiBub3QgbXNnLmdldCgnbW9yZV9ib2R5Jyk6YnJlYWsKICAgICAgICB0cnk6cGF5bG9hZD1wYXJzZV9wYXlsb2FkKGJ5dGVzKHJhdykscm91dGVbMV0pCiAgICAgICAgZXhjZXB0IChWYWx1ZUVycm9yLFVuaWNvZGVFcnJvcixSZWN1cnNpb25FcnJvcixWYWxpZGF0aW9uRXJyb3IpOnJldHVybiBhd2FpdCBkZW55KDQyMikKICAgICAgICBhYm9ydD1hc3luY2lvLkV2ZW50KCkKICAgICAgICBhc3luYyBkZWYgd29ya2VyKCk6cmV0dXJuIGF3YWl0IHRvX3RocmVhZC5ydW5fc3luYyhzZWxmLl91bmxpbmsscm91dGUsZGlnZXN0LHRva2VuLGtleSxwYXlsb2FkLHNlbmQsYWJvcnQsYWJhbmRvbl9vbl9jYW5jZWw9RmFsc2UpCiAgICAgICAgdGFzaz1hc3luY2lvLmNyZWF0ZV90YXNrKHdvcmtlcigpKQogICAgICAgIHRyeTpkZW5pYWw9YXdhaXQgYXN5bmNpby5zaGllbGQodGFzaykKICAgICAgICBleGNlcHQgYXN5bmNpby5DYW5jZWxsZWRFcnJvcjoKICAgICAgICAgICAgYWJvcnQuc2V0KCkKICAgICAgICAgICAgd2hpbGUgbm90IHRhc2suZG9uZSgpOgogICAgICAgICAgICAgICAgdHJ5OmF3YWl0IGFzeW5jaW8uc2hpZWxkKHRhc2spCiAgICAgICAgICAgICAgICBleGNlcHQgYXN5bmNpby5DYW5jZWxsZWRFcnJvcjpjb250aW51ZQogICAgICAgICAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb246YnJlYWsKICAgICAgICAgICAgaWYgdGFzay5kb25lKCk6CiAgICAgICAgICAgICAgICB0cnk6dGFzay5yZXN1bHQoKQogICAgICAgICAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb246cGFzcwogICAgICAgICAgICByYWlzZQogICAgICAgIGlmIGRlbmlhbCBpcyBub3QgTm9uZTphd2FpdCBkZW55KGRlbmlhbCkK'}
"""B4.6C2: unlink response safe boundary; not production."""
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
        q=b/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(base64.b64decode(encoded))
    for q in b.rglob('*.py'):compile(q.read_bytes(),str(q),'exec')

def exercise_inner(engine,b,migrate):
    import asyncio
    import sqlalchemy as sa
    import httpx
    from sqlalchemy.orm import sessionmaker
    from app.models import User,AuthSession,Couple,CurrentCoupleMembership,CoupleUnlinkRequest
    from app.api import auth
    from app.services import g01_recent_auth as recent
    from app.main import app
    from app.services.g01_unlink_boundary_candidate import UnlinkBoundary,unlink_route
    from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
    from app.services.couple_unlink import safety_exit
    from fastapi import HTTPException
    kind=engine.dialect.name.upper();migrate(engine,b)
    factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    users={};tokens={};calls=[];old_login=auth.exchange_wechat_code;old_recent=recent.exchange_wechat_code
    def exchange(code):
        calls.append(code)
        if code not in ('a','b','c','d'):raise HTTPException(401,'synthetic denial')
        return 'cj6c2-synthetic-'+code
    auth.exchange_wechat_code=recent.exchange_wechat_code=exchange
    p='/couples/unlink/requests';safe='/couples/unlink/safety-exit';invite='/couples/invites'
    async def req(path,i=None,body=None,status=200,key=None,headers=None,method='POST'):
        h=list(headers or [])
        if i is not None:h.append(('Authorization','Bearer '+tokens.get(i,i)))
        if key is not None:h.append(('Idempotency-Key',key))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
            r=await c.request(method,'/api/v1'+path,json=body,headers=h)
        need(r.status_code==status,f'{kind} {path.split("/")[-1]} expected {status} got {r.status_code}')
        need(r.headers.get('cache-control')=='no-store','cache policy')
        if status==204:return None
        if status>=400:need(r.json()=={'detail':'Unavailable'},'error exposure')
        return r.json()
    async def basic():
        k=uuid4().hex;x='x'*43;payload={'confirm':True,'wechat_code':'a'}
        await req(p,None,payload,401,k)
        await req(p,x,payload,400,'bad')
        await req(p,x,payload,400,k,[('Idempotency-Key',k)])
        await req(p,x,dict(payload,actor='spoof'),422,k)
        await req(p,x,dict(payload,confirm=False),422,k)
        await req(p+'/',x,payload,404,k)
        await req(p+'?actor=x',x,payload,422,k)
        if kind=='SQLITE':await req(p,x,payload,503,k)
        need(not calls,'invalid request exchanged code')
        say('PASS: '+kind+'_UNLINK_BOUNDARY_AUTH_AND_FAIL_CLOSED')
    async def bind(a,z):
        code=(await req(invite,a,{},201))['code'];return UUID((await req(invite+'/accept',z,{'code':code}))['couple_id'])
    async def create(i,key=None,status=201):return await req(p,i,{'confirm':True,'wechat_code':i},status,key or uuid4().hex)
    async def terminal(i,key,status=200):return await req(safe,i,{'confirm':True,'wechat_code':i},status,key)
    def unlink(i):
        with factory() as db:
            with mysql_unlink_write_scope(db,users[i]):safety_exit(db,actor=users[i],idempotency_key=uuid4().hex,confirm=True)
    async def flow():
        for i in ('a','b','c','d'):
            r=await req('/auth/wechat/login',body={'code':i});tokens[i]=r['access_token'];users[i]=UUID(r['user_id'])
        cid=await bind('a','b');await bind('c','d')
        k=uuid4().hex;r=await create('a',k);rid=r['request_id'];need(r['status']=='pending','pending')
        need(await create('a',k)==r,'create replay')
        pending=await req(p+'/pending','b',method='GET');need(pending['request_id']==rid and pending['can_respond'],'pending read')
        reply=p+'/'+rid+'/respond';cancel=p+'/'+rid+'/cancel'
        await req(reply,'c',{'action':'reject','wechat_code':'c'},404,uuid4().hex)
        await req(cancel,'b',{'wechat_code':'b'},404,uuid4().hex)
        rk=uuid4().hex;need((await req(reply,'b',{'action':'reject','wechat_code':'b'},200,rk))['status']=='rejected','reject')
        need((await req(reply,'b',{'action':'reject','wechat_code':'b'},200,rk))['replayed'],'reject replay')
        rid=(await create('a'))['request_id'];ck=uuid4().hex
        need((await req(p+'/'+rid+'/cancel','a',{'wechat_code':'a'},200,ck))['status']=='cancelled','cancel')
        rid=(await create('a'))['request_id'];ak=uuid4().hex;reply=p+'/'+rid+'/respond'
        payload={'action':'accept','confirm':True,'wechat_code':'b'}
        first=await req(reply,'b',payload,200,ak);need(first['method']=='mutual' and not first['replayed'],'first receipt')
        need(await req(reply,'b',payload,200,ak)==dict(first,replayed=True),'terminal replay')
        await req(reply,'a',dict(payload,wechat_code='a'),404,ak)
        await req(p+'/pending','a',status=404,method='GET')
        with factory() as db:need(db.get(Couple,cid).status=='unlinked' and db.get(CurrentCoupleMembership,users['a']) is None,'mutual not committed')
        cid2=await bind('a','b');await req(reply,'b',payload,409,ak)
        sk=uuid4().hex;first=await terminal('a',sk);need(first['method']=='safety' and not first['replayed'],'safety first')
        need(await terminal('a',sk)==dict(first,replayed=True),'safety retry');await terminal('b',sk,404)
        say('PASS: MYSQL_REAL_MAIN_UNLINK_ALL_ACTIONS_AND_REPLAY')
        # Force the real commit->delivery gap; old pending DTO must not escape.
        cid3=await bind('a','b');old=UnlinkBoundary.deliver_current;seen=[]
        def gap(self,actor,digest,cid,result,status,send,abort):
            seen.append(result.request_id);unlink('a');return old(self,actor,digest,cid,result,status,send,abort)
        UnlinkBoundary.deliver_current=gap
        try:await create('a',status=404)
        finally:UnlinkBoundary.deliver_current=old
        with factory() as db:need(len(seen)==1 and db.get(Couple,cid3).status=='unlinked' and db.get(CoupleUnlinkRequest,seen[0]).status=='superseded','gap not exercised')
        say('PASS: MYSQL_NONTERMINAL_COMMITTED_RESPONSE_SUPPRESSED')
        # Terminal receipt cannot be sent after session revocation.
        old=UnlinkBoundary.deliver_terminal;seen=[]
        def revoke(self,actor,digest,result,send,abort):
            seen.append(result)
            with factory.begin() as db:db.execute(sa.update(AuthSession).where(AuthSession.user_id==actor).values(revoked_at=now_time()))
            return old(self,actor,digest,result,send,abort)
        def now_time():return datetime.now(timezone.utc).replace(tzinfo=None)
        UnlinkBoundary.deliver_terminal=revoke
        try:await terminal('c',uuid4().hex,401)
        finally:UnlinkBoundary.deliver_terminal=old
        with factory() as db:need(len(seen)==1 and db.get(CurrentCoupleMembership,users['c']) is None,'terminal commit missing')
        say('PASS: MYSQL_TERMINAL_COMMITTED_RECEIPT_REVOKED_BEARER_SUPPRESSED')
        # Rebind after terminal commit but before receipt reauthorization.
        from anyio import from_thread
        prior=await bind('a','b');old=UnlinkBoundary.deliver_terminal;rebound=[]
        def rebind_gap(self,actor,digest,result,send,abort):
            rebound.append(from_thread.run(bind,'a','b'))
            return old(self,actor,digest,result,send,abort)
        UnlinkBoundary.deliver_terminal=rebind_gap
        try:await terminal('a',uuid4().hex,404)
        finally:UnlinkBoundary.deliver_terminal=old
        with factory() as db:need(len(rebound)==1 and db.get(Couple,prior).status=='unlinked' and db.get(CurrentCoupleMembership,users['a']).couple_id==rebound[0],'rebind gap not exercised')
        say('PASS: MYSQL_TERMINAL_COMMITTED_RECEIPT_REBIND_SUPPRESSED')
        # Observe actual MySQL contention while pending response is paused.
        entered=asyncio.Event();release=asyncio.Event();frames=[]
        competitor=sa.create_engine(engine.url,isolation_level='READ COMMITTED',hide_parameters=True)
        @sa.event.listens_for(competitor,'connect')
        def config(c,r):
            cur=c.cursor();cur.execute('SET SESSION innodb_lock_wait_timeout=1');cur.close()
        competing=sessionmaker(bind=competitor,autoflush=False,expire_on_commit=False)
        def compete():
            try:
                with competing() as db:
                    with mysql_unlink_write_scope(db,users['a']):safety_exit(db,actor=users['a'],idempotency_key=uuid4().hex,confirm=True)
                return 'committed'
            except sa.exc.OperationalError as exc:return exc.orig.args[0]
        path='/api/v1'+p;scope=dict(type='http',method='POST',path=path,raw_path=path.encode(),root_path='',query_string=b'',headers=[(b'content-type',b'application/json'),(b'authorization',('Bearer '+tokens['a']).encode()),(b'idempotency-key',uuid4().hex.encode())],asgi={'version':'3.0','spec_version':'2.4'},http_version='1.1',scheme='http',server=('test',80),client=('127.0.0.1',1))
        async def receive():return {'type':'http.request','body':b'{"confirm":true,"wechat_code":"a"}','more_body':False}
        async def send(msg):
            if len(frames)==2:entered.set();await release.wait()
            frames.append(msg)
        t=asyncio.create_task(app(scope,receive,send))
        try:
            try:
                await asyncio.wait_for(entered.wait(),4);need(await asyncio.to_thread(compete)==1205,'nonterminal send not protected')
            finally:release.set()
            await asyncio.wait_for(t,8);need(len(frames)==3 and frames[0]['status']==201,'nonterminal frames');need(await asyncio.to_thread(compete)=='committed','unlink did not resume')
        finally:competitor.dispose()
        say('PASS: MYSQL_UNLINK_REQUEST_SECOND_BODY_LOCK_1205')
    try:
        asyncio.run(basic())
        if kind=='MYSQL':asyncio.run(flow())
    finally:auth.exchange_wechat_code=old_login;recent.exchange_wechat_code=old_recent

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
    source=last
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'6C1 exact baseline mismatch')
    say('PASS: ACCOUNT_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_6C2_UNLINK_R1_'+stamp);run=root/'Testing/Runs'/('B4_6C2_UNLINK_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_6c2_unlink_r1.py')
    b=target/'backend';shutil.copytree(b0,b);patch(b);built=manifest(b)
    need({k for k in set(original)|set(built) if original.get(k)!=built.get(k)}==set(PATCH),'unexpected patch difference')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.6C2 candidate; unlink writes enabled in MySQL; not release-ready.\nV1_NO_GO\n');say('PASS: B4_6C2_CANDIDATE_BUILT')
    sys.path.insert(0,str(b))
    report=dict(sqlite_unlink_boundary_passed=False,mysql_unlink_boundary_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_safe_send_installed=False,external_network_tested=False,noncooperative_supervisor_tested=False,full_app_tested=False,release_status='V1_NO_GO')
    try:
        engine=sa.create_engine(sa.engine.URL.create('sqlite+pysqlite',database=str(run/'send_synthetic.sqlite3')))
        @sa.event.listens_for(engine,'connect')
        def fk(conn,record):conn.execute('PRAGMA foreign_keys=ON')
        try:exercise(engine,b,f02.migrate)
        finally:engine.dispose()
        report['sqlite_unlink_boundary_passed']=True
        owner.test=lambda engine,backend,new:exercise(engine,b,f02.migrate)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_unlink_boundary_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_6c2_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_unlink_boundary_passed','mysql_unlink_boundary_passed','container_removed','source_unchanged','candidate_unchanged')),'B4.6C2 gate failed');say('PASS: B4_6C2_UNLINK_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
