<#
.SYNOPSIS
    锚点可核对性闸门（第 3 道）：扫长期资产 .md 里的 [SDK:...] / [DOC:...] 锚，
    判「读者能不能照着锚点找到唯一文件并翻开那一行」。默认只读，不改任何文件。

.DESCRIPTION
    真逻辑在 scripts\check_anchor_refs.py，本包装只做：pwsh 版本自检、禁写 __pycache__、
    Python 定位、退出码与 JSON 透传（输出契约见 docs\CONVENTIONS.md 第五节）。

    为什么单独立闸（2026-10-02 用户拍板）：2026-09～10 连续三批都用会话内临时脚本查锚点，
    每批重做一次；且旧体检器与生产端共用同一个 `split("\n")` 数法，把 `00splines.rpy:5-128`
    （文件真 127 行）判成 HIT，**行号越界永远查不出**。本闸的行号口径固定为按行迭代，
    并自带灵敏度自检（正向与反向对照都要有；条数以 `-SelfTest` 的 JSON 为准，不在这里抄死）。
    口径与桶名定义见 docs\CONVENTIONS.md §七 第 5–8 条；改定义必须同批改文档。
    ⚠ 判定对象是**工作树**（读磁盘），不是待推送提交：别人未提交的坏锚也会拦住本次推送，
    所以 JSON 里 `fails[]` 每条都带文件路径，红了先看是不是自己的件；`scope.target` 会写明这一点。

.PARAMETER StrictBare
    更严口径：裸名锚即使全仓唯一命中也计 SDK_AMBIG（2026-10-03 实测 16 条，分布在 6 份文件：
    renpy-perf/SKILL.md 3、renpy-ui/SKILL.md 2、renpy-ui/references/styles-gui.md 1、
    engine-facts-2026-09.md 8、两张技巧卡各 1）。默认不开——它是「待补目录段」的整改清单，不是失实。

.PARAMETER SelfTest
    只跑灵敏度自检，不扫资产。

.PARAMETER RepoRoot
    仓库根，默认取脚本所在目录的上一级。

.NOTES
    退出码：0 = 无 FAIL；1 = 有 FAIL（阻断推送）；2 = 参数或环境错误（包括扫到 0 份资产
    与解析根缺失两种假绿源——都报错，不给绿灯）。后两类在 stdout 仍给 `{"ok": false, ...}` JSON。
#>

[CmdletBinding()]
param(
    [switch]$StrictBare,
    [switch]$SelfTest,
    [string]$RepoRoot = ''
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'

function Log { param([string]$m) [Console]::Error.WriteLine("[anchor-gate] $m") }

if ($PSVersionTable.PSVersion.Major -lt 7) {
    Log "FAIL: 需要 pwsh 7+（当前 $($PSVersionTable.PSVersion)）"
    '{"ok": false, "error": "pwsh 7+ required"}'
    exit 2
}

if (-not $RepoRoot) { $RepoRoot = Split-Path -Parent $PSScriptRoot }
$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot).TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $RepoRoot)) {
    Log "FAIL: 仓库根不存在 $RepoRoot"
    # 参数错误也要往 stdout 给 JSON（AGENTS 产出格式契约），且退码非 0——防假绿灯
    '{"ok": false, "error": "repo root not found"}'
    exit 2
}

$Py = Join-Path $PSScriptRoot 'check_anchor_refs.py'
if (-not (Test-Path -LiteralPath $Py)) {
    Log "FAIL: 找不到 $Py"
    '{"ok": false, "error": "check_anchor_refs.py 不存在"}'
    exit 2
}

# 审计工具不得反过来污染被审计对象（共享块 §八③）
$env:PYTHONDONTWRITEBYTECODE = '1'

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Log "FAIL: 本机没有 python 可执行体"
    '{"ok": false, "error": "python not found"}'
    exit 2
}

$argv = @($Py, '--repo', $RepoRoot, '--json')
if ($StrictBare) { $argv += '--strict-bare' }
if ($SelfTest)   { $argv += '--selftest' }

Log "跑：python $(Split-Path -Leaf $Py)$(if ($StrictBare) {' --strict-bare'})$(if ($SelfTest) {' --selftest'})"

# stdout 与 stderr 必须分开：真逻辑会先打 JSON 再打日志，合流会让下游
# ConvertFrom-Json 拿到「JSON + 日志尾巴」而解析失败，退化成只能看退出码。
$errFile = Join-Path ([IO.Path]::GetTempPath()) ("anchor-gate-" + [guid]::NewGuid().ToString('N') + ".err")
$out = & $python.Source @argv 2>$errFile | Out-String
$rc = $LASTEXITCODE
$errText = ''
if (Test-Path -LiteralPath $errFile) {
    $errText = Get-Content -LiteralPath $errFile -Raw -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $errFile -Force -ErrorAction SilentlyContinue
}
if ($errText) { foreach ($l in ($errText -split "`r?`n")) { if ($l) { Log $l } } }

$jsonStart = $out.IndexOf('{')
if ($jsonStart -lt 0) {
    Log "FAIL: 未拿到 JSON 输出（原样转发 stdout）"
    [Console]::Out.Write($out)
    exit 2
}
[Console]::Out.Write($out.Substring($jsonStart))

if ($rc -eq 0) { Log "PASS（rc=0）" } else { Log "FAIL（rc=$rc）" }
exit $rc
