# CoupleJudge bounded source-only checkpoint and isolated raw-blob recovery.
# No candidate compilation/execution. New branch only, no force, no main mutation.
# R2B_PR58 candidate: R2B re-bound to merged PR58; native PowerShell parser and runtime not yet executed on Windows.
# Original R2B SHA256: 4a8d549a216f4b1a0dee2aa0463a76d04a176d75d67266c1001f63919a8099d8; PR54 governance merge retained as historical evidence.
# Do not run until local inventory/confidentiality review, exact native parser and owner execution authority.
# R2 source SHA256: edda720aa6eea6587eb19e0115c87e135b213dca33066776f988d52d91be2492.
# The embedded source index retains the original technical base, not the later governance merge.
# R1 actual failure: CJ_R12_F1_CHECKPOINT_20261204_80f112ce105d43f5b270bad9b6400483; PRECHECK, exit 1, GIT_FILE_VERSION_MISMATCH, no push, 0/25.
# R1 source SHA256: 9385592bd2fb98ae7afe1dd8a69dbd3c49cbc4786444df6c924cc1b42541a824.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$ExpectedSourceSha256)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$stage = 'PRECHECK'
$runId = 'CJ_R12_F1_CHECKPOINT_20261204_R2B_PR58_' + [guid]::NewGuid().ToString('N')
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$gitExe = 'D:\Program Files\Git\cmd\git.exe'
$gitPin = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$mainPin = '9ed749cd5271e22b6891558b33aff3cbbd5b5773'
$llPin = '3.78'
$registryVersion = '1.88'
$registryCount = 674
$registryBlob = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
$url = 'https://github.com/ccczzzh/CoupleJudge.git'
$branch = 'checkpoint/2026-12-04-r12-f1-source-only-v1'
$branchRef = 'refs/heads/' + $branch
$inputPath = Join-Path $root 'Development\Review\CJ_A5_R12_F1_CLOSEOUT_20261204_R2_7548a4ba4042452682a79e30bb625fa5\CJ_A5_R12F1_COMPLETE_A_to_E_REVIEW.zip'
$inputPin = 'fa72b33eb5c130c7ca5d7fddd9df58b2ebdead01f5dc9913c68b162abb725026'
$archiveRows = @'
[
  {
    "module": "A",
    "name": "CJ_A5_R12A_SOURCE_REVIEW.zip",
    "bytes": 12022,
    "sha256": "71b0cd0930468b8a8c83fe6c49845e13356691e184dc92560f307c3bc2cd29ef"
  },
  {
    "module": "B",
    "name": "CJ_A5_R12B_SOURCE_REVIEW.zip",
    "bytes": 15082,
    "sha256": "3eace54580a9a9f917e89d998eaa93a08aeb4434048b2a7885a32f059453c9ae"
  },
  {
    "module": "C",
    "name": "CJ_A5_R12C_SOURCE_REVIEW.zip",
    "bytes": 19243,
    "sha256": "7499e7fee2a5833fb36b60735baa9b3090f0c52882c7a3bea2d35778eef16cec"
  },
  {
    "module": "D",
    "name": "CJ_A5_R12D_SOURCE_REVIEW.zip",
    "bytes": 21714,
    "sha256": "cb182b267396d7ed3c3ce77cb7bdc35a6bcf4026dac9a9e5a0f3fe3b08e50aa5"
  },
  {
    "module": "E",
    "name": "CJ_A5_R12E_SOURCE_REVIEW.zip",
    "bytes": 16859,
    "sha256": "ed88788cec77a275a5a1c8dcc3ce1a4066c69ea0c210a05c7a581a6cd8d3fbea"
  }
]
'@ | ConvertFrom-Json
$sourceRows = @'
[
  {
    "module": "A",
    "name": "CJ_A5_R12A_HandleMetadata.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/A/CJ_A5_R12A_HandleMetadata.cs",
    "bytes": 18538,
    "sha256": "661bc7e8ea7247bddeb617db1098238160579dff93d34e74180147dbd89f5bfa",
    "blob": "fb3716a62b76e9ef3f6e68e504156c761646f7d6",
    "kind": "source"
  },
  {
    "module": "A",
    "name": "R12A_TEST_PLAN.json",
    "path": "archive/checkpoints/2026-12-04-r12-f1/A/R12A_TEST_PLAN.json",
    "bytes": 7592,
    "sha256": "4dcbf2fd81d8386a9bc3962dc75ac6140940e5809575f5d167ec0f1b27872faa",
    "blob": "33704f541f34bc3aa1dcccbc89b17ed059da18c9",
    "kind": "plan_or_contract"
  },
  {
    "module": "B",
    "name": "CJ_A5_R12B_DiagnosticEngine.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/B/CJ_A5_R12B_DiagnosticEngine.cs",
    "bytes": 13808,
    "sha256": "6016fe95c273100808dec5ba1709a093acbeaf1e6e8e7587ea9573743af8b6ca",
    "blob": "02d3d0de822b3fcc4a13064983224369a6962767",
    "kind": "source"
  },
  {
    "module": "B",
    "name": "CJ_A5_R12B_SyntheticTests.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/B/CJ_A5_R12B_SyntheticTests.cs",
    "bytes": 8585,
    "sha256": "4088d81774bd4caf1e4a506c828125fc900c530590ddb56842a2601291a87d70",
    "blob": "5e54421f1b00d13cefa1d30a09b471b14cb9414a",
    "kind": "source"
  },
  {
    "module": "B",
    "name": "R12B_INTERFACE_CONTRACT.md",
    "path": "archive/checkpoints/2026-12-04-r12-f1/B/R12B_INTERFACE_CONTRACT.md",
    "bytes": 4934,
    "sha256": "8194f17d0f02b940cd267fbf903164de3a0e2f06fac133c62f002a8d6f285f49",
    "blob": "3af93014bea7f4dbfc885c8f5ebaeb74fac146c9",
    "kind": "plan_or_contract"
  },
  {
    "module": "B",
    "name": "R12B_TEST_PLAN.json",
    "path": "archive/checkpoints/2026-12-04-r12-f1/B/R12B_TEST_PLAN.json",
    "bytes": 13310,
    "sha256": "983d9d7783bf3ba1a0082a5db4d15e7f836182b06cb097cfb105da9f8c88089b",
    "blob": "a34862cbb798a21ceca5d7d7a149757c6c7e49cb",
    "kind": "plan_or_contract"
  },
  {
    "module": "C",
    "name": "CJ_A5_R12C_EvidencePersistence.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/C/CJ_A5_R12C_EvidencePersistence.cs",
    "bytes": 14983,
    "sha256": "d5ae7686c4f5fd39fc6dc16133b00889953920e4202e92a7123c5d48c347158f",
    "blob": "cb5228e5d27a81b74e9c08ed81f3cb051d11c8e4",
    "kind": "source"
  },
  {
    "module": "C",
    "name": "CJ_A5_R12C_SyntheticFileStore.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/C/CJ_A5_R12C_SyntheticFileStore.cs",
    "bytes": 2208,
    "sha256": "86fb318390368a809f88d46fdaf5918c0dc6b2b7a19b3037c32df19bdaddfd6a",
    "blob": "f1081b4509459ebbc46fb2e75305fa1adb7ebd3f",
    "kind": "source"
  },
  {
    "module": "C",
    "name": "CJ_A5_R12C_SyntheticTests.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/C/CJ_A5_R12C_SyntheticTests.cs",
    "bytes": 12738,
    "sha256": "43782c158516c5fd80050732349d27b15e535897fd51ca15d547279af4fdeed0",
    "blob": "14618b105134b40a79f5e9c8ade141be5d5260cc",
    "kind": "source"
  },
  {
    "module": "C",
    "name": "R12C_TEST_PLAN.json",
    "path": "archive/checkpoints/2026-12-04-r12-f1/C/R12C_TEST_PLAN.json",
    "bytes": 9264,
    "sha256": "9c5dbaf1b98938441d55b2d66da67ebaa2bf83a4e478386e7cbc863200b89a58",
    "blob": "5b37244a1a50041334a10ccb396830b8821009c6",
    "kind": "plan_or_contract"
  },
  {
    "module": "C",
    "name": "R12C_INTERFACE_CONTRACT.md",
    "path": "archive/checkpoints/2026-12-04-r12-f1/C/R12C_INTERFACE_CONTRACT.md",
    "bytes": 6398,
    "sha256": "c2e90226d9276bef6d9572a0bfe35e24afd23a2f10233881d24c45f071d1a8bf",
    "blob": "1c89cecf330ef22222cb911972982f1f98819d5c",
    "kind": "plan_or_contract"
  },
  {
    "module": "D",
    "name": "CJ_A5_R12D_LaunchSpec.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/D/CJ_A5_R12D_LaunchSpec.cs",
    "bytes": 3497,
    "sha256": "a8ebb292ea245c3569dd518bc0175e988fe60e18aef51c01e513efaac2fc7d97",
    "blob": "8783c8866284eb30c8aebbc652b213a8b6c6a96d",
    "kind": "source"
  },
  {
    "module": "D",
    "name": "CJ_A5_R12D_OuterEvidence.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/D/CJ_A5_R12D_OuterEvidence.cs",
    "bytes": 8734,
    "sha256": "ec6ac2ad9a4f9b0879010095b0a3ff592d142a3b4d4c04b5e799d050e6baab78",
    "blob": "93c81f93c6154a4b6a3b5ad697f59046b81ab4d4",
    "kind": "source"
  },
  {
    "module": "D",
    "name": "CJ_A5_R12D_OuterLauncher.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/D/CJ_A5_R12D_OuterLauncher.cs",
    "bytes": 15185,
    "sha256": "9ef307171252f2092f290a05bbc04c56a23081ec971b11fedd03762dd2653d58",
    "blob": "bd41ceeaceb19a3f077277c35980f6890a6b6e59",
    "kind": "source"
  },
  {
    "module": "D",
    "name": "CJ_A5_R12D_SyntheticTests.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/D/CJ_A5_R12D_SyntheticTests.cs",
    "bytes": 11001,
    "sha256": "84623b2f838d1faf1a14f65450cbd4c8fbb1d3ede4c522dd914bb58bba817897",
    "blob": "a62051a823b439f983a9fdc8bb5754e0a7afc94f",
    "kind": "source"
  },
  {
    "module": "D",
    "name": "R12D_INTERFACE_CONTRACT.md",
    "path": "archive/checkpoints/2026-12-04-r12-f1/D/R12D_INTERFACE_CONTRACT.md",
    "bytes": 6078,
    "sha256": "2b3ec51ebe66caf7c13438e9646ef908db6eb3388df02de1190faca339a63afd",
    "blob": "87d70d4b3b1fc889c8eb98d51ce8ecc9380f4087",
    "kind": "plan_or_contract"
  },
  {
    "module": "D",
    "name": "R12D_TEST_PLAN.json",
    "path": "archive/checkpoints/2026-12-04-r12-f1/D/R12D_TEST_PLAN.json",
    "bytes": 11433,
    "sha256": "ad17877871b6d36a17374a7cdd0b69d7b571ed325459f54e8d8fe49d310d8f0d",
    "blob": "bee1f4d20be7d94cab0462df9aa45fdce17c7c83",
    "kind": "plan_or_contract"
  },
  {
    "module": "E",
    "name": "CJ_A5_R12E_JobBoundary.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/E/CJ_A5_R12E_JobBoundary.cs",
    "bytes": 4480,
    "sha256": "f0dd4331e02b8903b62b79f8faf9388409cf3c8e520307517a6bb83c47c14e68",
    "blob": "d48edb20b7fc4b0d48ca7d469c8cc409996494a2",
    "kind": "source"
  },
  {
    "module": "E",
    "name": "CJ_A5_R12E_PrivateReceipt.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/E/CJ_A5_R12E_PrivateReceipt.cs",
    "bytes": 3101,
    "sha256": "c1f9e989888e2d37164ee8c4c0821d8b664463141644ce7b6a107100d21d34c9",
    "blob": "769bfad36a1c7ea2541bf9779f544d34b234d0b2",
    "kind": "source"
  },
  {
    "module": "E",
    "name": "CJ_A5_R12E_RaceOracle.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/E/CJ_A5_R12E_RaceOracle.cs",
    "bytes": 1126,
    "sha256": "ed9f0c1e6500c7341e07b13efc6841783ac773a5e475f7846a63e1e522c94b66",
    "blob": "3ac5c23a4192279928c18511afc1c1e8d9d46436",
    "kind": "source"
  },
  {
    "module": "E",
    "name": "CJ_A5_R12E_SyntheticRunner.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/E/CJ_A5_R12E_SyntheticRunner.cs",
    "bytes": 9277,
    "sha256": "eefebf3c96a86d4369cebcebaa443a0fca3d51a35b7e06bde07cd21c36ca2a5e",
    "blob": "67bcd7c1a4bf9bdb4778cdec71641b7e2ae22071",
    "kind": "source"
  },
  {
    "module": "E",
    "name": "CJ_A5_R12E_SyntheticWorker.cs",
    "path": "archive/checkpoints/2026-12-04-r12-f1/E/CJ_A5_R12E_SyntheticWorker.cs",
    "bytes": 2940,
    "sha256": "34f03450ddc22f3d8e2e6ef21a8aa4c782d47b12a19c04ed584562e10870fec0",
    "blob": "1d75ce0155db8e54312df6416f5f329d1c7d3f1b",
    "kind": "source"
  },
  {
    "module": "E",
    "name": "R12E_TEST_MATRIX.json",
    "path": "archive/checkpoints/2026-12-04-r12-f1/E/R12E_TEST_MATRIX.json",
    "bytes": 8863,
    "sha256": "6e0ee3d9651d7c9ade46a8723938d82f66fc252cc7b8bf966c308920a4e455ca",
    "blob": "393fcc9a725cec725591b4b7662b001a6ec1fc2d",
    "kind": "plan_or_contract"
  }
]
'@ | ConvertFrom-Json
$extraRows = @'
[
  {
    "name": "README.md",
    "path": "archive/checkpoints/2026-12-04-r12-f1/README.md",
    "bytes": 974,
    "sha256": "df142a33ca25fe05cece204932209b72a0b5053dd2c4726704b5acd79bbc67c8",
    "blob": "5e8ed7f4a145c38b289eb198dcd0348121c77139",
    "b64": "IyBDb3VwbGVKdWRnZSBBLjUgQmF0Y2gwMiBSMS4yIEYxIHNvdXJjZS1vbmx5IGNoZWNrcG9pbnQKCkFyY2hpdmUtb25seSBmcm96ZW4gY2FuZGlkYXRlLiAxNSBvcmlnaW5hbCBDIyBzb3VyY2VzLCA1IG9yaWdpbmFsIHRlc3QgcGxhbnMvbWF0cmljZXMgYW5kIDMgb3JpZ2luYWwgaW50ZXJmYWNlIGNvbnRyYWN0cywgcGx1cyB0aGlzIFJFQURNRSBhbmQgU09VUkNFX0lOREVYLmpzb24uIE9yaWdpbmFsIGZpbGVzIHJldGFpbiBleGFjdCBieXRlcy4gU2VlIFNPVVJDRV9JTkRFWC5qc29uIGZvciBwZXItZmlsZSBTSEEyNTYgYW5kIEdpdCBibG9iIGlkZW50aXRpZXMuCgpEbyBub3QgYnVpbGQsIGV4ZWN1dGUsIGludGVncmF0ZSBvciBtZXJnZS4gRjEgaW5kZXBlbmRlbnQgcmV2aWV3IGlzIG93bmVyLXRyYW5zbWl0dGVkOyBXaW5kb3dzIGNhbmRpZGF0ZSB0ZXN0cyBOT1RfRVhFQ1VURUQsIEYyIE5PVF9BVVRIT1JJWkVELCBFMzEvRDAxIGFuZCBBMTMvQTE0IE9QRU4sIFYxX05PX0dPLiBLbm93biBzdGF0aWMgZGVmZWN0cyByZW1haW47IGZpeHR1cmUgdGVzdCBrZXlzIGFuZCBHVUlEcyBhcmUgc3ludGhldGljIG9ubHkuCgpUaGUgc291cmNlLW9ubHkgcm9vdCBjb21taXQgZGVsaWJlcmF0ZWx5IGhhcyBubyBhcHBsaWNhdGlvbiB0cmVlLCBidWlsZCBwcm9qZWN0LCB3b3JrZmxvd3MsIG9yIHBhcmVudCBoaXN0b3J5LiBUaGUgb3JpZ2luYWwgZnVsbCByZXZpZXcgWklQLCByYXcgZXZpZGVuY2UsIGxvY2FsIGNsb3Nlb3V0IHNjcmlwdHMsIGFuZCBvdGhlciBleGNsdWRlZCBhc3NldHMgcmVtYWluIGxvY2FsbHkgcHJlc2VydmVkOyB0aGlzIGNoZWNrcG9pbnQgaXMgbm90IGFuIGV4aGF1c3RpdmUgYmFja3VwIG9yIGEgZGF0YWJhc2UgcmVjb3ZlcnkuIFRoZSBjYW5vbmljYWwgZGV2ZWxvcG1lbnQgYW5kIGdvdmVybmFuY2UgYmFzZWxpbmUgc3RheXMgb24gbWFpbjsgc2VlIGRyYWZ0IGdvdmVybmFuY2UgUFIgIzU0Lgo="
  },
  {
    "name": "SOURCE_INDEX.json",
    "path": "archive/checkpoints/2026-12-04-r12-f1/SOURCE_INDEX.json",
    "bytes": 10534,
    "sha256": "35226255dd1e2bae4bc6ba3875d98e7fcd32326416e5d9a06ffb88619400dec3",
    "blob": "389af6c2258df48db048df173026d5035b84c9a7",
    "b64": "ewogICJzY29wZSI6ICJTT1VSQ0VfT05MWV9DT05GSURFTlRJQUxJVFlfUkVWSUVXOyBOT1QgRVhFQ1VUSU9OIEFQUFJPVkFMIiwKICAiYmFzZV9tYWluIjogImNhZDM1NDQ3MWM2NzZhNDVhMGZjZTMxYWFiZWU4YjM2NzFlMmE5MjEiLAogICJnb3Zlcm5hbmNlX2RyYWZ0X3ByIjogNTQsCiAgIm91dGVyX3ppcF9zaGEyNTYiOiAiZmE3MmIzM2ViNWMxMzBjN2NhNWQ3ZmRkZDlkZjU4YjJlYmRlYWQwMWY1ZGM5OTEzYzY4YjE2MmFiYjcyNTAyNiIsCiAgImlubmVyX2FyY2hpdmVzIjogWwogICAgewogICAgICAibW9kdWxlIjogIkEiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJBX1NPVVJDRV9SRVZJRVcuemlwIiwKICAgICAgImJ5dGVzIjogMTIwMjIsCiAgICAgICJzaGEyNTYiOiAiNzFiMGNkMDkzMDQ2OGI4YThjODNmZTZjNDk4NDVlMTMzNTY2OTFlMTg0ZGM5MjU2MGYzMDdjM2JjMmNkMjllZiIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiQiIsCiAgICAgICJuYW1lIjogIkNKX0E1X1IxMkJfU09VUkNFX1JFVklFVy56aXAiLAogICAgICAiYnl0ZXMiOiAxNTA4MiwKICAgICAgInNoYTI1NiI6ICIzZWFjZTU0NTgwYTlhOWY5MTdlODlkOTk4ZWFhOTNhMDhhZWI0NDM0MDQ4YjJhNzg4NWEzMmYwNTk0NTNjOWFlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJDIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyQ19TT1VSQ0VfUkVWSUVXLnppcCIsCiAgICAgICJieXRlcyI6IDE5MjQzLAogICAgICAic2hhMjU2IjogIjc0OTllN2ZlZTJhNTgzM2ZiMzZiNjA3MzViYWE5YjMwOTBmMGM1Mjg4MmM3YTNiZWEyZDM1Nzc4ZWVmMTZjZWMiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkQiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJEX1NPVVJDRV9SRVZJRVcuemlwIiwKICAgICAgImJ5dGVzIjogMjE3MTQsCiAgICAgICJzaGEyNTYiOiAiY2IxODJiMjY3Mzk2ZDdlZDNjM2NlNzdjYjdiZGMzNWE2YmNmNDAyNmRhYzlhOWU1YTBmM2ZlM2IwOGU1MGFhNSIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiRSIsCiAgICAgICJuYW1lIjogIkNKX0E1X1IxMkVfU09VUkNFX1JFVklFVy56aXAiLAogICAgICAiYnl0ZXMiOiAxNjg1OSwKICAgICAgInNoYTI1NiI6ICJlZDg4Nzg4Y2VjNzdhMjc1YTVhMWM4ZGNjM2NlMWE0MDY2YzY5ZWEwYzIxMGEwNWM3YTU4MWE2Y2Q4ZDNmYmVhIgogICAgfQogIF0sCiAgImZpbGVzIjogWwogICAgewogICAgICAibW9kdWxlIjogIkEiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJBX0hhbmRsZU1ldGFkYXRhLmNzIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9BL0NKX0E1X1IxMkFfSGFuZGxlTWV0YWRhdGEuY3MiLAogICAgICAiYnl0ZXMiOiAxODUzOCwKICAgICAgInNoYTI1NiI6ICI2NjFiYzdlOGVhNzI0N2JkZGViNjE3ZGIxMDk4MjM4MTYwNTc5ZGZmOTNkMzRlNzQxODAxNDdkYmQ4OWY1YmZhIiwKICAgICAgImJsb2IiOiAiZmIzNzE2YTYyYjc2ZTllZjNmNmU2OGU1MDQxNTZjNzYxNjQ2ZjdkNiIsCiAgICAgICJraW5kIjogInNvdXJjZSIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiQSIsCiAgICAgICJuYW1lIjogIlIxMkFfVEVTVF9QTEFOLmpzb24iLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0EvUjEyQV9URVNUX1BMQU4uanNvbiIsCiAgICAgICJieXRlcyI6IDc1OTIsCiAgICAgICJzaGEyNTYiOiAiNGRjYmYyZmQ4MWQ4Mzg2YTliYzM5NjJkYzc1YWM2MTQwOTQwZTU4MDk1NzVmNWQxNjdlYzBmMWIyNzg3MmZhYSIsCiAgICAgICJibG9iIjogIjMzNzA0ZjU0MWYzNGJjM2FhMWRjY2NiYzg5YjE3ZWQwNTlkYTE4YzkiLAogICAgICAia2luZCI6ICJwbGFuX29yX2NvbnRyYWN0IgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJCIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyQl9EaWFnbm9zdGljRW5naW5lLmNzIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9CL0NKX0E1X1IxMkJfRGlhZ25vc3RpY0VuZ2luZS5jcyIsCiAgICAgICJieXRlcyI6IDEzODA4LAogICAgICAic2hhMjU2IjogIjYwMTZmZTk1YzI3MzEwMDgwOGRlYzViYTE3MDlhMDkzYWNiZWFmMWU2ZThlNzU4N2VhOTU3Mzc0M2FmOGI2Y2EiLAogICAgICAiYmxvYiI6ICIwMmQzZDBkZTgyMmIzZmNjNGExMzA2NDk4MzIyNDM2OWE2OTYyNzY3IiwKICAgICAgImtpbmQiOiAic291cmNlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJCIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyQl9TeW50aGV0aWNUZXN0cy5jcyIsCiAgICAgICJwYXRoIjogImFyY2hpdmUvY2hlY2twb2ludHMvMjAyNi0xMi0wNC1yMTItZjEvQi9DSl9BNV9SMTJCX1N5bnRoZXRpY1Rlc3RzLmNzIiwKICAgICAgImJ5dGVzIjogODU4NSwKICAgICAgInNoYTI1NiI6ICI0MDg4ZDgxNzc0YmQ0Y2FmMWU0YTUwNmM4MjgxMjVmYzkwMGM1MzA1OTBkZGI1Njg0MmEyNjAxMjkxYTg3ZDcwIiwKICAgICAgImJsb2IiOiAiNWU1NDQyMWYxYjAwZDEzY2VmYTFkMzBhMDliNDcxYjE0Y2I5NDE0YSIsCiAgICAgICJraW5kIjogInNvdXJjZSIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiQiIsCiAgICAgICJuYW1lIjogIlIxMkJfSU5URVJGQUNFX0NPTlRSQUNULm1kIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9CL1IxMkJfSU5URVJGQUNFX0NPTlRSQUNULm1kIiwKICAgICAgImJ5dGVzIjogNDkzNCwKICAgICAgInNoYTI1NiI6ICI4MTk0ZjE3ZDBmMDJiOTQwY2QyNjdmYmY5MDMxNjRkZTNhMGUyZjA2ZmFjMTMzYzYyZjAwMmE4ZDZmMjg1ZjQ5IiwKICAgICAgImJsb2IiOiAiM2FmOTMwMTRiZWE3ZjRkYmZjODg1YzhmNWViYWViNzRmYWMxNDZjOSIsCiAgICAgICJraW5kIjogInBsYW5fb3JfY29udHJhY3QiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkIiLAogICAgICAibmFtZSI6ICJSMTJCX1RFU1RfUExBTi5qc29uIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9CL1IxMkJfVEVTVF9QTEFOLmpzb24iLAogICAgICAiYnl0ZXMiOiAxMzMxMCwKICAgICAgInNoYTI1NiI6ICI5ODNkOWQ3NzgzYmYzYmExYTAwODJhNWRiNGQxNWU3ZjgzNjE4MmIwNmNiMDk3Y2ZiMTA1ZGE5ZjhjODgwODliIiwKICAgICAgImJsb2IiOiAiYTM0ODYyY2JiNzk4YTIxY2VjYTVkN2Q3YTE0OTc1N2M2YzdlNDljYiIsCiAgICAgICJraW5kIjogInBsYW5fb3JfY29udHJhY3QiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkMiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJDX0V2aWRlbmNlUGVyc2lzdGVuY2UuY3MiLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0MvQ0pfQTVfUjEyQ19FdmlkZW5jZVBlcnNpc3RlbmNlLmNzIiwKICAgICAgImJ5dGVzIjogMTQ5ODMsCiAgICAgICJzaGEyNTYiOiAiZDVhZTc2ODZjNGY1ZmQzOWZjNmRjMTYxMzNiMDA4ODk5NTM5MjBlNDIwMmU5MmE3MTIzYzVkNDhjMzQ3MTU4ZiIsCiAgICAgICJibG9iIjogImNiNTIyOGU1ZDI3YTgxYjc0ZTljMDhlZDgxZjNjYjA1MWQxMWM4ZTQiLAogICAgICAia2luZCI6ICJzb3VyY2UiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkMiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJDX1N5bnRoZXRpY0ZpbGVTdG9yZS5jcyIsCiAgICAgICJwYXRoIjogImFyY2hpdmUvY2hlY2twb2ludHMvMjAyNi0xMi0wNC1yMTItZjEvQy9DSl9BNV9SMTJDX1N5bnRoZXRpY0ZpbGVTdG9yZS5jcyIsCiAgICAgICJieXRlcyI6IDIyMDgsCiAgICAgICJzaGEyNTYiOiAiODZmYjMxODM5MDM2OGE4MDlmODhkNDZmZGFmNTkxOGMwZGM2YjJiN2ExOWIzMDM3YzMyZGYxOWJkYWRkZmQ2YSIsCiAgICAgICJibG9iIjogImYxMDgxYjQ1MDk0NTllYmJjNDZmYjJlNzUzMDVmYTFhZGI3ZWJkM2YiLAogICAgICAia2luZCI6ICJzb3VyY2UiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkMiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJDX1N5bnRoZXRpY1Rlc3RzLmNzIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9DL0NKX0E1X1IxMkNfU3ludGhldGljVGVzdHMuY3MiLAogICAgICAiYnl0ZXMiOiAxMjczOCwKICAgICAgInNoYTI1NiI6ICI0Mzc4MmMxNTg1MTZjNWZkODAwNTA3MzIzNDlkMjdiMTVlNTM1ODk3ZmQ1MWNhMTVkNTQ3Mjc5YWY0ZmRlZWQwIiwKICAgICAgImJsb2IiOiAiMTQ2MThiMTA1MTM0YjQwYTc5ZjVlOWM4YWRlMTQxYmU1ZDUyNjBjYyIsCiAgICAgICJraW5kIjogInNvdXJjZSIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiQyIsCiAgICAgICJuYW1lIjogIlIxMkNfVEVTVF9QTEFOLmpzb24iLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0MvUjEyQ19URVNUX1BMQU4uanNvbiIsCiAgICAgICJieXRlcyI6IDkyNjQsCiAgICAgICJzaGEyNTYiOiAiOWM1ZGJhZjFiOTg5Mzg0NDFkNTViMmQ2NmRhNjdlYmFhMmJmODNhNGU0NzgzODZlN2NiYzg2MzIwMGI4OWE1OCIsCiAgICAgICJibG9iIjogIjViMzcyNDRhMWE1MDA0MTMzNGExMGNjYjM5NjgzMGI4ODIxMDA5YzYiLAogICAgICAia2luZCI6ICJwbGFuX29yX2NvbnRyYWN0IgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJDIiwKICAgICAgIm5hbWUiOiAiUjEyQ19JTlRFUkZBQ0VfQ09OVFJBQ1QubWQiLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0MvUjEyQ19JTlRFUkZBQ0VfQ09OVFJBQ1QubWQiLAogICAgICAiYnl0ZXMiOiA2Mzk4LAogICAgICAic2hhMjU2IjogImMyZTkwMjI2ZDkyNzZiZWY2ZDk1NzJhMGJmZTM1ZTI0YWZkMjNhMmYxMDIzMzg4MWQyNGM0NWYwNzFkMWE4YmYiLAogICAgICAiYmxvYiI6ICIxYzg5Y2VjZjMzMGVmMjIyMjJjYjkxMTk3Mjk4MmYxZjk4ODE5ZDVjIiwKICAgICAgImtpbmQiOiAicGxhbl9vcl9jb250cmFjdCIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiRCIsCiAgICAgICJuYW1lIjogIkNKX0E1X1IxMkRfTGF1bmNoU3BlYy5jcyIsCiAgICAgICJwYXRoIjogImFyY2hpdmUvY2hlY2twb2ludHMvMjAyNi0xMi0wNC1yMTItZjEvRC9DSl9BNV9SMTJEX0xhdW5jaFNwZWMuY3MiLAogICAgICAiYnl0ZXMiOiAzNDk3LAogICAgICAic2hhMjU2IjogImE4ZWJiMjkyZWEyNDVjMzU2OWRkNTE4YmMwMTc1ZTk4OGZlNjBlMThhZWY1MWMwMWU1MTNlZmFhYzJmYzdkOTciLAogICAgICAiYmxvYiI6ICI4NzgzYzg4NjYyODRlYjMwYzhhZWJiYzY1MmIyMTNhOGI2YzZhOTZkIiwKICAgICAgImtpbmQiOiAic291cmNlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJEIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyRF9PdXRlckV2aWRlbmNlLmNzIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9EL0NKX0E1X1IxMkRfT3V0ZXJFdmlkZW5jZS5jcyIsCiAgICAgICJieXRlcyI6IDg3MzQsCiAgICAgICJzaGEyNTYiOiAiZWM2YWMyYWQ5YTRmOWIwODc5MDEwMDk1YjBhM2ZmNTkyZDE0MmEzYjRkNGMwNGI1ZTc5OWQwNTBlNmJhYWI3OCIsCiAgICAgICJibG9iIjogIjkzYzgxZjkzYzYxNTRhNGI2YTNiNWFkNjk3ZjU5MDQ2YjgxYWI0ZDQiLAogICAgICAia2luZCI6ICJzb3VyY2UiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkQiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJEX091dGVyTGF1bmNoZXIuY3MiLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0QvQ0pfQTVfUjEyRF9PdXRlckxhdW5jaGVyLmNzIiwKICAgICAgImJ5dGVzIjogMTUxODUsCiAgICAgICJzaGEyNTYiOiAiOWVmMzA3MTcxMjUyZjIwOTJmMjkwYTA1YmJjMDRjNTZhMjMwODFlYzk3MWIxMWZlZGQwMzc2MmRkMjY1M2Q1OCIsCiAgICAgICJibG9iIjogImJkNDFjZWVhY2ViMTlhM2YwNzcyNzdjMzU5ODBmNjg5MGE2YjZlNTkiLAogICAgICAia2luZCI6ICJzb3VyY2UiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkQiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJEX1N5bnRoZXRpY1Rlc3RzLmNzIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9EL0NKX0E1X1IxMkRfU3ludGhldGljVGVzdHMuY3MiLAogICAgICAiYnl0ZXMiOiAxMTAwMSwKICAgICAgInNoYTI1NiI6ICI4NDYyM2IyZjgzOGQxZmFmMWExNGY2NTQ1MGNiZDRjOGZiYjFkM2VkZTRjNTIyZGQ5MTRiYjU4YmJhODE3ODk3IiwKICAgICAgImJsb2IiOiAiYTYyMDUxYTgyM2I0MzlmOTgzYTlmZGM4YmI1NzU0ZTBhN2FmYzk0ZiIsCiAgICAgICJraW5kIjogInNvdXJjZSIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiRCIsCiAgICAgICJuYW1lIjogIlIxMkRfSU5URVJGQUNFX0NPTlRSQUNULm1kIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9EL1IxMkRfSU5URVJGQUNFX0NPTlRSQUNULm1kIiwKICAgICAgImJ5dGVzIjogNjA3OCwKICAgICAgInNoYTI1NiI6ICIyYjNlYzUxZWJlNjZjYWY3YzEzNDM4ZTk2NDZlZjkwOGRiNmViMzM4OGRmMDJkZTExOTBmYWNhMzM5YTYzYWZkIiwKICAgICAgImJsb2IiOiAiODdkNzBkNGIzYjFmYzg4OWM4ZWI5OGQ1MWNlOGVjYzkzODBmNDA4NyIsCiAgICAgICJraW5kIjogInBsYW5fb3JfY29udHJhY3QiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkQiLAogICAgICAibmFtZSI6ICJSMTJEX1RFU1RfUExBTi5qc29uIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9EL1IxMkRfVEVTVF9QTEFOLmpzb24iLAogICAgICAiYnl0ZXMiOiAxMTQzMywKICAgICAgInNoYTI1NiI6ICJhZDE3ODc3ODcxYjZkMzZhMTczNzRhN2NkZDBiNjlkN2I1NzFlZDMyNTQ1OWY1NGU4ZDhmZTQ5ZDMxMGQ4ZjBkIiwKICAgICAgImJsb2IiOiAiYmVlMWY0ZDIwYmU3ZDk0Y2FiMDQ2MmRmOWFhNDVmZGNlMTdjN2M4MyIsCiAgICAgICJraW5kIjogInBsYW5fb3JfY29udHJhY3QiCiAgICB9LAogICAgewogICAgICAibW9kdWxlIjogIkUiLAogICAgICAibmFtZSI6ICJDSl9BNV9SMTJFX0pvYkJvdW5kYXJ5LmNzIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9FL0NKX0E1X1IxMkVfSm9iQm91bmRhcnkuY3MiLAogICAgICAiYnl0ZXMiOiA0NDgwLAogICAgICAic2hhMjU2IjogImYwZGQ0MzMxZTAyYjg5MDNiNjJiNzlmOGZhZjkzODg0MDljZjNjOGU1MjAzMDc1MTdhNmJiODNjNDdjMTRlNjgiLAogICAgICAiYmxvYiI6ICJkNDhlZGIyMGI3ZmM0YjBkNDhjYTdkNDY5YzhjYzQwOTk5NjQ5NGEyIiwKICAgICAgImtpbmQiOiAic291cmNlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJFIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyRV9Qcml2YXRlUmVjZWlwdC5jcyIsCiAgICAgICJwYXRoIjogImFyY2hpdmUvY2hlY2twb2ludHMvMjAyNi0xMi0wNC1yMTItZjEvRS9DSl9BNV9SMTJFX1ByaXZhdGVSZWNlaXB0LmNzIiwKICAgICAgImJ5dGVzIjogMzEwMSwKICAgICAgInNoYTI1NiI6ICJjMWY5ZTk4OTg4OGUyZDM3MTY0ZWU4YzRjMDgyMWQ4YjY2NDQ2MzE0MTY0NGNlN2I2YTEwNzEwMGQyMWQzNGM5IiwKICAgICAgImJsb2IiOiAiNzY5YmZhZDM2YTFjN2VhMjU0MWJmOTc3OWY1NDRkMzRiMjM0ZDBiMiIsCiAgICAgICJraW5kIjogInNvdXJjZSIKICAgIH0sCiAgICB7CiAgICAgICJtb2R1bGUiOiAiRSIsCiAgICAgICJuYW1lIjogIkNKX0E1X1IxMkVfUmFjZU9yYWNsZS5jcyIsCiAgICAgICJwYXRoIjogImFyY2hpdmUvY2hlY2twb2ludHMvMjAyNi0xMi0wNC1yMTItZjEvRS9DSl9BNV9SMTJFX1JhY2VPcmFjbGUuY3MiLAogICAgICAiYnl0ZXMiOiAxMTI2LAogICAgICAic2hhMjU2IjogImVkOWYwYzFlNjUwMGM3MzQxZTA3YjEzZWZjNjg0MTc4M2FjNzczYTVlNDc1Zjc4NDZhNjNlMWU1MjJjOTRiNjYiLAogICAgICAiYmxvYiI6ICIzYWM1YzIzYTQxOTIyNzk5MjhjMTg1MTFhZmMxYzFlOGQ5ZDQ2NDM2IiwKICAgICAgImtpbmQiOiAic291cmNlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJFIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyRV9TeW50aGV0aWNSdW5uZXIuY3MiLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0UvQ0pfQTVfUjEyRV9TeW50aGV0aWNSdW5uZXIuY3MiLAogICAgICAiYnl0ZXMiOiA5Mjc3LAogICAgICAic2hhMjU2IjogImVlZmViZjNjOTZhODZkNDM2OWNlYmNlYmFhNDQzYTBmY2EzZDUxYTM1YjdlMDZiZGUwN2NkMjFjMzZjYTJhNWUiLAogICAgICAiYmxvYiI6ICI2N2JjZDdjMWE0YmY5YmRiNDc3OGNkZWM3MTY0MWI3ZTJhZTIyMDcxIiwKICAgICAgImtpbmQiOiAic291cmNlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJFIiwKICAgICAgIm5hbWUiOiAiQ0pfQTVfUjEyRV9TeW50aGV0aWNXb3JrZXIuY3MiLAogICAgICAicGF0aCI6ICJhcmNoaXZlL2NoZWNrcG9pbnRzLzIwMjYtMTItMDQtcjEyLWYxL0UvQ0pfQTVfUjEyRV9TeW50aGV0aWNXb3JrZXIuY3MiLAogICAgICAiYnl0ZXMiOiAyOTQwLAogICAgICAic2hhMjU2IjogIjM0ZjAzNDUwZGRjMjJmM2Q4ZTJlNmVmMjFhOGFhNGM3ODJkNDdiMTJhMTljMDRlZDU4NDU2MmUxMDg3MGZlYzAiLAogICAgICAiYmxvYiI6ICIxZDc1Y2UwMTU1ZGI4ZTU0MzEyZGY2NDE2ZjVmMzI5ZDFjN2QzZjFiIiwKICAgICAgImtpbmQiOiAic291cmNlIgogICAgfSwKICAgIHsKICAgICAgIm1vZHVsZSI6ICJFIiwKICAgICAgIm5hbWUiOiAiUjEyRV9URVNUX01BVFJJWC5qc29uIiwKICAgICAgInBhdGgiOiAiYXJjaGl2ZS9jaGVja3BvaW50cy8yMDI2LTEyLTA0LXIxMi1mMS9FL1IxMkVfVEVTVF9NQVRSSVguanNvbiIsCiAgICAgICJieXRlcyI6IDg4NjMsCiAgICAgICJzaGEyNTYiOiAiNmUwZWUzZDk2NTFkN2M5YWRlNDZhODcyMzkzOGQ4MmY2NmZjMjUyY2M3YjhiZjk2NmMzMDg5MjBhNGU0NTVjYSIsCiAgICAgICJibG9iIjogIjM5M2ZjYzlhNzI1Y2VjNzI1NTkxYjRiNzY2MmIwMDFhNmVjMWZjMmQiLAogICAgICAia2luZCI6ICJwbGFuX29yX2NvbnRyYWN0IgogICAgfQogIF0sCiAgInJldmlld19ub3RlcyI6IFsKICAgICJBOiBnZW5lcmljIHN5bnRoZXRpYyBmaXh0dXJlIHByZWZpeCBhbmQgbmF0aXZlIEFQSSBkZWNsYXJhdGlvbnMgb25seTsgbm8gcmVhbCBoaXN0b3JpY2FsIGZpbGUgbmFtZXMuIiwKICAgICJCOiBleGNlcHRpb24gY2FwdHVyZSBpbXBsZW1lbnRhdGlvbiBhbmQgc3ludGhldGljIGVycm9ycyBvbmx5OyBubyBjYXB0dXJlZCBleGNlcHRpb24gZGF0YS4iLAogICAgIkM6IHBlcnNpc3RlbmNlIG1vZGVsLCBzdG9yYWdlIGNhbmRpZGF0ZSBhbmQgc3ludGhldGljIHRlc3Qgc2VudGluZWxzOyBubyBhY3R1YWwgZXZpZGVuY2UgcGF5bG9hZHMgb3IgcHJpdmF0ZSBsb2dzLiIsCiAgICAiRDogbGF1bmNoL2pvdXJuYWwgY29kZSBhbmQgZmFrZSBib3VuZGFyeS9maXh0dXJlOyBubyByZWFsIHdvcmtlciwgY3JlZGVudGlhbHMgb3IgY2FwdHVyZWQgcHJvY2VzcyBvdXRwdXRzLiIsCiAgICAiRTogZGV0ZXJtaW5pc3RpYyB6ZXJvIHRlc3Qga2V5LCBmaXhlZCBzeW50aGV0aWMgR1VJRHMsIGluLW1lbW9yeSByZWNlaXB0IGFuZCByYWNlIG9yYWNsZTsgbm8gcmVhbCBjcmVkZW50aWFscyBvciB0cmFuc3BvcnQgZGF0YS4iLAogICAgIlNlbGVjdGVkIHBsYW5zL2NvbnRyYWN0cyBjb250YWluIHByb3Zpc2lvbmFsIHN5bnRoZXRpYyBiZWhhdmlvciwgbm90IHByaXZhdGUgZXhlY3V0aW9uIHJlcG9ydHMuIEEgcGxhbm5lZCBFLXJvb3QgcGF0aCBpcyBjYW5vbmljYWwgcHJvamVjdCBpbmZyYXN0cnVjdHVyZSwgbm90IGEgcGVyc29uYWwgYWNjb3VudCBwYXRoLiIsCiAgICAiRG8gbm90IGV4ZWN1dGUgb3IgY29tcGlsZTsga25vd24gRjEgZGVmZWN0cyByZW1haW4uIE5vIGluZGVwZW5kZW50IHNlY3VyaXR5IGFjY2VwdGFuY2UuIgogIF0sCiAgImV4Y2x1ZGVkIjogWwogICAgIk9yaWdpbmFsIFpJUHMiLAogICAgIkYxL3ByaXZhdGUgcmV2aWV3IGFuZCBkZXZlbG9wbWVudCByZXBvcnRzIiwKICAgICJSYXcgcmVwb3J0cyBhbmQgc3RyZWFtcyIsCiAgICAiUjEvUjIgbG9jYWwgUG93ZXJTaGVsbCBzY3JpcHRzIHdpdGggbWFjaGluZS1zcGVjaWZpYyBwYXRocyIsCiAgICAiT3RoZXIgZGFpbHkgYXNzZXRzIG91dHNpZGUgdGhpcyBib3VuZGVkIGludmVudG9yeSIKICBdLAogICJyZWxlYXNlX2dhdGUiOiAiVjFfTk9fR08iLAogICJmMiI6ICJOT1RfQVVUSE9SSVpFRCIsCiAgImNvbXBsZXRlX3JlY292ZXJ5IjogIk5PVF9DTEFJTUVEIgp9Cg=="
  }
]
'@ | ConvertFrom-Json
$allRows = @($sourceRows) + @($extraRows)
$reportDir = $null
$logDir = $null
$hooksDir = $null
$callNumber = 0
$commitId = $null
$pushAttempted = $false
$remoteVerified = $false
$restoreCount = 0
$actualRows = [System.Collections.Generic.List[object]]::new()
$gitCalls = [System.Collections.Generic.List[object]]::new()
$reportHash = $null
$exitCode = 1
$failedType = $null
$failedLine = $null
$failedCode = $null
$failedStackLines = @()
$gitVersionEvidence = $null
function Header([string]$Message) {
    if ($PSVersionTable.PSVersion.Major -ge 7 -and $null -ne $Host.UI.PSObject.Properties['SupportsVirtualTerminal'] -and $Host.UI.SupportsVirtualTerminal) {
        Write-Host ($PSStyle.Foreground.FromRgb(0,160,210) + $Message + $PSStyle.Reset)
    } else { Write-Host $Message -ForegroundColor Cyan }
}
function Require([bool]$Condition,[string]$Code) { if (-not $Condition) { throw [System.InvalidOperationException]::new($Code) } }
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function GuardPath([string]$Path,[bool]$Leaf) {
    $full = [IO.Path]::GetFullPath($Path)
    Require ($full -ceq $Path) 'NONCANONICAL_PATH'
    Require ($full -match '^[CDE]:\\') 'UNEXPECTED_DRIVE'
    Require (-not $full.Substring(2).Contains(':')) 'ADS_PATH_BLOCKED'
    $drive = [IO.Path]::GetPathRoot($full)
    $parts = @($full.Substring($drive.Length).Split('\',[StringSplitOptions]::RemoveEmptyEntries))
    $current = $drive
    $item = Get-Item -LiteralPath $current -Force
    Require (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'ROOT_REPARSE_BLOCKED'
    for ($index = 0; $index -lt $parts.Count; $index++) {
        $current = Join-Path $current $parts[$index]
        $item = Get-Item -LiteralPath $current -Force
        Require (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_BLOCKED'
        if ($Leaf -and $index -eq ($parts.Count - 1)) { Require ($item -is [IO.FileInfo]) 'WRONG_FILE_TYPE' }
        else { Require ($item -is [IO.DirectoryInfo]) 'WRONG_DIRECTORY_TYPE' }
    }
}
function MakeNewDir([string]$Path) {
    GuardPath ([IO.Path]::GetDirectoryName($Path)) $false
    Require (-not (Test-Path -LiteralPath $Path)) 'DESTINATION_EXISTS'
    [void](New-Item -ItemType Directory -Path $Path -ErrorAction Stop)
    GuardPath $Path $false
}
function CheckFile([string]$Path,$Row) {
    GuardPath $Path $true
    Require ((Get-Item -LiteralPath $Path).Length -eq [long]$Row.bytes) 'FILE_SIZE_MISMATCH'
    Require ((FileHash $Path) -ceq [string]$Row.sha256) 'FILE_SHA256_MISMATCH'
}
function WriteNewBytes([string]$Path,[byte[]]$Bytes) {
    GuardPath ([IO.Path]::GetDirectoryName($Path)) $false
    $stream = [IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $stream.Write($Bytes,0,$Bytes.Length); $stream.Flush($true) } finally { $stream.Dispose() }
}
function EnsureKnownParent([string]$Base,[string]$Relative) {
    Require ($Relative -cmatch '^archive/checkpoints/2026-12-04-r12-f1/(?:[A-E]/)?[A-Za-z0-9_.-]+$') 'BAD_REPOSITORY_PATH'
    $cursor = $Base
    $segments = $Relative.Split('/')
    for ($n=0;$n -lt ($segments.Length-1);$n++) {
        $cursor = Join-Path $cursor $segments[$n]
        if (-not (Test-Path -LiteralPath $cursor)) { MakeNewDir $cursor } else { GuardPath $cursor $false }
    }
    return (Join-Path $cursor $segments[-1])
}
function ZipEntryBytes($Zip,[string]$Name,[long]$Size) {
    $entries = @($Zip.Entries | Where-Object { $_.FullName -ceq $Name })
    Require ($entries.Count -eq 1) 'ZIP_ENTRY_NOT_UNIQUE'
    Require ($entries[0].Length -eq $Size -and $Size -gt 0 -and $Size -le 262144) 'ZIP_ENTRY_SIZE_MISMATCH'
    $entryStream = $entries[0].Open()
    $memory = [IO.MemoryStream]::new()
    try { $entryStream.CopyTo($memory); Require ($memory.Length -eq $Size) 'ZIP_READ_SIZE_MISMATCH'; return ,$memory.ToArray() }
    finally { $entryStream.Dispose(); $memory.Dispose() }
}
function BytesHash([byte[]]$Bytes) { [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant() }
function GitText([string]$Repo,[string]$Tag,[string[]]$Argv) {
    $script:callNumber++
    $stem = ('{0:D3}-{1}' -f $script:callNumber,$Tag)
    $errPath = Join-Path $logDir ($stem + '.stderr.txt')
    $outPath = Join-Path $logDir ($stem + '.stdout.txt')
    $nativeOut = @(& $gitExe -C $Repo "--git-dir=$Repo" -c "core.hooksPath=$hooksDir" -c core.autocrlf=false @Argv 2> $errPath)
    $nativeExit = $LASTEXITCODE
    $utf = [Text.UTF8Encoding]::new($false)
    WriteNewBytes $outPath ($utf.GetBytes(($nativeOut -join "`n")))
    $script:gitCalls.Add([ordered]@{tag=$Tag;exit=$nativeExit;stdout_sha256=(FileHash $outPath);stderr_sha256=(FileHash $errPath)})
    Require ($nativeExit -eq 0) ('GIT_FAILED_' + $Tag + '_EXIT_' + $nativeExit)
    return $nativeOut
}
function GitOne([string]$Repo,[string]$Tag,[string[]]$Argv) {
    $resultLines = @(GitText $Repo $Tag $Argv)
    Require ($resultLines.Count -eq 1) ('UNEXPECTED_GIT_OUTPUT_' + $Tag)
    return [string]$resultLines[0]
}
function VerifyRef([string]$Repo,[string]$Tag,[string]$Ref,[string]$Expected) {
    $refLine = GitOne $Repo $Tag @('ls-remote','--refs',$url,$Ref)
    Require ($refLine -ceq ($Expected + "`t" + $Ref)) ('REMOTE_REF_MISMATCH_' + $Tag)
}
function RawRestore([string]$Repo,[string]$Object,[string]$Dest,[string]$Tag) {
    GuardPath ([IO.Path]::GetDirectoryName($Dest)) $false
    Require (-not (Test-Path -LiteralPath $Dest)) 'RESTORE_EXISTS'
    $script:callNumber++
    $errPath = Join-Path $logDir (('{0:D3}-{1}' -f $script:callNumber,$Tag) + '.stderr.txt')
    # PowerShell 7.4+ native stdout file redirection preserves the byte stream.
    & $gitExe -C $Repo "--git-dir=$Repo" -c "core.hooksPath=$hooksDir" -c core.autocrlf=false cat-file blob $Object 2> $errPath > $Dest
    $nativeExit = $LASTEXITCODE
    $script:gitCalls.Add([ordered]@{tag=$Tag;exit=$nativeExit;stdout_sha256=(FileHash $Dest);stderr_sha256=(FileHash $errPath)})
    Require ($nativeExit -eq 0) ('GIT_RAW_RESTORE_FAILED_' + $Tag)
}
Header '===== CJ R12 F1 SOURCE-ONLY CHECKPOINT R2B PR58 ====='
try {
    Require ($PSVersionTable.PSVersion.ToString() -ceq '7.6.10') 'POWERSHELL_VERSION_MISMATCH'
    Require ((Get-ExecutionPolicy).ToString() -ceq 'RemoteSigned') 'EXECUTION_POLICY_MISMATCH'
    Require ($ExpectedSourceSha256 -cmatch '^[0-9a-f]{64}$') 'SOURCE_PIN_INVALID'
    GuardPath $PSCommandPath $true
    Require ((FileHash $PSCommandPath) -ceq $ExpectedSourceSha256) 'SCRIPT_PIN_MISMATCH'
    GuardPath $gitExe $true
    Require ((FileHash $gitExe) -ceq $gitPin) 'GIT_BINARY_PIN_MISMATCH'
    $gitVersionInfo = (Get-Item -LiteralPath $gitExe).VersionInfo
    $gitVersionEvidence = [ordered]@{
        file_version = [string]$gitVersionInfo.FileVersion
        product_version = [string]$gitVersionInfo.ProductVersion
        file_major = [int]$gitVersionInfo.FileMajorPart
        file_minor = [int]$gitVersionInfo.FileMinorPart
        file_build = [int]$gitVersionInfo.FileBuildPart
        file_private = [int]$gitVersionInfo.FilePrivatePart
    }
    Require ($gitVersionEvidence.file_version -ceq '2.55.0.windows.4') 'GIT_FILE_VERSION_TEXT_MISMATCH'
    Require ($gitVersionEvidence.product_version -ceq '2.55.0.windows.4') 'GIT_PRODUCT_VERSION_TEXT_MISMATCH'
    Require ($gitVersionEvidence.file_major -eq 2 -and $gitVersionEvidence.file_minor -eq 55 -and $gitVersionEvidence.file_build -eq 0 -and $gitVersionEvidence.file_private -eq 4) 'GIT_FILE_VERSION_NUMERIC_MISMATCH'
    Require ((FileHash $gitExe) -ceq $gitPin) 'GIT_BINARY_PIN_CHANGED_AFTER_METADATA'
    Write-Output 'GIT_VERSION_METADATA=PASS'
    foreach ($envName in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_NAMESPACE','GIT_TEMPLATE_DIR','GIT_TRACE','GIT_TRACE_PACKET','GIT_TRACE_CURL','GIT_TRACE2','GIT_TRACE2_EVENT','GIT_TRACE2_PERF')) {
        Require ([string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($envName))) 'UNEXPECTED_GIT_ENVIRONMENT'
    }
    $env:GIT_TERMINAL_PROMPT='0'
    $env:GCM_INTERACTIVE='Never'
    GuardPath $root $false
    GuardPath $inputPath $true
    Require ((Get-Item -LiteralPath $inputPath).Length -eq 112577 -and (FileHash $inputPath) -ceq $inputPin) 'INPUT_ZIP_MISMATCH'
    Require ($sourceRows.Count -eq 23 -and @($sourceRows | Where-Object {$_.kind -ceq 'source'}).Count -eq 15 -and $allRows.Count -eq 25) 'ALLOWLIST_COUNT_MISMATCH'
    Require (@($allRows.path | Sort-Object -Unique).Count -eq 25) 'ALLOWLIST_DUPLICATE'
    foreach ($sub in @('Testing\Scripts','Testing\Reports','Backups')) { GuardPath (Join-Path $root $sub) $false }
    $stage = 'CREATE_UNIQUE_LOCAL_EVIDENCE'
    $scriptDir = Join-Path $root ('Testing\Scripts\' + $runId); MakeNewDir $scriptDir
    $savedScript = Join-Path $scriptDir 'CJ_20261204_Source_Checkpoint_R2B_PR58.ps1'
    WriteNewBytes $savedScript ([IO.File]::ReadAllBytes($PSCommandPath))
    Require ((FileHash $savedScript) -ceq $ExpectedSourceSha256) 'SAVED_SCRIPT_MISMATCH'
    $reportDir = Join-Path $root ('Testing\Reports\' + $runId); MakeNewDir $reportDir
    $logDir = Join-Path $reportDir 'PRIVATE_GIT'; MakeNewDir $logDir
    $work = Join-Path $root ('Backups\' + $runId); MakeNewDir $work
    $outDir = Join-Path $work 'Outgoing'; MakeNewDir $outDir
    $restoreDir = Join-Path $work 'RestoredFiles'; MakeNewDir $restoreDir
    $pushRepo = Join-Path $work 'OutgoingGit'; MakeNewDir $pushRepo
    $restoreRepo = Join-Path $work 'RestoreGit'; MakeNewDir $restoreRepo
    $hooksDir = Join-Path $work 'EmptyHooks'; MakeNewDir $hooksDir
    $stage = 'EXACT_SOURCE_EXTRACTION'
    $outerStream = [IO.File]::Open($inputPath,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    $outerZip = $null
    try {
        $outerZip = [IO.Compression.ZipArchive]::new($outerStream,[IO.Compression.ZipArchiveMode]::Read,$true)
        foreach ($archiveRow in $archiveRows) {
            [byte[]]$innerBytes = ZipEntryBytes $outerZip $archiveRow.name $archiveRow.bytes
            Require ((BytesHash $innerBytes) -ceq $archiveRow.sha256) 'INNER_ZIP_SHA256_MISMATCH'
            $innerStream = [IO.MemoryStream]::new($innerBytes,$false)
            $innerZip = $null
            try {
                $innerZip = [IO.Compression.ZipArchive]::new($innerStream,[IO.Compression.ZipArchiveMode]::Read,$true)
                foreach ($asset in @($sourceRows | Where-Object {$_.module -ceq $archiveRow.module})) {
                    [byte[]]$assetBytes = ZipEntryBytes $innerZip $asset.name $asset.bytes
                    Require ((BytesHash $assetBytes) -ceq $asset.sha256) 'ASSET_SHA256_MISMATCH'
                    $target = EnsureKnownParent $outDir $asset.path
                    WriteNewBytes $target $assetBytes
                    CheckFile $target $asset
                }
            } finally { if ($null -ne $innerZip) {$innerZip.Dispose()}; $innerStream.Dispose() }
        }
    } finally { if ($null -ne $outerZip) {$outerZip.Dispose()}; $outerStream.Dispose() }
    foreach ($asset in $extraRows) {
        $target = EnsureKnownParent $outDir $asset.path
        WriteNewBytes $target ([Convert]::FromBase64String($asset.b64))
        CheckFile $target $asset
    }
    Require ((FileHash $inputPath) -ceq $inputPin) 'POST_INPUT_PIN_MISMATCH'
    $stage = 'GIT_PREFLIGHT'
    [void](GitText $pushRepo 'init-outgoing' @('init','--bare','--template=','--object-format=sha1','.'))
    $version = GitOne $pushRepo 'version' @('--version')
    Require ($version -ceq 'git version 2.55.0.windows.4') 'GIT_RUNTIME_VERSION_MISMATCH'
    $resolvedUrl = GitOne $pushRepo 'url' @('ls-remote','--get-url',$url)
    Require ($resolvedUrl -ceq $url) 'GIT_REMOTE_URL_REWRITTEN'
    VerifyRef $pushRepo 'main-before' 'refs/heads/main' $mainPin
    $existing = @(GitText $pushRepo 'branch-absence' @('ls-remote','--refs',$url,$branchRef))
    Require ($existing.Count -eq 0) 'REMOTE_CHECKPOINT_ALREADY_EXISTS'
    $stage = 'BUILD_SOURCE_ONLY_GIT_OBJECTS'
    foreach ($asset in $allRows) {
        $target = Join-Path $outDir $asset.path.Replace('/','\')
        CheckFile $target $asset
        $gitBlob = GitOne $pushRepo 'hash-object' @('hash-object','-w','--no-filters','--',$target)
        Require ($gitBlob -ceq $asset.blob) 'GIT_BLOB_ID_MISMATCH'
        [void](GitText $pushRepo 'index' @('update-index','--add','--cacheinfo',('100644,' + $gitBlob + ',' + $asset.path)))
    }
    $tree = GitOne $pushRepo 'write-tree' @('write-tree')
    Require ($tree -cmatch '^[0-9a-f]{40}$') 'INVALID_TREE_ID'
    $treePaths = @(GitText $pushRepo 'tree-inventory' @('ls-tree','-r','--name-only',$tree))
    Require ($treePaths.Count -eq 25 -and @(Compare-Object -ReferenceObject @($allRows.path | Sort-Object) -DifferenceObject @($treePaths | Sort-Object) -CaseSensitive).Count -eq 0) 'TREE_ALLOWLIST_MISMATCH'
    $commitId = GitOne $pushRepo 'commit-tree' @('-c','user.name=CoupleJudge source checkpoint','-c','user.email=checkpoint@users.noreply.github.com','-c','commit.gpgsign=false','commit-tree',$tree,'-m','Archive only: R1.2 F1 exact source and test plans; V1_NO_GO')
    Require ($commitId -cmatch '^[0-9a-f]{40}$') 'INVALID_COMMIT_ID'
    $parentLine = GitOne $pushRepo 'commit-parents' @('rev-list','--parents','-n','1',$commitId)
    Require ($parentLine -ceq $commitId) 'CHECKPOINT_NOT_ROOT_COMMIT'
    $stage = 'PUSH_NEW_BRANCH'
    Require ((FileHash $gitExe) -ceq $gitPin) 'GIT_PIN_CHANGED_BEFORE_PUSH'
    VerifyRef $pushRepo 'main-before-push' 'refs/heads/main' $mainPin
    $existing = @(GitText $pushRepo 'branch-before-push' @('ls-remote','--refs',$url,$branchRef))
    Require ($existing.Count -eq 0) 'REMOTE_CHECKPOINT_ALREADY_EXISTS'
    $pushAttempted = $true
    [void](GitText $pushRepo 'push-new' @('push','--porcelain',$url,($commitId + ':' + $branchRef)))
    VerifyRef $pushRepo 'checkpoint-head' $branchRef $commitId
    $remoteVerified = $true
    $stage = 'INDEPENDENT_REMOTE_RAW_BLOB_RESTORE'
    [void](GitText $restoreRepo 'init-restore' @('init','--bare','--template=','--object-format=sha1','.'))
    [void](GitText $restoreRepo 'fetch-checkpoint' @('fetch','--no-tags','--depth=1',$url,($branchRef + ':' + $branchRef)))
    Require ((GitOne $restoreRepo 'restore-head' @('rev-parse',$branchRef)) -ceq $commitId) 'RESTORE_HEAD_MISMATCH'
    $restorePaths = @(GitText $restoreRepo 'restore-inventory' @('ls-tree','-r','--name-only',$commitId))
    Require ($restorePaths.Count -eq 25 -and @(Compare-Object -ReferenceObject @($allRows.path | Sort-Object) -DifferenceObject @($restorePaths | Sort-Object) -CaseSensitive).Count -eq 0) 'RESTORE_ALLOWLIST_MISMATCH'
    foreach ($asset in $allRows) {
        $obj = $commitId + ':' + $asset.path
        Require ((GitOne $restoreRepo 'restore-blob-id' @('rev-parse',$obj)) -ceq $asset.blob) 'REMOTE_BLOB_MISMATCH'
        $dest = EnsureKnownParent $restoreDir $asset.path
        RawRestore $restoreRepo $obj $dest 'raw-restore'
        CheckFile $dest $asset
        $restoreCount++
        $actualRows.Add([ordered]@{path=$asset.path;bytes=$asset.bytes;sha256=$asset.sha256;git_blob=$asset.blob;restored='MATCH'})
    }
    $stage = 'FINAL_RECHECK'
    VerifyRef $restoreRepo 'checkpoint-final' $branchRef $commitId
    VerifyRef $restoreRepo 'main-final' 'refs/heads/main' $mainPin
    Require ((FileHash $gitExe) -ceq $gitPin -and (FileHash $inputPath) -ceq $inputPin -and (FileHash $savedScript) -ceq $ExpectedSourceSha256) 'FINAL_PIN_MISMATCH'
    foreach ($asset in $allRows) { CheckFile (Join-Path $restoreDir $asset.path.Replace('/','\')) $asset; CheckFile (Join-Path $outDir $asset.path.Replace('/','\')) $asset }
    Require ($restoreCount -eq 25) 'RESTORE_COUNT_MISMATCH'
    $exitCode = 0
    $stage = 'COMPLETE_SCOPED'
} catch {
    $failedType = $_.Exception.GetType().FullName
    $failedLine = $_.InvocationInfo.ScriptLineNumber
    # Extract only numeric stack line positions; never publish private path/argument text.
    if (-not [string]::IsNullOrEmpty($_.ScriptStackTrace)) {
        $failedStackLines = @([regex]::Matches($_.ScriptStackTrace, ': line ([0-9]+)') | ForEach-Object { [int]$_.Groups[1].Value })
    }
    $failedCode = $_.Exception.Message
    if ($failedCode -cnotmatch '^[A-Z0-9_]+$') { $failedCode = 'REDACTED_EXCEPTION' }
}
if ($null -ne $reportDir -and (Test-Path -LiteralPath $reportDir -PathType Container)) {
    try {
        $reportPath = Join-Path $reportDir 'CHECKPOINT_REPORT.json'
        $report = [ordered]@{run_id=$runId;stage=$stage;exit=$exitCode;reviewed_main=$mainPin;branch=$branch;commit=$commitId;push_attempted=$pushAttempted;remote_head_verified=$remoteVerified;restored=$restoreCount;expected=25;files=@($actualRows.ToArray());git_calls=@($gitCalls.ToArray());source_sha256=$ExpectedSourceSha256;git_sha256=$gitPin;git_version_metadata=$gitVersionEvidence;failed_type=$failedType;failed_line=$failedLine;failed_stack_lines=$failedStackLines;failed_code=$failedCode;governance_pr=58;governance='MERGED_READBACK_PINNED';canonical_ll=$llPin;registry_version=$registryVersion;registry_count=$registryCount;registry_blob=$registryBlob;daily_closeout='INCOMPLETE';release_gate='V1_NO_GO';shutdown_authorization='NOT_ESTABLISHED';limitations=@('Point-in-time managed path checks, trusted local machine only.','Source-only checkpoint, not exhaustive daily inventory or database recovery.','No candidate execution or compilation.','No hard Git deadline; no automatic retry or rollback.','Git text stdout logs are normalized text; raw restore output is byte-verified. Private Git streams are local only.','A push attempt may have remote side effects even if later verification fails.')}
        $reportText = $report | ConvertTo-Json -Depth 12
        WriteNewBytes $reportPath ([Text.UTF8Encoding]::new($false).GetBytes($reportText))
        $reportHash = FileHash $reportPath
    } catch { $exitCode = 1; $stage = 'REPORT_PERSISTENCE_BLOCKED'; $failedType = $_.Exception.GetType().FullName; $failedLine = $_.InvocationInfo.ScriptLineNumber; $failedCode='REPORT_WRITE_OR_READBACK_FAILED' }
}
Header '===== FINAL CHECKPOINT REPORT ====='
Write-Output "RUN_ID=$runId"
Write-Output "CHECKPOINT_BRANCH=$branch"
Write-Output "CHECKPOINT_COMMIT=$commitId"
Write-Output "PUSH_ATTEMPTED=$pushAttempted; REMOTE_HEAD_VERIFIED=$remoteVerified"
Write-Output "REMOTE_RESTORED=$restoreCount/25; STAGE=$stage"
if ($exitCode -eq 0) { Write-Output 'CHECKPOINT_GATE=PASS_SCOPED_SOURCE_BYTES' } else { Write-Output "CHECKPOINT_GATE=BLOCKED; ERROR=$failedCode; TYPE=$failedType; LINE=$failedLine; STACK_LINES=$($failedStackLines -join ','); NO_AUTOMATIC_RETRY" }
if ($null -ne $reportHash) { Write-Output "REPORT_PATH=$reportPath"; Write-Output "REPORT_SHA256=$reportHash" }
Write-Output 'GOVERNANCE_PR=58; GOVERNANCE=MERGED_READBACK_PINNED; DAILY_CLOSEOUT=INCOMPLETE; RELEASE_GATE=V1_NO_GO; SHUTDOWN_AUTHORIZATION=NOT_ESTABLISHED'
exit $exitCode
