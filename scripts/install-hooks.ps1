<#
.SYNOPSIS
    将仓库内 scripts/hooks/ 下的 git 钩子模板安装到 .git/hooks/。
    默认 dry-run，传 -Apply 才真正复制。

.DESCRIPTION
    检查 scripts/hooks/ 中所有文件，逐一与 .git/hooks/ 下同名文件比较：
      - 若目标不存在：报"需安装"
      - 若目标已存在且内容一致：报"已是最新"
      - 若目标已存在但内容不一致：报"需更新（覆盖）"
    传 -Apply 时执行实际复制。

    输出契约（对齐仓库脚本规范）：
      - 结果 JSON 走 stdout，顶层有 "ok": true/false
      - 过程日志走 stderr
      - 退出码 0 = 成功（含"已是最新无需操作"）；1 = 失败

.PARAMETER Apply
    显式传入时执行实际复制操作；不传为预演（dry-run）。

.PARAMETER RepoRoot
    仓库根路径。默认取本脚本所在目录的上一级。

.EXAMPLE
    pwsh -NoProfile -File scripts\install-hooks.ps1
    pwsh -NoProfile -File scripts\install-hooks.ps1 -Apply
#>

[CmdletBinding()]
param(
    [switch]$Apply,
    [string]$RepoRoot = ''
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'

function Log { param([string]$m) [Console]::Error.WriteLine("[install-hooks] $m") }

function Emit {
    param([bool]$okVal, [string]$errMsg, $payload)
    $obj = [ordered]@{
        ok         = $okVal
        tool       = 'install-hooks'
        mode       = $(if ($Apply) { 'APPLY' } else { 'DRY-RUN' })
        checked_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    }
    if ($errMsg) { $obj['error'] = $errMsg }
    if ($payload) { foreach ($k in $payload.Keys) { $obj[$k] = $payload[$k] } }
    [Console]::Out.WriteLine(($obj | ConvertTo-Json -Depth 6))
    if ($okVal) { exit 0 } else { exit 1 }
}

# ---- 推导仓库根 ----
if (-not $RepoRoot) {
    if ($PSScriptRoot) { $RepoRoot = Split-Path -Parent $PSScriptRoot }
    else { Emit $false '未传 -RepoRoot 且无法从 $PSScriptRoot 推出仓库根' $null }
}
$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot).TrimEnd('\', '/')

$HookTemplateDir = Join-Path $RepoRoot 'scripts\hooks'
$GitHooksDir     = Join-Path $RepoRoot '.git\hooks'

Log "=== git 钩子安装 ==="
Log "仓库根     = $RepoRoot"
Log "模板目录   = $HookTemplateDir"
Log "目标目录   = $GitHooksDir"
Log "模式       = $(if ($Apply) { 'APPLY（实际写入）' } else { 'DRY-RUN（仅报告）' })"

# ---- 前置检查 ----
if (-not (Test-Path -LiteralPath $HookTemplateDir)) {
    Emit $false "模板目录不存在: $HookTemplateDir" $null
}
if (-not (Test-Path -LiteralPath $GitHooksDir)) {
    Emit $false ".git/hooks/ 目录不存在（当前目录可能不是 git 仓库）: $GitHooksDir" $null
}

# ---- 扫描模板 ----
$templates = Get-ChildItem -LiteralPath $HookTemplateDir -File | Sort-Object Name
if ($templates.Count -eq 0) {
    Emit $true '模板目录为空，无需操作' ([ordered]@{ installed = @(); up_to_date = @(); changed = @() })
}

$installed   = [System.Collections.Generic.List[string]]::new()
$upToDate    = [System.Collections.Generic.List[string]]::new()
$changed     = [System.Collections.Generic.List[string]]::new()
$failures    = [System.Collections.Generic.List[string]]::new()

foreach ($tpl in $templates) {
    $targetPath = Join-Path $GitHooksDir $tpl.Name
    Log ""
    Log "--- $($tpl.Name) ---"

    if (Test-Path -LiteralPath $targetPath) {
        # 比较内容（字节级）
        $tplHash  = (Get-FileHash -LiteralPath $tpl.FullName -Algorithm SHA256).Hash
        $tgtHash  = (Get-FileHash -LiteralPath $targetPath -Algorithm SHA256).Hash
        if ($tplHash -eq $tgtHash) {
            Log "  ✅ 已是最新（SHA256 一致）"
            $upToDate.Add($tpl.Name)
            continue
        } else {
            Log "  ⚠️ 内容不一致，需更新"
            $changed.Add($tpl.Name)
        }
    } else {
        Log "  📌 目标不存在，需安装"
        $changed.Add($tpl.Name)
    }

    # 执行复制
    if ($Apply) {
        try {
            Copy-Item -LiteralPath $tpl.FullName -Destination $targetPath -Force
            Log "  ✅ 已复制 → $targetPath"
            $installed.Add($tpl.Name)
        } catch {
            Log "  ❌ 复制失败: $($_.Exception.Message)"
            $failures.Add("$($tpl.Name): $($_.Exception.Message)")
        }
    } else {
        Log "  [dry-run] 跳过写入（传 -Apply 执行）"
        $installed.Add($tpl.Name)  # 记录"待安装"清单
    }
}

# ---- 汇总 ----
Log ""
Log "=== 汇总 ==="
$needAction = $changed.Count
if ($Apply) {
    Log "  已安装/更新: $($installed.Count) 个"
    Log "  已是最新:    $($upToDate.Count) 个"
    if ($failures.Count -gt 0) { Log "  ❌ 失败: $($failures.Count) 个" }
} else {
    Log "  需安装/更新: $needAction 个"
    Log "  已是最新:    $($upToDate.Count) 个"
    if ($needAction -gt 0) { Log "  💡 传 -Apply 执行实际安装" }
}

$overallOk = ($failures.Count -eq 0)
$payload = [ordered]@{
    installed    = $installed.ToArray()
    up_to_date   = $upToDate.ToArray()
    changed      = $changed.ToArray()
    failures     = $failures.ToArray()
    template_dir = $HookTemplateDir
    target_dir   = $GitHooksDir
}

Emit $overallOk $(if (-not $overallOk) { "$($failures.Count) 个钩子安装失败" } else { $null }) $payload
