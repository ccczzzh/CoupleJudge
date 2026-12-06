"""CoupleJudge R3 joint sync gate for L3 P1F R2. No Docker/DB/F access.
Save the complete versioned package in Testing/Scripts.
No historical scripts are imported or executed. --self-test is synthetic only.
"""
import hashlib, json, os, stat, subprocess, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
OLD = '72a3594d7e228f843f643aa96d9134849f562cad'
TARGET = 'eafb1186997a331f0e8c9a6b04c1339a6635bb34'
CHECKPOINT = 'a03c8b0fde9367737c07c198c0a1cef42fffc95d'
ORIGIN='https://github.com/ccczzzh/CoupleJudge.git'
OWNER_CHECKPOINT='1c02ba7657f07eff55b2b85e06c13b9ebaa60011'
OWNER_BRANCH='checkpoint/2026-12-04-l3-p1f-r2-cp-r3-owner-20261204_104232_f89b24c7ef9a'
OWNER_REPORT_SHA='0a9c3f61fef1c576c270ce2a9b72c9acaf0a2e93dd24b42b7135733a5b5872a4'
OWNER_RUN='Testing/Runs/CJ_L3_P1F_R2_CHECKPOINT_R3_OWNER_20261204_104232_f89b24c7ef9a'
PINS = {'TODOLIST.md': 'ea884198118c2685d9f6ce3cd26013068fefa618', 'docs/LESSONS_LEARNED.md': '2e727a76ef1de2464dd2597941dd7063552a8bdd', 'docs/BASELINE_REGISTRY.json': '8ab4d64719cabe96aae89a6f9a4a7a53467a4110', 'AGENTS.md': 'f416254d4d8add025fd9965a28a6bc423b480381', 'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md': 'ebbeaccf263826656178f5c85b8854c5325d5138', 'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md': '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76', 'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md': '6317e4c3723002a6fcf7e069c34fc250c37a9391', 'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md': 'ed854d226d7c014ee4145483c6e9f5e32db4686f', 'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md': '1e84db578908f5cbaee0cb9179a7b22b01a27e55', 'docs/INDEX.md': 'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'}
CHANGED=set(list(PINS)[:3])
# Stable registry key, type, exact object, SHA256, status, report group.
CONTRACT = (('CJ_DOCKER_COLLECTOR_V11_D4B_ADAPTER', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/historical_adapter.py', '4638912e0e8fbb28d03384d572ad0841f2d421744d71474ddacb49caad52da1d', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4B_ADAPTER_TESTS', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/adapter_tests.py', '5b97cd3e0694756dde9192e88d2f037e461e82b4ac805950a470698187af6db5', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4B_NETWORK_DEPENDENCY', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/network_validator.py', '862eed1e1981ed9e197695638a9cfe3b643b41545014aa0d7f2d5ef3af0b965a', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4B_COMPARATOR', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/compare.py', '6123fea9694a3e66c859c0b06e5ae52a545695224338ad20622e713dabff0c2b', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4B_TESTS', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/comparator_tests.py', '5d2158d5d6ed8b6a650654b5f7a367fb2ceda50aa5e816149071ac80ad962b27', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4B_LAUNCHER', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/run_isolated.py', 'd2e51debec2e961cc2418f0cecb77cecd37947ba81a434c2b0b885e3f508e243', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4B_MANIFEST', 'MANIFEST_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/SOURCE_SHA256.txt', '4c198e1fa6bfa2622085d40f3814d8b820967538dd09c37dc6eb9a9c8fec24e2', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4C_CONFIG_REVIEW', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4C/config_review.py', 'b1ed61bd3cbf99238f256657ff0b50e2391dc1ca3dc0720db3b61c069e3f217b', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4C_TESTS', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4C/config_tests.py', '82242cfc8705102118d625b6e36913b0d90e23cd6372306b0aaf377e4728cc7e', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4C_LAUNCHER', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4C/run_d4c.py', 'f375bc35874ecd530d562b2e0e09de17ba83de1aa82b175b46d68fdbf1e03bd4', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D4C_MANIFEST', 'MANIFEST_SHA256', 'Testing/Scripts/CJ_Docker_Collector_v1.1_D4C/SOURCE_SHA256.txt', '3341f2813c07cee671dec0cecbc8df08622e070885a3d3b7ade2c1bf28ad635a', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'source_pins'), ('CJ_DOCKER_COLLECTOR_V11_D5C_8FIELD_R1_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_D5C_8FIELD_R1_20261203_201613_c691ffe3/RESULTS.json', '12d03ed602584e6fb3885bccc483c5f3d0df112f72a4c492ecaf3e2a909dee14', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'prior_evidence'), ('CJ_DOCKER_COLLECTOR_V11_D5C_8FIELD_R1_RUNNER', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_D5C_8Field_Review_R1.py', '7bf675a56dd7031405683aa22ef76eb10eb6c9e1cefac978d061a44af5262613', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'prior_evidence'), ('R1_1_INSPECT_FIELDS_REPORT', 'REPORT_SHA256', 'Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json', '01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'prior_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P0_SYNC_R1_RUNNER', 'SCRIPT_SHA256', 'Testing/Scripts/CJ_L3_P0_Sync_R1.py', 'b36868e9a13a1ecd23c8a9c342e7c003ef2c7b112beac485577d0dc3ebc1ccd2', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'prior_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P0_SYNC_R1_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P0_SYNC_R1_20261203_203247_914eca64/RESULTS.json', '7675b77bfaa24f11c1bf5a9ebb525c7836b71f4efc4a3b306114922a62d1db36', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'prior_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R2_WINDOWS_BLOCKED_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_R2_20261203_210142_2cffdd53/RESULTS.json', '0a15cbd48649e940f483cca9bcab28d37e99011707246ee790b6093fd1389c09', 'HISTORICAL_REFERENCE', 'failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R2_WINDOWS_SYNC_BLOCKED_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_PR19_SYNC_R2_20261203_210142_95028fe5/RESULTS.json', 'b7c642f82ac6152043cd0481ffc9c48b0548fd827bdefca30861d8f6fce49727', 'HISTORICAL_REFERENCE', 'failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R2_WINDOWS_SYNC_STDOUT', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_R2_20261203_210142_2cffdd53/SYNC.stdout', '8ec5eb17459d6773cf7bf0e51711656054bf15eabc9226f70f55bac60c85e903', 'HISTORICAL_REFERENCE', 'failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R3_WINDOWS_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_R3_20261203_214124_42f6683d/RESULTS.json', '70444d536f55eb15d360136a74c9181296ccb02e26c53ea7a517decf6a454f4f', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'r3_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R3_WINDOWS_SYNC_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_PR20_SYNC_R3_20261203_214124_dfb37134/RESULTS.json', 'c39bd1f6473a141113d6d0db4a0621f84f82e2d26a5444280fbe29e8f588cd16', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'r3_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R3_WINDOWS_SYNC_STDOUT', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_R3_20261203_214124_42f6683d/SYNC.stdout', '24201144383c5727f889d8ab86f66d70111b256afdeba2b4d121b0d14ba3bcd1', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'r3_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R3_WINDOWS_SYNC_SELFTEST', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_R3_20261203_214124_42f6683d/SYNC_HELPER_SELFTEST.stdout', '299779d7536ec37081909d0af8f1e23ba93f8d7b775f03cb90a9e1362df913f8', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'r3_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1AB_R3_WINDOWS_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1AB_R3_20261203_214124_42f6683d/TESTS.txt', 'eedfb3cc1f03bb6851c428039e4b2501d3d9115b98cd46049ee4138ef1b517c6', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'r3_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1C_R2_20261203_221800_a2c90644/RESULTS.json', '8e9027e919d70366dcad24f4a0839290abe109eb8112e02ffc6300cce7bfc644', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'c_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_SYNC_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1C_PR22_SYNC_R2_20261203_221800_8a6fdb6f/RESULTS.json', 'b325cda1aba85a359a4f316c8ddba18e541c0948b765174d3962d32b82516fdc', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'c_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_SYNC_STDOUT', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1C_R2_20261203_221800_a2c90644/SYNC.stdout', 'd17eaf57074216b521cbbb7db9b4c4850f4fe3af81b31b8a090d83e8b075af5d', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'c_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_SYNC_SELFTEST', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1C_R2_20261203_221800_a2c90644/SYNC_HELPER_SELFTEST.stdout', '526f1be8aeba4c5a04f55e64109c65ed1b256020475b3bf8274ccf34d9f71e6c', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'c_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_AB_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1C_R2_20261203_221800_a2c90644/TESTS.txt', 'eedfb3cc1f03bb6851c428039e4b2501d3d9115b98cd46049ee4138ef1b517c6', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'c_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_C_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1C_R2_20261203_221800_a2c90644/PROJECTION_TESTS.txt', '487648b2c807f2712a6e6704ed27571671225a358d8f78566c6f6d1db00c4b39', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'c_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_R1_20261203_224456_be80677e/RESULTS.json', '8787fcf61ac418896c2984a5d95d0c51f628c705862f11bc1935c5fd3179452c', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_SYNC_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_PR23_SYNC_R1_20261203_224457_91ba421b/RESULTS.json', '73019584d3683032467698d11f136ae091e4c0945a50ae322cf84bb06f5ebd2d', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_SYNC_STDOUT', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_R1_20261203_224456_be80677e/SYNC.stdout', '4bca3dc4ae2b57490b24cb80e66f70d23166f9495493f7354f6b666fe097786d', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_SYNC_SELFTEST', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_R1_20261203_224456_be80677e/SYNC_HELPER_SELFTEST.stdout', '536ba994519a2be3b517a6d77a234ff31c4615c042b9f0b110230b163717b784', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_AB_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_R1_20261203_224456_be80677e/TESTS.txt', '74c37b6ec1d263df5e4cdce89c25756f33c50860b2013a0ab066c4cdc2529123', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_C_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_R1_20261203_224456_be80677e/PROJECTION_TESTS.txt', '01f3beebdb665b7a12a74a27996060dcb2621e34a3bb3e8b24c6f221ac92bdd0', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_D_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1D_R1_20261203_224456_be80677e/ENDPOINT_TESTS.txt', '953c40f0db0b084f39630cbebf13e7a7e0bda5ee3324c02e2dedeef2106e8728', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'd_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R1_WINDOWS_BLOCKED_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R1_20261204_085322_bf1fbd2350aa/RESULTS.json', 'c1b0c839e0a9e2d0e3775fc9ad4496be4ea7c27df48aa7fcd241025ef7e6ab06', 'HISTORICAL_REFERENCE', 'e_failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R1_WINDOWS_BLOCKED_SYNC_STDOUT', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R1_20261204_085322_bf1fbd2350aa/SYNC.stdout', '66640a6166959e79cf4a02f621b2467983ae8dcacdab5715b30f3dbe25bd0a16', 'HISTORICAL_REFERENCE', 'e_failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R1_WINDOWS_BLOCKED_SYNC_STDERR', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R1_20261204_085322_bf1fbd2350aa/SYNC.stderr', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'HISTORICAL_REFERENCE', 'e_failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R1_WINDOWS_BLOCKED_CHILD_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_PR24_SYNC_R1_20261204_085322_96e260c0/RESULTS.json', 'fac5d7cc5394774f38d333b0e3f064e4bc79e1bbae960ea0ffebb1ffed9fe6c1', 'HISTORICAL_REFERENCE', 'e_failed_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/RESULTS.json', '7727581152800d150294c4424cf70d23e13b7ea38eba4f57e377a58d937018f9', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_SYNC_REPORT', 'REPORT_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_PR25_SYNC_R2_20261204_090710_eb9aaeb0/RESULTS.json', '31536a9786b611fe99a9005596558eadfd1a470adfcbec7e2d3b6b6971d2a47f', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_SYNC_STDOUT', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/SYNC.stdout', '7ff0a992c5d02294c999bf6ed42d645f2ffeb5b67b152d1b3a2b895634e8bde3', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_SYNC_STDERR', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/SYNC.stderr', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_SYNC_SELFTEST', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/SYNC_HELPER_SELFTEST.stdout', '0ed206f3484b3ffb70645e802853b712cecb2e43369379324add7c481fab5299', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_SYNC_SELFTEST_STDERR', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/SYNC_HELPER_SELFTEST.stderr', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_AB_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/AB_TESTS.txt', '88c4b9291b5a0101d87589f187fcb7d30bbff35be4f12b5815ca0e26874879f4', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_C_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/C_TESTS.txt', '6872d061cdf3e623f1c51d16c7af2d1979f8e52dd53c71f85fa1a66f88230665', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_D_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/D_TESTS.txt', '2cd49ad2a04c37d28a27856cf572230498e1ff848cb68c8f4562284646131014', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'), ('CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_E_TEST_LOG', 'FILE_SHA256', 'Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/E_TESTS.txt', 'f8ee1c4f305c19928740ffdfb75502cc7a02a1042aa72eb8fd9ef799504496cf', 'REFERENCE_CURRENT_RECHECK_REQUIRED', 'e_r2_evidence'))
CANONICAL_DIGEST = '9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe'
E_R1_PACKAGE_PINS = {'CJ_L3_P1AB_R3_WINDOWS.zip': '2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3', 'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip': 'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce', 'CJ_L3_P1C_R2_WINDOWS.zip': 'dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841', 'CJ_L3_P1D_R1_ISOLATED_EVIDENCE.zip': 'c25295251e41dfebbf942d761dd098767cbbef509fc6890d77276f68064ff2e2', 'CJ_L3_P1D_R1_WINDOWS.zip': 'c2c37b48c95cef8be3ae2ff87f399c40355606e8e5ce0d353c4a7d899b1e7f97', 'P1E_README.md': '4c17f25436da32c5f521feca045c2f7d272a1e9654ad38d2fb234872b25c5895', 'P1E_SOURCE_SHA256.txt': '077e653d8b9a67fc3bab2d3c1db13a282f9f87d3224f2dd1fdcb25e7379a03b4', 'README.md': 'e4b07d0f6c3ce855ea0cd0f34596fa9d017bef87e8c5ceb29bd2a3c9724d40d4', 'SOURCE_SHA256.txt': 'ad0c5477bd962e5912e10b6e339b8aa30212fcca892f5f1d20a9daf7954ce2fb', 'endpoint_compare.py': '385e5cd053bb7d6a2977d8a5524261d40aec7db2829cdd31bf41d32816d20fad', 'fault_evidence.py': 'd8084d1859aee153ad382a570e20786d5e03ec2a90564855fe3d016d99bbb16c', 'projection.py': '05736c39b3e86b3464ed21479eeca66362babd1b8cdecc14575ba783d2aaf2c9', 'run_p1d.py': '385f2aba03dcafd7172f42fced17956017556b272be8d47846ee5d6823b88e7b', 'run_p1e.py': '9dde9d6fc78997af91224ae0c0cc9e5ec40fb22aa8e57ea651ed0c71487413ad', 'sync_pr23.py': '995477f62092ece98f6f4d5770b6a8674b461c7a045fc5ebd9bc27f078e8ad8c', 'sync_pr24.py': 'fe3c24d29359cc151e5158056e235c4a5c40b67f4bbad00dc8a8133d086d357e', 'test_endpoint_compare.py': 'd1f17ea07caee2d4f8966f6bff6a9c552e2f330dd08ec75d584fccc3a3dc36c6', 'test_fault_evidence.py': '5c7fa162253ef507aa6a6c7f37836bd1953f0453e71a893f08eea9355b1a7f3e', 'test_projection.py': 'd9d279290c2f305879adee04033a62f394314f7778a3df86f2b7626c0c0ca3e2', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46'}
E_R1_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1E_R1/"
D_PACKAGE_PINS = {'endpoint_compare.py': '385e5cd053bb7d6a2977d8a5524261d40aec7db2829cdd31bf41d32816d20fad', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'README.md': 'e4b07d0f6c3ce855ea0cd0f34596fa9d017bef87e8c5ceb29bd2a3c9724d40d4', 'sync_pr23.py': '995477f62092ece98f6f4d5770b6a8674b461c7a045fc5ebd9bc27f078e8ad8c', 'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip': 'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce', 'SOURCE_SHA256.txt': 'ad0c5477bd962e5912e10b6e339b8aa30212fcca892f5f1d20a9daf7954ce2fb', 'test_endpoint_compare.py': 'd1f17ea07caee2d4f8966f6bff6a9c552e2f330dd08ec75d584fccc3a3dc36c6', 'run_p1d.py': '385f2aba03dcafd7172f42fced17956017556b272be8d47846ee5d6823b88e7b', 'CJ_L3_P1AB_R3_WINDOWS.zip': '2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3', 'projection.py': '05736c39b3e86b3464ed21479eeca66362babd1b8cdecc14575ba783d2aaf2c9', 'test_projection.py': 'd9d279290c2f305879adee04033a62f394314f7778a3df86f2b7626c0c0ca3e2', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46', 'CJ_L3_P1C_R2_WINDOWS.zip': 'dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841'}
D_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1D_R1/"
OLD_PACKAGE_PINS = {'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip': '1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3', 'README.md': '985eece3b369134270d8004b1b3cdee9c0dae7f68e515e0064590dd1144f32ab', 'SOURCE_SHA256.txt': 'fdb79aebef3e667b66aa7f612c4602d9938fb463ac92a880863c4705f3caa518', 'run_p1ab.py': 'c8e2e9b859ab7ef407cdc65d87ae508693c5f8ea5de8357f98a3a12d47e5875f', 'sync_pr19.py': 'e019475b7ca47ef25b3a90c5158688bf46070ca8aff064816a266be315c45b44', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46'}
OLD_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1AB_R2/"
R3_PACKAGE_PINS = {'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip': '1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3', 'CJ_L3_P1AB_R2_WINDOWS.zip': '3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05', 'README.md': '1802370bf19cc925f33dc78929b2fa504efe19a91e6ca5475cabc18c6ab09342', 'SOURCE_SHA256.txt': '68a7bc6277fb3d1edb2c533d7fe3adb6bf99e8e5ab0296236c2cf586ddfa0efb', 'run_p1ab.py': '4bf9bcc18b6bae28de1b60fd031bc0b9621297845ef4eb0413924a5eb741ae8f', 'sync_pr20.py': 'e524bb9ea5f95c539414e4c8a6537e4c8ad2afe490074cec5be380d9d086faac', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46'}
R3_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1AB_R3/"
C_PACKAGE_PINS = {'CJ_L3_P1AB_R3_WINDOWS.zip': '2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3', 'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip': 'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce', 'README.md': 'f29f1f652ab0f4a85b05d9196f8603c257dc48a8d36a8cd45ef9ecaa4b1a9b85', 'SOURCE_SHA256.txt': 'f2b1baa21da55ed09b62d3f3b619dd3794963d18ac54b2af503e0ac9349f04f1', 'projection.py': '05736c39b3e86b3464ed21479eeca66362babd1b8cdecc14575ba783d2aaf2c9', 'run_p1c.py': 'd52477d6a6818eaf8a8ff55712dadc11dbe2ebd94cd485327419096aea9e601a', 'sync_pr22.py': '2dda506305730f4355ae10899290ab6dc419ece13d4b3b5478a8a6e25da17a0f', 'test_projection.py': 'd9d279290c2f305879adee04033a62f394314f7778a3df86f2b7626c0c0ca3e2', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46'}
C_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1C_R2/"
E_R2_PACKAGE_PINS = {'CJ_L3_P1AB_R3_WINDOWS.zip': '2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3', 'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip': 'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce', 'CJ_L3_P1C_R2_WINDOWS.zip': 'dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841', 'CJ_L3_P1D_R1_ISOLATED_EVIDENCE.zip': 'c25295251e41dfebbf942d761dd098767cbbef509fc6890d77276f68064ff2e2', 'CJ_L3_P1D_R1_WINDOWS.zip': 'c2c37b48c95cef8be3ae2ff87f399c40355606e8e5ce0d353c4a7d899b1e7f97', 'CJ_L3_P1E_R1_ISOLATED_EVIDENCE.zip': 'e147ae5df4fe0d793952ba4411dff716b236093479e798db3e6b5ba588b5c3b5', 'CJ_L3_P1E_R1_WINDOWS.zip': 'eaebc54c7f8b481815bff788460f268a744d2623692ac65a91cea91ebc7aab23', 'P1E_R2_README.md': '4f8506fbe30d037ef99307180061a3544bf367c370d13077897f5d6f55ced24e', 'P1E_R2_SOURCE_SHA256.txt': '35bc33dd624a15691cc5a68c7054e3deb01224b9dac6e3fc2a570f3856790b2a', 'P1E_README.md': '4c17f25436da32c5f521feca045c2f7d272a1e9654ad38d2fb234872b25c5895', 'P1E_SOURCE_SHA256.txt': '077e653d8b9a67fc3bab2d3c1db13a282f9f87d3224f2dd1fdcb25e7379a03b4', 'README.md': 'e4b07d0f6c3ce855ea0cd0f34596fa9d017bef87e8c5ceb29bd2a3c9724d40d4', 'REGISTRY_CONTRACT_41.json': '705c32ea7cabbe4be8a77a994837fcea2f0525a7213797ac1852bade3d518584', 'SOURCE_SHA256.txt': 'ad0c5477bd962e5912e10b6e339b8aa30212fcca892f5f1d20a9daf7954ce2fb', 'endpoint_compare.py': '385e5cd053bb7d6a2977d8a5524261d40aec7db2829cdd31bf41d32816d20fad', 'fault_evidence.py': 'd8084d1859aee153ad382a570e20786d5e03ec2a90564855fe3d016d99bbb16c', 'projection.py': '05736c39b3e86b3464ed21479eeca66362babd1b8cdecc14575ba783d2aaf2c9', 'run_p1d.py': '385f2aba03dcafd7172f42fced17956017556b272be8d47846ee5d6823b88e7b', 'run_p1e.py': '9dde9d6fc78997af91224ae0c0cc9e5ec40fb22aa8e57ea651ed0c71487413ad', 'run_p1e_r2.py': 'bba93c4f559ada97246058cb53965db8bd243aad572fc48abee088f91f21ddea', 'sync_pr23.py': '995477f62092ece98f6f4d5770b6a8674b461c7a045fc5ebd9bc27f078e8ad8c', 'sync_pr24.py': 'fe3c24d29359cc151e5158056e235c4a5c40b67f4bbad00dc8a8133d086d357e', 'sync_pr25.py': 'd4f24b977e9be34eee309fcba1e580591918a2b2c623f79056891ba7290739b7', 'test_endpoint_compare.py': 'd1f17ea07caee2d4f8966f6bff6a9c552e2f330dd08ec75d584fccc3a3dc36c6', 'test_fault_evidence.py': '5c7fa162253ef507aa6a6c7f37836bd1953f0453e71a893f08eea9355b1a7f3e', 'test_projection.py': 'd9d279290c2f305879adee04033a62f394314f7778a3df86f2b7626c0c0ca3e2', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46'}
E_R2_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1E_R2/"
class Blocked(Exception): pass
class ContractBlocked(Blocked):
    def __init__(self,code,key,field):
        super().__init__(code);self.key=key;self.field=field
def contract_need(ok,code,key,field):
    if not ok:raise ContractBlocked(code,key,field)
def need(ok,code):
    if not ok: raise Blocked(code)
def sha(b): return hashlib.sha256(b).hexdigest()
def no_links(p):
    for q in (p,*p.parents):
        if q.exists() or q.is_symlink():
            s=q.lstat(); need(not q.is_symlink() and not (getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)),'REPARSE_PATH')
def path_at(root,rel):
    p=Path(rel);need(not p.is_absolute() and not p.drive and '..' not in p.parts,'UNSAFE_RELATIVE_PATH');q=root/p;no_links(q);return q
def pairs(items):
    d={}
    for k,v in items: need(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
    return d
def read_json(raw):
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(Blocked('NONFINITE_JSON')))
def check_pin(raw,pin): return sha(raw)==pin
def changed_paths(raw):
    rows=raw.decode('utf-8').split('\0'); need(rows[-1]=='','DIFF_FORMAT');rows=rows[:-1]
    need(len(rows)==len(set(rows))==3 and set(rows)==CHANGED,'UNEXPECTED_CHANGED_PATHS');return rows
def validate_contract(registry, contract=CONTRACT):
    need(type(registry) is dict and type(registry.get('records')) is dict,'REGISTRY_RECORDS_TYPE')
    need(len(contract)==51 and len({row[0] for row in contract})==51 and len({row[2] for row in contract})==51,'CONTRACT_SET')
    need({g:sum(r[5]==g for r in contract) for g in ('source_pins','prior_evidence','failed_evidence','r3_evidence','c_evidence','d_evidence','e_failed_evidence','e_r2_evidence')}=={'source_pins':11,'prior_evidence':5,'failed_evidence':3,'r3_evidence':5,'c_evidence':6,'d_evidence':7,'e_failed_evidence':4,'e_r2_evidence':10},'CONTRACT_GROUPS')
    result=[]
    for key,typ,obj,digest,status,group in contract:
        record=registry['records'].get(key)
        contract_need(type(record) is dict,'REGISTRY_KEY_MISSING',key,'key')
        contract_need(type(record.get('type')) is str and record['type']==typ,'REGISTRY_TYPE_MISMATCH',key,'type')
        contract_need(type(record.get('object')) is str and record['object']==obj,'REGISTRY_OBJECT_MISMATCH',key,'object')
        contract_need(type(record.get('value')) is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest) and record['value']==digest,'REGISTRY_HASH_MISMATCH',key,'value')
        contract_need(record.get('status')==status,'REGISTRY_STATUS_MISMATCH',key,'status')
        need(obj.startswith('Testing/') and all(part not in ('','.','..') for part in obj.split('/')) and '\\' not in obj and ':' not in obj,'REGISTRY_OBJECT_UNSAFE')
        result.append({'key':key,'type':typ,'object':obj,'sha256':digest,'registry_status':status,'group':group,'status':'PASS'})
    return result

def fixture():
    # Independent canonical projection is saved as a separate file and pinned to
    # digest independently computed from exact merged GitHub registry.
    p=Path(__file__).absolute().parent/'REGISTRY_CONTRACT_51.json';no_links(p)
    need(p.is_file(),'CANONICAL_FIXTURE_MISSING');raw=p.read_bytes();need(sha(raw)==CANONICAL_DIGEST,'CANONICAL_FIXTURE_HASH')
    rows=read_json(raw);need(len(rows)==51,'CANONICAL_FIXTURE_COUNT')
    return {'records':{k:{'type':t,'object':o,'value':h,'status':st} for k,t,o,h,st in rows}}

def verify_canonical(registry):
    rows=[[k,registry['records'][k]['type'],registry['records'][k]['object'],registry['records'][k]['value'],registry['records'][k]['status']] for k,_,_,_,_,_ in CONTRACT]
    need(sha(json.dumps(rows,ensure_ascii=True,separators=(',',':')).encode())==CANONICAL_DIGEST,'CANONICAL_REGISTRY_DIGEST')

def self_test():
    checks=[]
    def ok(label,fn): fn();checks.append(label)
    def reject(fn,code):
        try: fn()
        except Blocked as e: need(str(e)==code,'WRONG_ERROR')
        else: raise AssertionError('expected rejection')
    ok('exact_hash',lambda:need(check_pin(b'abc',sha(b'abc')),'hash'))
    ok('changed_hash',lambda:need(not check_pin(b'abd',sha(b'abc')),'hash'))
    ok('duplicate_json',lambda:reject(lambda:read_json(b'{"a":1,"a":2}'),'DUPLICATE_JSON_KEY'))
    ok('nonfinite_json',lambda:reject(lambda:read_json(b'{"a":NaN}'),'NONFINITE_JSON'))
    ok('exact_diff',lambda:changed_paths(('\0'.join(sorted(CHANGED))+'\0').encode()))
    ok('extra_diff',lambda:reject(lambda:changed_paths(b'other\0'),'UNEXPECTED_CHANGED_PATHS'))
    ok('traversal',lambda:reject(lambda:path_at(Path('.'),'../bad'),'UNSAFE_RELATIVE_PATH'))
    ok('pin_counts',lambda:need(len(PINS)==10 and len(CONTRACT)==51 and len(OLD_PACKAGE_PINS)==7,'PIN_COUNT'))
    ok('exact_registry_contract',lambda:need(len(validate_contract(fixture()))==51,'CONTRACT_COUNT'))
    def corrupt(field,value,code,key=CONTRACT[15][0]):
        f=fixture();f['records'][key][field]=value;reject(lambda:validate_contract(f),code)
    ok('original_wrong_p0_path',lambda:corrupt('object',CONTRACT[15][2].replace('SYNC_R1_','SYNC_R2_'),'REGISTRY_OBJECT_MISMATCH'))
    ok('same_hash_wrong_object',lambda:corrupt('object','Testing/Runs/other/RESULTS.json','REGISTRY_OBJECT_MISMATCH'))
    ok('wrong_type',lambda:corrupt('type','FILE_SHA256','REGISTRY_TYPE_MISMATCH'))
    ok('wrong_hash',lambda:corrupt('value','0'*64,'REGISTRY_HASH_MISMATCH'))
    ok('missing_hash',lambda:corrupt('value',None,'REGISTRY_HASH_MISMATCH'))
    ok('wrong_status',lambda:corrupt('status','OBSERVED_UNAPPROVED','REGISTRY_STATUS_MISMATCH'))
    def missing():
        f=fixture();del f['records'][CONTRACT[15][0]];reject(lambda:validate_contract(f),'REGISTRY_KEY_MISSING')
    ok('missing_key',missing)
    ok('duplicate_contract_key',lambda:reject(lambda:validate_contract(fixture(),CONTRACT[:-1]+(CONTRACT[0],)),'CONTRACT_SET'))
    ok('extra_contract',lambda:reject(lambda:validate_contract(fixture(),CONTRACT+(CONTRACT[0],)),'CONTRACT_SET'))
    ok('blocked_failure_evidence_status',lambda:corrupt('status','REFERENCE_CURRENT_RECHECK_REQUIRED','REGISTRY_STATUS_MISMATCH',CONTRACT[16][0]))
    def old_static_typo():
        rows=list(CONTRACT);r=list(rows[15]);r[2]=r[2].replace('SYNC_R1_','SYNC_R2_');rows[15]=tuple(r);reject(lambda:validate_contract(fixture(),tuple(rows)),'REGISTRY_OBJECT_MISMATCH')
    ok('old_static_typo_vs_correct_registry',old_static_typo)
    ok('r3_report_wrong_path',lambda:corrupt('object','Testing/Runs/incorrect/RESULTS.json','REGISTRY_OBJECT_MISMATCH',CONTRACT[19][0]))
    ok('r3_report_wrong_hash',lambda:corrupt('value','0'*64,'REGISTRY_HASH_MISMATCH',CONTRACT[19][0]))
    ok('r3_package_count',lambda:need(len(R3_PACKAGE_PINS)==8,'PIN_COUNT'))
    ok('c_report_wrong_path',lambda:corrupt('object','Testing/Runs/incorrect/RESULTS.json','REGISTRY_OBJECT_MISMATCH',CONTRACT[24][0]))
    ok('c_report_wrong_hash',lambda:corrupt('value','0'*64,'REGISTRY_HASH_MISMATCH',CONTRACT[24][0]))
    ok('c_package_exact_set',lambda:need(set(C_PACKAGE_PINS)=={'run_p1c.py', 'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip', 'SOURCE_SHA256.txt', 'README.md', 'test_transport.py', 'transport.py', 'projection.py', 'sync_pr22.py', 'CJ_L3_P1AB_R3_WINDOWS.zip', 'test_projection.py'},'PIN_SET'))
    ok('c_evidence_group_count',lambda:need(sum(r[5]=='c_evidence' for r in CONTRACT)==6,'CONTRACT_GROUPS'))
    ok('d_package_count',lambda:need(len(D_PACKAGE_PINS)==13,'PIN_COUNT'))
    ok('d_evidence_group_count',lambda:need(sum(r[5]=='d_evidence' for r in CONTRACT)==7,'CONTRACT_GROUPS'))
    ok('d_report_wrong_path',lambda:corrupt('object','Testing/Runs/incorrect/RESULTS.json','REGISTRY_OBJECT_MISMATCH',CONTRACT[30][0]))
    ok('d_report_wrong_hash',lambda:corrupt('value','0'*64,'REGISTRY_HASH_MISMATCH',CONTRACT[30][0]))
    ok('independent_registry_digest',lambda:verify_canonical(fixture()))
    ok('correct_D_historical_object',lambda:need(CONTRACT[31][2]=='Testing/Runs/CJ_V11_L3_P1D_PR23_SYNC_R1_20261203_224457_91ba421b/RESULTS.json','CORRECT_D_PATH'))
    def reproduce_r1():
        rows=list(CONTRACT);r=list(rows[31]);r[2]='Testing/Runs/CJ_V11_L3_P1E_PR24_SYNC_R1_20261203_224457_91ba421b/RESULTS.json';rows[31]=tuple(r)
        try:validate_contract(fixture(),tuple(rows))
        except ContractBlocked as e:need(str(e)=='REGISTRY_OBJECT_MISMATCH' and e.key==CONTRACT[31][0] and e.field=='object','R1_DIAGNOSTIC')
        else:raise AssertionError('R1 did not block')
    ok('actual_R1_wrong_object_and_diagnostic',reproduce_r1)
    ok('four_R1_failure_refs',lambda:need(sum(r[5]=='e_failed_evidence' for r in CONTRACT)==4,'E_FAILURE_GROUP'))
    ok('R1_package_pin_count',lambda:need(len(E_R1_PACKAGE_PINS)==21,'E_R1_PIN_COUNT'))
    ok('R2_evidence_count',lambda:need(sum(r[5]=='e_r2_evidence' for r in CONTRACT)==10,'E_R2_EVIDENCE_COUNT'))
    ok('R2_package_exact_count',lambda:need(len(E_R2_PACKAGE_PINS)==28,'E_R2_PACKAGE_COUNT'))
    ok('R2_old_child_path_preserved',lambda:need(CONTRACT[42][2]=='Testing/Runs/CJ_V11_L3_P1E_PR25_SYNC_R2_20261204_090710_eb9aaeb0/RESULTS.json','R2_PATH'))
    ok('R2_wrong_object',lambda:corrupt('object','Testing/Runs/wrong/RESULTS.json','REGISTRY_OBJECT_MISMATCH',CONTRACT[42][0]))
    print(json.dumps({'synthetic_checks' :checks,'passed':len(checks),'scope':'SYNC_LAUNCHER_ONLY_NO_GIT_OR_RUNTIME'},indent=2))
def verify_owner_recovery(root):
    p=path_at(root,OWNER_RUN+'/RESULTS.json');need(p.is_file(),'OWNER_REPORT_MISSING')
    raw=p.read_bytes();need(sha(raw)==OWNER_REPORT_SHA,'OWNER_REPORT_DRIFT');r=read_json(raw)
    need(r['status']=='CHECKPOINT_RECOVERY_PASS_SCOPED_REVIEW_REQUIRED' and r['checkpoint_commit']==OWNER_CHECKPOINT and r['checkpoint_branch']==OWNER_BRANCH and len(r['git_steps'])==277 and all(x['exit']==0 for x in r['git_steps']),'OWNER_REPORT_SCOPE')
    rows=r['restored_files'];need(len(rows)==32 and len({x['path'] for x in rows})==32,'OWNER_RESTORED_SET')
    for x in rows:
        f=path_at(root,OWNER_RUN+'/RESTORED_FROM_GITHUB/'+x['path']);need(f.is_file() and f.stat().st_size==x['size'] and sha(f.read_bytes())==x['sha256'] and x['status']=='PASS','OWNER_RESTORED_BYTES')
    return {'report_sha256':sha(raw),'restored_verified':len(rows),'commit':OWNER_CHECKPOINT}

def main():
    need(os.name=='nt','WINDOWS_REQUIRED'); no_links(ROOT);need(ROOT.is_dir(),'ROOT_MISSING')
    script=Path(__file__).absolute();no_links(script);need(script.parent==ROOT/'Testing'/'Scripts'/'CJ_L3_P1F_R2_JOINT_R3','SAVE_SOURCE_IN_TESTING_SCRIPTS')
    raw=script.read_bytes();runid=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
    rd=ROOT/'Testing'/'Runs'/('CJ_V11_L3_P1F_JOINT_R3_SYNC_'+runid);no_links(rd);rd.mkdir(parents=True,exist_ok=False)
    (rd/'SOURCE.py').write_bytes(raw);(rd/'PRIVATE_GIT_OUTPUT').mkdir();(rd/'NO_HOOKS').mkdir()
    result={'run_id':runid,'source_sha256':sha(raw),'python':sys.version.split()[0],'target':TARGET,'checkpoint':CHECKPOINT,'status':'BLOCKED','local_sync':'NOT_VERIFIED','steps':[],'governance':[],'source_pins':[],'prior_evidence':[],'failed_evidence':[],'r2_package_pins':[],'r3_package_pins':[],'r3_evidence':[],'c_evidence':[],'c_package_pins':[],'d_evidence':[],'d_package_pins':[],'e_failed_evidence':[],'e_r1_package_pins':[],'e_r2_evidence':[],'e_r2_package_pins':[],'registry_contract':[],'layer3_p1':'SYNC_GATE_ONLY','runtime':'NOT_EXECUTED','baseline_approved':False,'release':'V1_NO_GO'}
    def git(label,*args):
        # Reject inherited repository redirection/config injections. No prompts, shell or hooks.
        env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')};env.update(GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_REPLACE_OBJECTS='1',GIT_OPTIONAL_LOCKS='0')
        argv=['git','--no-optional-locks','-c','core.hooksPath='+str(rd/'NO_HOOKS'),'-c','submodule.recurse=false','-c','fetch.recurseSubmodules=false','-C',str(ROOT),*args]
        i=len(result['steps'])+1;entry={'step':label,'argv':list(args),'exit':None};result['steps'].append(entry)
        try:
            p=subprocess.run(argv,capture_output=True,timeout=120,env=env)
            out,err=p.stdout,p.stderr;entry['exit']=p.returncode
        except subprocess.TimeoutExpired as e:
            out,err=e.stdout or b'',e.stderr or b'';entry['timeout']=True
        (rd/'PRIVATE_GIT_OUTPUT'/f'{i:03d}.stdout').write_bytes(out);(rd/'PRIVATE_GIT_OUTPUT'/f'{i:03d}.stderr').write_bytes(err)
        entry.update(stdout_sha256=sha(out),stderr_sha256=sha(err));need(entry['exit']==0,label+'_FAILED');return out
    def txt(label,*args): return git(label,*args).decode('utf-8').strip()
    try:
        need(txt('ROOT','rev-parse','--show-toplevel').replace('/','\\').casefold()==str(ROOT).casefold(),'ROOT_MISMATCH')
        need(txt('BRANCH','branch','--show-current')=='main','NOT_MAIN')
        need(txt('ORIGIN','remote','get-url','origin')==ORIGIN,'ORIGIN_MISMATCH')
        need(not git('TRACKED_CLEAN','status','--porcelain','-uno'),'TRACKED_DIRTY')
        for marker in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','BISECT_START','sequencer'):
            p=Path(txt('GIT_STATE','rev-parse','--git-path',marker));p=p if p.is_absolute() else ROOT/p;no_links(p);need(not p.exists(),'GIT_OPERATION_IN_PROGRESS')
        head=txt('HEAD','rev-parse','HEAD');result['head_before']=head;need(head in (OLD,TARGET),'UNEXPECTED_LOCAL_HEAD')
        need(txt('REMOTE','ls-remote','--exit-code','origin','refs/heads/main').split()==[TARGET,'refs/heads/main'],'REMOTE_MOVED_REVIEW_REQUIRED')
        for rel in (script.parent.relative_to(ROOT).as_posix(),rd.relative_to(ROOT).as_posix()): need(not git('EVIDENCE_UNTRACKED','ls-files','--',rel),'EVIDENCE_TRACKED')
        need(txt('OWNER_CHECKPOINT_REF','ls-remote','--exit-code','origin','refs/heads/'+OWNER_BRANCH).split()==[OWNER_CHECKPOINT,'refs/heads/'+OWNER_BRANCH],'OWNER_CHECKPOINT_MOVED')
        result['owner_recovery']=verify_owner_recovery(ROOT)
        if head!=TARGET:
            git('FETCH','fetch','--no-tags','--no-recurse-submodules','origin','refs/heads/main');need(txt('FETCH_HEAD','rev-parse','FETCH_HEAD')==TARGET,'FETCH_HEAD_MOVED')
            git('ANCESTRY','merge-base','--is-ancestor',head,TARGET)
            paths=changed_paths(git('DIFF_PATHS','diff','--name-only','-z',head,TARGET))
            need(not git('ADDED_PATHS','diff','--name-only','--diff-filter=A','-z',head,TARGET),'ADDED_PATHS_BLOCK')
            for rel in paths: need(path_at(ROOT,rel).is_file(),'TRACKED_DESTINATION_MISSING')
            for path,pin in PINS.items():need(txt('PREMERGE_GOVERNANCE_BLOB','rev-parse',TARGET+':'+path)==pin,'PREMERGE_GOVERNANCE_BLOB_MISMATCH')
            git('SYNC','merge','--ff-only','--no-overwrite-ignore','--no-edit',TARGET)
        need(txt('HEAD_AFTER','rev-parse','HEAD')==TARGET,'HEAD_AFTER_MISMATCH');need(not git('TRACKED_CLEAN_AFTER','status','--porcelain','-uno'),'TRACKED_DIRTY_AFTER')
        need(txt('REMOTE_AFTER','ls-remote','--exit-code','origin','refs/heads/main').split()==[TARGET,'refs/heads/main'],'REMOTE_MOVED_REVIEW_REQUIRED')
        for path,pin in PINS.items():
            need(path_at(ROOT,path).is_file(),'GOVERNANCE_MISSING')
            need(txt('GOVERNANCE_BLOB','rev-parse',TARGET+':'+path)==pin,'GOVERNANCE_BLOB_MISMATCH')
            need(txt('GOVERNANCE_WORKTREE','hash-object','--path='+path,path)==pin,'GOVERNANCE_WORKTREE_MISMATCH')
            result['governance'].append({'path':path,'blob':pin,'status':'PASS'})
        result['local_sync']='PASS_SCOPED'
        registry=read_json(path_at(ROOT,'docs/BASELINE_REGISTRY.json').read_bytes());need(registry.get('registry_id')=='CJ-BASELINE-001' and registry['version']=='1.78' and len(registry['records'])==560,'REGISTRY_VERSION_COUNT')
        need(registry['docker_collector_v1_1']['d5c_8field_r1']['resolved_semantics']==0,'HISTORICAL_SEMANTIC_DRIFT')
        need(registry['docker_collector_v1_1']['operational_baseline_approved'] is False,'BASELINE_PROMOTION')
        need(registry['docker_collector_v1_1']['l3_p0']['old_source_sha256_matched']==11 and registry['docker_collector_v1_1']['l3_p0']['historical_semantics_resolved']==0,'P0_EVIDENCE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p0']['baseline_approved'] is False and registry['docker_collector_v1_1']['l3_p0']['release']=='V1_NO_GO','P0_GATE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1ab_r1']['failures']==1 and registry['docker_collector_v1_1']['l3_p1ab_r1']['passed']==69,'R1_FAILURE_EVIDENCE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1ab_r1']['baseline_approved'] is False,'R1_BASELINE_PROMOTION')
        need(registry['docker_collector_v1_1']['l3_p1ab_r3']['windows']['passed']==88 and registry['docker_collector_v1_1']['l3_p1ab_r3']['windows']['helper_passed']==20 and registry['docker_collector_v1_1']['l3_p1ab_r3']['windows']['baseline_approved'] is False,'R3_ACCEPTANCE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1c_r1']['manifest_generated'] is False and registry['docker_collector_v1_1']['l3_p1c_r1']['tests_executed']==0,'C_R1_FAILURE_DRIFT')
        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1C_R1_FAILED_ARCHIVE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip','value':'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce','status':'HISTORICAL_REFERENCE'}.items()),'C_R1_ARCHIVE_REGISTRY_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1c_r2']['windows']['total_windows_tests']==200 and registry['docker_collector_v1_1']['l3_p1c_r2']['windows']['baseline_approved'] is False,'C_ACCEPTANCE_DRIFT')
        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_PACKAGE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1C_R2_WINDOWS.zip','value':'dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841','status':'REFERENCE_CURRENT_RECHECK_REQUIRED'}.items()),'C_R2_ARCHIVE_REGISTRY_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1d_r1']['windows']['total_windows_tests']==269 and registry['docker_collector_v1_1']['l3_p1d_r1']['windows']['baseline_approved'] is False,'D_ACCEPTANCE_DRIFT')
        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_PACKAGE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1D_R1_WINDOWS.zip','value':'c2c37b48c95cef8be3ae2ff87f399c40355606e8e5ce0d353c4a7d899b1e7f97','status':'REFERENCE_CURRENT_RECHECK_REQUIRED'}.items()),'D_ARCHIVE_REGISTRY_DRIFT')
        # Verify all reference metadata before any dependent file read. No fallback or path search.
        result['registry_contract']=validate_contract(registry)
        verify_canonical(registry)
        need(registry['docker_collector_v1_1']['l3_p1e_r1']['windows_blocked']['child_error']=='REGISTRY_OBJECT_MISMATCH' and registry['docker_collector_v1_1']['l3_p1e_r1']['windows_blocked']['tests_executed']==0,'R1_FAILURE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1f_r1']['build_exit']==1 and registry['docker_collector_v1_1']['l3_p1f_r1']['tests_executed']==0,'F_R1_FAILURE_DRIFT')
        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1F_R1_FAILED_ARCHIVE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip','value':'8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8','status':'HISTORICAL_REFERENCE'}.items()),'F_R1_ARCHIVE_REGISTRY_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1e_r2']['windows']['total_windows_tests']==324 and registry['docker_collector_v1_1']['l3_p1e_r2']['windows']['baseline_approved'] is False,'E_R2_ACCEPTANCE_DRIFT')
        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_PACKAGE'].get(k)==v for k,v in {'type': 'ARCHIVE_SHA256', 'object': 'CJ_L3_P1E_R2_WINDOWS.zip', 'value': '3fba34a86e0ec7e1d429e3d87ce60b0df7223eb2f56f2a34f829d441f0eb3ade', 'status': 'REFERENCE_CURRENT_RECHECK_REQUIRED'}.items()),'E_R2_ARCHIVE_REGISTRY_DRIFT')
        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_ISOLATED_EVIDENCE'].get(k)==v for k,v in {'type': 'ARCHIVE_SHA256', 'object': 'CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip', 'value': '6335746cd87d543b95cd5027431ff52ab28adfc3125c06efa3fa8fd2674de49e', 'status': 'REFERENCE_CURRENT_RECHECK_REQUIRED'}.items()),'E_R2_ARCHIVE_REGISTRY_DRIFT')
        for item in result['registry_contract']:
            rel,pin,group=item['object'],item['sha256'],item['group']
            p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result[group].append({'key':item['key'],'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in OLD_PACKAGE_PINS.items():
            rel=OLD_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['r2_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in R3_PACKAGE_PINS.items():
            rel=R3_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['r3_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in C_PACKAGE_PINS.items():
            rel=C_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['c_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in D_PACKAGE_PINS.items():
            rel=D_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['d_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in E_R1_PACKAGE_PINS.items():
            rel=E_R1_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['e_r1_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in E_R2_PACKAGE_PINS.items():
            rel=E_R2_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['e_r2_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        need(all(x['status']=='PASS' for group in ('source_pins','prior_evidence','failed_evidence','r3_evidence','r2_package_pins','r3_package_pins','c_evidence','c_package_pins','d_evidence','d_package_pins','e_failed_evidence','e_r1_package_pins','e_r2_evidence','e_r2_package_pins') for x in result[group]),'LOCAL_PIN_REVIEW_REQUIRED')
        need(sha(script.read_bytes())==sha(raw),'LAUNCHER_CHANGED');need(sha((rd/'SOURCE.py').read_bytes())==sha(raw),'SOURCE_COPY_CHANGED')
        need(txt('OWNER_CHECKPOINT_REF_AFTER','ls-remote','--exit-code','origin','refs/heads/'+OWNER_BRANCH).split()==[OWNER_CHECKPOINT,'refs/heads/'+OWNER_BRANCH],'OWNER_CHECKPOINT_MOVED')
        need(verify_owner_recovery(ROOT)==result['owner_recovery'],'OWNER_RECOVERY_CHANGED')
        result['status']='JOINT_R3_LOCAL_SYNC_PASS_SCOPED'
    except ContractBlocked as e: result.update(error=str(e),failed_registry_key=e.key,failed_registry_field=e.field)
    except Blocked as e: result['error']=str(e)
    except Exception as e: result['error']='UNEXPECTED_'+type(e).__name__
    finally:
        data=(json.dumps(result,indent=2,ensure_ascii=True)+'\n').encode();(rd/'RESULTS.json').write_bytes(data);(rd/'RESULTS.sha256').write_text(sha(data)+'\n',encoding='ascii');print('RESULTS_SHA256='+sha(data));print(data.decode(),end='');print('RESULTS_PATH='+str(rd/'RESULTS.json'))
    return 0 if result['status']=='JOINT_R3_LOCAL_SYNC_PASS_SCOPED' else 1
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:self_test()
    elif len(sys.argv)==1:
        try:sys.exit(main())
        except Blocked as e:print('BLOCKED='+str(e));sys.exit(1)
    else:sys.exit('Unsupported arguments')
