$ErrorActionPreference = 'Stop'
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$draft = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'refresh_btwn_docs.py'), $utf8)
function Draft-Part([string]$Name) {
    $pattern = '(?ms)^' + [regex]::Escape($Name) + '\s*=\s*' + "'''" + '(.*?)' + "'''"
    $match = [regex]::Match($draft, $pattern)
    if (-not $match.Success) { throw "Missing draft section: $Name" }
    return $match.Groups[1].Value.Replace('\\','\')
}
function Read-Doc([string]$Name) { return [IO.File]::ReadAllText((Join-Path $root $Name), $utf8) }
function Write-Doc([string]$Name, [string]$Text) { [IO.File]::WriteAllText((Join-Path $root $Name), $Text.TrimEnd().Replace("`r`n","`n") + "`n", $utf8) }
function Slice([string]$Text,[string]$Start,[string]$End) {
    $a=$Text.IndexOf($Start); $b=$Text.IndexOf($End)
    if ($a -lt 0 -or $b -le $a) { throw 'Unexpected document structure' }
    return $Text.Substring($a,$b-$a).TrimEnd()
}
$cn=Read-Doc 'README.md'
$en=Read-Doc 'README.en.md'
$cnHead=$cn.Substring(0,$cn.IndexOf('> **开发快照'))
$cn1=(Slice $cn '## 1.' '## 3.').Replace('MySQL 并发、规则误判','多实例并发、规则误判').Replace('MySQL InnoDB / 多实例事务验证','本地 InnoDB 三项竞争已通过；多实例待验收')
$cn4=(Slice $cn '## 4.' '## 6.').Replace('本地 `main` 于 2026-10-29 同步至 `648201f`；文档整理分支为 `docs/refresh-status-20261029`','本次编辑前为 `main` / `f50a6b5`，工作区干净；未重新 fetch').Replace('MySQL 需要重新设计并验证备份与恢复。','本轮临时 MySQL 同实例恢复已通过；生产持久备份和独立实例恢复仍待设计验证。')
$estimate=Draft-Part 'estimate'; $design=Draft-Part 'design'; $today=Draft-Part 'today'; $next=Draft-Part 'next_steps'
Write-Doc 'README.md' ($cnHead+(Draft-Part 'cn_status')+$cn1+"`n`n"+$today+"`n"+$design+"`n"+$cn4+"`n`n"+$estimate+"`n"+(Draft-Part 'release')+"`n"+$next+"`n"+'[待办清单](./TODOLIST.md) · [最新交接与详细验收](./docs/CoupleJudge_DEV_HANDOFF_20261029.md)')
$enHead=$en.Substring(0,$en.IndexOf('> **Development snapshot'))
$en1=(Slice $en '## 1.' '## 3.').Replace('Real MySQL concurrency; rule misclassification','Multi-instance concurrency; rule misclassification').Replace('MySQL/InnoDB and multi-instance transaction validation','Local InnoDB races passed; multi-instance validation remains')
$en4=(Slice $en '## 4.' '## 6.').Replace('local `main` synchronized at `648201f` on 29 October 2026; documentation branch `docs/refresh-status-20261029`','pre-edit branch `main`, HEAD `f50a6b5`; no new fetch')
Write-Doc 'README.en.md' ($enHead+(Draft-Part 'en_status')+$en1+"`n`n"+(Draft-Part 'en_today')+"`n"+$en4)
Write-Doc 'TODOLIST.md' ((Draft-Part 'todo')+$design+"`n"+$estimate+"`n"+$next+"`n"+'[详细交接与证据](./docs/CoupleJudge_DEV_HANDOFF_20261029.md)')
$evidence=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'BTWN_MySQL_Validation_2026-10-29.md'),$utf8)
$evidence=$evidence.Substring(0,$evidence.IndexOf('## 建议后续顺序'))
$scriptLocation='独立脚本位于仓库外：'+[char]96+(Join-Path $PSScriptRoot 'verify-btwn-mysql.ps1')+[char]96+'；未复制到项目。'
$evidence=$evidence.Replace('# BTWN 本地 Docker / MySQL 验证记录','## 详细验证记录（会话证据归档）').Replace('独立脚本：本文件同目录的 `verify-btwn-mysql.ps1`，位于项目仓库外。',$scriptLocation).Replace('原手动测试容器 `btwn-mysql-test` 仍运行','原手动测试容器 `btwn-mysql-test` 最后一次观察时仍运行')
Write-Doc 'docs\CoupleJudge_DEV_HANDOFF_20261029.md' ((Draft-Part 'handoff')+$today+"`n"+$design+"`n"+$estimate+"`n"+$next+"`n"+$evidence+"`n`n## 相关文档`n`n"+'[中文 README](../README.md) · [English README](../README.en.md) · [TODOLIST](../TODOLIST.md) · [历史交接](./CoupleJudge_DEV_HANDOFF_20261028.md)')
$old=Read-Doc 'docs\CoupleJudge_DEV_HANDOFF_20261028.md'
$pointer='> **历史快照提示（2026-10-29）：**本页保留 10 月 28 日当时的事实；其中未提交、未构建、未做 MySQL 实测等状态已被后续工作更新。当前状态与下一步以 [2026-10-29 收尾交接](./CoupleJudge_DEV_HANDOFF_20261029.md) 为准，不执行本页过时的接手步骤。'
Write-Doc 'docs\CoupleJudge_DEV_HANDOFF_20261028.md' ($pointer+"`n`n"+$old)
Write-Output 'Updated 5 Markdown documents.'
