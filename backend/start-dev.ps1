
# CoupleJudge - FastAPI Local Development Launcher
# 自动加载微信登录和数据库配置
# 不输出 AppSecret 或数据库连接地址

# P1C-1 ORIGINAL ENTRYPOINT: deny before config, DB, filesystem, or Uvicorn.
# No bypass exists until independent OS-maintenance authorization is approved.
$ErrorActionPreference = "Stop"
throw "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR: dev_reload_startup"

# 自动进入 backend 文件夹
Set-Location -LiteralPath $PSScriptRoot

$envFile = Join-Path $PSScriptRoot ".env"
$python = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"

# 检查配置文件
if (-not (Test-Path -LiteralPath $envFile -PathType Leaf)) {
    throw "未找到 backend/.env，请先创建配置文件。"
}

# 检查 Python 虚拟环境
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "未找到 Python 虚拟环境。"
}

# 需要加载的环境变量
$required = @(
    "COUPLEJUDGE_WECHAT_APP_ID",
    "COUPLEJUDGE_WECHAT_APP_SECRET",
    "COUPLEJUDGE_DATABASE_URL"
)

# 从 .env 读取配置
$config = @{}

foreach ($line in (Get-Content -LiteralPath $envFile -Encoding UTF8)) {
    $cleanLine = $line.TrimStart([char]0xFEFF)

    if ($cleanLine -match '^\s*(COUPLEJUDGE_WECHAT_APP_ID|COUPLEJUDGE_WECHAT_APP_SECRET|COUPLEJUDGE_DATABASE_URL)\s*=(.*)$') {
        $config[$Matches[1]] = $Matches[2].Trim()
    }
}

# 检查配置是否完整
foreach ($key in $required) {
    if (
        -not $config.ContainsKey($key) -or
        [string]::IsNullOrWhiteSpace($config[$key])
    ) {
        throw "环境变量缺失：$key"
    }
}

# 设置微信登录环境变量
$env:COUPLEJUDGE_WECHAT_APP_ID = $config["COUPLEJUDGE_WECHAT_APP_ID"]
$env:COUPLEJUDGE_WECHAT_APP_SECRET = $config["COUPLEJUDGE_WECHAT_APP_SECRET"]

# 设置数据库连接环境变量
$env:COUPLEJUDGE_DATABASE_URL = $config["COUPLEJUDGE_DATABASE_URL"]

Write-Host "CoupleJudge 微信与数据库配置已加载。"
Write-Host "出于安全考虑，不显示 AppSecret 或数据库地址。"
Write-Host "正在启动 FastAPI..."

# 启动 FastAPI
& $python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
