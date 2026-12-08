<#
.SYNOPSIS
    pre-push 兜底闸门：沙盒 lint + 锚点可核对性，两道全 PASS 才允许推送。
.DESCRIPTION
    由 .git/hooks/pre-push（bash wrapper）委托调用，也可独立运行做手动验证：
        pwsh -NoProfile -File scripts\pre-push-gates.ps1
    只做 git push 前的最小安全网，不替代完整的提交前检查清单。
.NOTES
    退出码：0 = 全绿，允许推送；1 = 任一闸门 FAIL，阻止推送。
#>

[CmdletBinding()]
param(
    [string]$RepoRoot = ''
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'

function Log { param([string]$m) [Console]::Error.WriteLine("[pre-push] $m") }

# ---- 定位仓库根 ----
if (-not $RepoRoot) {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
}
$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot).TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $RepoRoot)) {
    Log "FAIL: 仓库根不存在 $RepoRoot"
    exit 1
}

# ---- 版本闸（子脚本依赖 pwsh 7 语法）----
if ($PSVersionTable.PSVersion.Major -lt 7) {
    Log "FAIL: 需要 pwsh 7+（当前 $($PSVersionTable.PSVersion)）"
    exit 1
}

Log "仓库根 = $RepoRoot"

# ---- 辅助：跑一个闸门脚本，按退出码 + JSON ok 字段双重判定 ----
function Invoke-Gate {
    param(
        [string]$Name,
        [string]$ScriptRelPath
    )
    $abs = Join-Path $RepoRoot $ScriptRelPath
    if (-not (Test-Path -LiteralPath $abs)) {
        return [pscustomobject]@{ Name = $Name; Passed = $false; Detail = "脚本不存在: $ScriptRelPath" }
    }

    # 不能一律 `2>` 丢弃：闸门自己会先报「环境不满足」还是「资产失实」，丢了 stderr
    # 就只剩一个 `verdict=fail`，推现场查不到是谁的哪条锚（尤其本闸判的是工作树）。
    $errFile = Join-Path ([IO.Path]::GetTempPath()) ("gate-" + [guid]::NewGuid().ToString('N') + ".err")
    $output = & pwsh -NoProfile -File $abs 2>$errFile | Out-String
    $rc = $LASTEXITCODE
    $errText = ''
    if (Test-Path -LiteralPath $errFile) {
        $errText = Get-Content -LiteralPath $errFile -Raw -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $errFile -Force -ErrorAction SilentlyContinue
    }

    # 解析 stdout JSON 提取 ok / verdict / counts
    $okField = $null
    $detail = "exit=$rc"
    $json = $null
    try {
        $json = $output | ConvertFrom-Json
        $okField = $json.ok
        if ($json.verdict) {
            $detail = "verdict=$($json.verdict)"
            if ($null -ne $json.fail_lines) { $detail += " fail=$($json.fail_lines)" }
        } elseif ($json.counts) {
            $detail = "fail=$($json.counts.fail)"
        }
    } catch {
        # 有非零退出码但 JSON 解析不了，仍信任退出码
        if ($rc -eq 0) { $okField = $true }
    }

    # 双重判定：退出码 0 且 ok=true 才算 PASS；JSON 解析失败则仅看退出码
    $passed = ($rc -eq 0)
    if ($null -ne $okField) { $passed = $passed -and $okField }

    # 红了就把被调闸门自己的日志与 FAIL 明细透到调用方，不让人对着一个词猜
    if (-not $passed) {
        foreach ($l in (($errText -split "`r?`n") | Where-Object { $_ })) {
            Log "    | $l"
        }
        if ($json -and $json.PSObject.Properties.Name -contains 'fails') {
            foreach ($f in @($json.fails | Select-Object -First 8)) {
                Log "    | FAIL $($f.bucket)  $($f.file)  $($f.anchor)"
            }
        }
        if ($json -and $json.PSObject.Properties.Name -contains 'error') {
            Log "    | 错误：$($json.error)"
        }
    }

    return [pscustomobject]@{ Name = $Name; Passed = $passed; Detail = $detail }
}

$results = [System.Collections.Generic.List[object]]::new()

# =====================================================================
Log ""
Log "=== 闸门 1/2：沙盒 lint ==="
$gate1 = Invoke-Gate -Name 'sandbox-lint' -ScriptRelPath 'scripts\lint-lab.ps1'
$results.Add($gate1)
$tag = if ($gate1.Passed) { 'PASS' } else { 'FAIL' }
Log "  [$tag] $($gate1.Name) — $($gate1.Detail)"

# =====================================================================
Log ""
Log "=== 闸门 2/2：锚点可核对性 ==="
$gate3 = Invoke-Gate -Name 'anchor-refs' -ScriptRelPath 'scripts\check_anchor_refs.ps1'
$results.Add($gate3)
$tag = if ($gate3.Passed) { 'PASS' } else { 'FAIL' }
Log "  [$tag] $($gate3.Name) — $($gate3.Detail)"

# =====================================================================
Log ""
Log "=== 汇总 ==="
$failed = @($results | Where-Object { -not $_.Passed })

if ($failed.Count -gt 0) {
    Log "!!! $($failed.Count)/$($results.Count) 道闸门 FAIL，推送已阻止。"
    foreach ($f in $failed) {
        Log "    FAIL: $($f.Name) — $($f.Detail)"
    }
    Log "修复后重试，或用 --no-verify 跳过。"
    exit 1
}

Log "$($results.Count)/$($results.Count) 道闸门全绿，允许推送。"
exit 0
