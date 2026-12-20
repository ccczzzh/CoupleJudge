# PR #176｜限定证据补正

## 身份和范围

- PR [#176](https://github.com/ccczzzh/CoupleJudge/pull/176) 固定候选 `f6851fd6e3a06095d520c0c72ea8ac4697857f99`，Tree `a2dc692eb157f599311fc63d8b6e9ad8336ec166`。
- 固定父提交及 47 个依赖来源均为 PR [#175](https://github.com/ccczzzh/CoupleJudge/pull/175) 的 `fae3452778a3f54b36a9f3aa46dd9bab0b8928ca`，Tree `2550ecc0785336e63756bd455d9ff26913d3046b`。两份新 Python 文件取自固定 #176。不得从浮动分支或当前工作区加载模块。
- 此证据提交独立于 PR，不是 #176 的新 HEAD，不进入 PR 堆栈。只补证据，不改 #165–#176 的实现、测试文件、分支、历史证据或审核状态。
- Git 仓的对象格式为 SHA-1，因此表中 Git Blob ID 为 40 位；另外对实际测试文件列出 64 位内容 SHA-256。47 是既有输入文件数、2 是本增量 Python 文件数，不是测试数量。

## 为什么需要一次复现

原首次失败、原最终 7/7 及 CJ-LL-123 已存档。原临时 checkout 未能在新会话回收，不能为原复测追认一份当时没有存档的模块清单。故重新建立按固定 Git 对象校验的独立目录，只复现 #176 的七个定向用例一次，不重复任何历史回归或 #165–#175 测试，不将两个 7/7 相加。

- [原首次环境准备失败](../HOSTED_SPECIALTY_PREFLIGHT_INITIAL_RESULTS.txt)，未进入功能用例。
- [原最终结果](../HOSTED_SPECIALTY_PREFLIGHT_RESULTS.txt)，未被覆盖。
- [CJ-LL-123 原记录](../../../../../docs/LESSONS_LEARNED.md#cj-ll-123--specialty-preflight-test-started-before-checkout-finished-2026-12-20)，原登记不修改。

## 如何复核

1. 在包含上述两个固定提交及其 Python Blob 对象的本地 Git 仓库中准备素材。只按固定提交取得对象；如是部分克隆，先取得所需对象，再在离线条件运行。无需 checkout、Docker、账号、数据库或 Secret。
2. 以证据目录为工作目录，使用新输出文件路径：

   ```sh
   python3 -I -B run_pr176_evidence.py --repo /path/to/local/git-object-store --manifest PR176_DEPENDENCY_MANIFEST.tsv
   ```

   [原始复现输出](PR176_REPRODUCTION_RESULTS.txt) 开头提供本次实际命令；本次将本地 Git 对象库放在证据工作目录下的 `repo` 子目录。也可直接核对已提交的 [逐文件清单](PR176_DEPENDENCY_MANIFEST.tsv)，无需为审核重跑一次已有效测试。
3. [复现器](run_pr176_evidence.py) 对照固定 Commit、Tree、父链和 Git 对象；读取 47+2 个文件，把新鲜写入的每个文件再次计算 Git Blob ID 和内容 SHA-256。隔离解释器只加载新鲜、已校验的项目文件；返回记录实际加载的项目模块来源，并在测试后对 49 份文件再次比对。
4. 核对记录中的准确命令、Python/Git 版本、清单及复现器 SHA-256、七项原始输出、unittest 和 runner 退出码。该复现属于主开发证据，不是独立审查、CI、运行或发行批准。

真实 Runner、Engine 独占、实际执行、G02 等一律不在本补正范围。保持 PR 为 Draft，等待独立证据限定复审和 Owner 后续决定。
