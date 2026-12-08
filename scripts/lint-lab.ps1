<#
.SYNOPSIS
    在沙盒工程上正确执行 Ren'Py 官方 lint（含清缓存与防空绿灯）。

.DESCRIPTION
    为什么需要这个脚本，而不是直接敲 renpy.exe：

    1. **renpy.exe 是 GUI 子系统程序**，直接 `renpy.exe <proj> lint` 会返回非零退出码
       但 stdout 一行都抓不到（实测：退出码 3、输出 0 行）。必须改用 SDK 内置的
       Python 解释器跑 renpy.py：
           <SDK>\lib\py3-windows-x86_64\python.exe  <SDK>\renpy.py  <工程目录>  lint
       这与既有踩坑记录一致：发布包的 exe 不接受 lint 参数，必须用发行包内置
       Python 解释器以 python.exe <入口>.py <base> lint 的形式执行。

    2. **lint 有编译缓存短路风险**：跑前必须清 game\cache\ 与全部 *.rpyc / *.rpymc，
       否则可能读旧编译产物得出不可信结果。

    3. **空输出不等于通过**（既有踩坑记录）。本脚本在零输出时会显式告警，
       并回读工程目录下的 log.txt / errors.txt / traceback.txt 辅助判断。

    4. **rc=0 不等于没报错**（S 路 2026-09-15 实测）：init 期 AttributeError 时 lint 会打了
       Full traceback 仍返回 rc=0。本脚本额外扫输出里的 traceback/错误特征关键词，命中即判红；
       沙盒探针日志行（D_<队>| 前缀）走白名单放过，避免研究读数把判定永久锁红。

    输出契约（对齐 docs/CONVENTIONS.md 第五节）：
      - 结果 JSON 走 stdout，顶层有 "ok": true/false
      - 过程日志走 stderr
      - 路径不存在等参数错误也向 stdout 输出 JSON 且退出码 1（防假绿灯）

.PARAMETER Project
    要 lint 的 Ren'Py 工程目录。默认是本仓的沙盒工程。

.PARAMETER ErrorCode
    加此开关则用官方 `lint --error-code`（官方明文 "useful for CI systems to
    detect when lint fails"，出处 [DOC:cli.html]），有错误时退出码非零，可作 CI 门禁。

.PARAMETER NoClean
    跳过清缓存。**仅用于对比"清缓存前后结果是否一致"的排查场景**，日常不要用。

.PARAMETER SelfTest
    不碰任何工程，只对"输出错误特征扫描 + 探针白名单"逻辑做双向自证（错误行必被扫出、
    D_<队>| 探针行必被白名单放过、干净行不命中），全过退 0、任一不过退 1。

.EXAMPLE
    pwsh -File scripts\lint-lab.ps1
    pwsh -File scripts\lint-lab.ps1 -ErrorCode
    pwsh -File scripts\lint-lab.ps1 -Project <RenPySDK>\tutorial
    pwsh -File scripts\lint-lab.ps1 -SelfTest
#>

[CmdletBinding()]
param(
    [string]$Project = '',
    [string]$Sdk = '',
    [switch]$ErrorCode,
    [switch]$NoClean,
    [switch]$SelfTest
)

function Log { param([string]$m) [Console]::Error.WriteLine("[lint] $m") }
function Emit {
    param([bool]$ok, [string]$err, [hashtable]$payload)
    $o = [ordered]@{ ok = $ok; tool = 'lint-lab'; project = $Project; sdk = $Sdk }
    if ($err) { $o['error'] = $err }
    foreach ($k in $payload.Keys) { $o[$k] = $payload[$k] }
    [Console]::Out.WriteLine(($o | ConvertTo-Json -Depth 6))
    if ($ok) { exit 0 } else { exit 1 }
}

# ---- 输出错误特征扫描（补 rc=0 却打了 traceback 的假绿灯盲区）----
# 背景：S 路 2026-09-15 实测两例——① init 期 AttributeError 时 lint 打 Full traceback 仍返回 rc=0；
#       ② screen 里 `add 图片名`（未加引号）的运行时 NameError，lint 零报警。原 verdict 只看 rc+非空，会放过①。
# 白名单：沙盒探针日志行（前缀 D_<队>|，如 d-a1 init 期打的含 Exception 的研究读数）是故意输出、不是 lint 错，
#         须放过，否则本仓沙盒会永久判红、锁死所有提交（同 gate 9/10 的 N4 接线次序教训）。
$script:ErrPattern = 'Full traceback|Traceback \(most recent call last\)|AttributeError|NameError|SyntaxError|SyntaxWarning|TypeError|is not loadable|does not exist|uncaught exception'
$script:ProbeWhitelist = '^\s*D_[A-Za-z0-9_]+\|'
function Scan-LintErrors {
    param([string[]]$ScanLines)
    return @($ScanLines | Where-Object { $_ -match $script:ErrPattern -and $_ -notmatch $script:ProbeWhitelist })
}

# ---- -SelfTest：不碰工程，只对扫描逻辑做双向自证 ----
if ($SelfTest) {
    $stBad = @(
        'Full traceback was written to the file.',
        'Traceback (most recent call last):',
        'AttributeError: object has no attribute',
        "The file 'missing.png' is not loadable",
        'NameError: name is not defined'
    )
    $stGood = @(
        'D_A1| INIT|caught AttributeError inside probe（研究读数，非 lint 错，须白名单放过）',
        'D_A1| INIT5-SCOPE|prefs_left=<exc>Exception|layout_provided=[]',
        'D_S2| probe reading, no problem here',
        'Lint completed. 0 errors, 0 warnings.'
    )
    Log "自证：错误行 $($stBad.Count) 条应全被扫出；干扰行 $($stGood.Count) 条（含 2 条 D_A1 探针 + 干净行）应零误命中"
    $stBadHits = Scan-LintErrors $stBad
    $stGoodHits = Scan-LintErrors $stGood
    Log "自证结果：错误行命中 $($stBadHits.Count)/$($stBad.Count)；干扰行误命中 $($stGoodHits.Count)/$($stGood.Count)"
    $stOk = ($stBadHits.Count -eq $stBad.Count) -and ($stGoodHits.Count -eq 0)
    $stObj = [ordered]@{
        ok = $stOk; tool = 'lint-lab'; mode = 'selftest'
        bad_lines = $stBad.Count; bad_detected = $stBadHits.Count
        good_lines = $stGood.Count; good_false_hits = $stGoodHits.Count
        err_pattern = $script:ErrPattern; probe_whitelist = $script:ProbeWhitelist
    }
    [Console]::Out.WriteLine(($stObj | ConvertTo-Json -Depth 4))
    if ($stOk) { exit 0 } else { exit 1 }
}

# ---- 工程根解析：默认取本脚本上一级下的 sandbox/renpy-lab ----
if (-not $Project) {
    $repoRoot = Split-Path -Parent $PSScriptRoot
    $Project = Join-Path $repoRoot 'sandbox\renpy-lab'
}

# ---- 防假绿灯：路径必须存在 ----
if (-not (Test-Path -LiteralPath $Project)) { Emit $false "工程目录不存在: $Project" @{} }
if (-not (Test-Path -LiteralPath (Join-Path $Project 'game'))) { Emit $false "工程目录下没有 game\: $Project（这不是一个 Ren'Py 工程）" @{} }
# SDK 根解析：-Sdk 显式优先，其次环境变量 RENPY_SDK，再试几个常见安装位置。
# 不写死某台机器的绝对路径——换机器的人只会看到「SDK 不存在」。
if (-not $Sdk) {
    $cands = @()
    if ($env:RENPY_SDK) { $cands += $env:RENPY_SDK }
    $cands += @('C:\renpy', 'D:\renpy', 'E:\renpy', (Join-Path $HOME 'renpy'))
    foreach ($c in $cands) { if ($c -and (Test-Path -LiteralPath (Join-Path $c 'renpy.py'))) { $Sdk = $c; break } }
}
if (-not (Test-Path -LiteralPath $Sdk)) { Emit $false "SDK 目录不存在: $Sdk" @{} }

$renpyPy = Join-Path $Sdk 'renpy.py'
if (-not (Test-Path -LiteralPath $renpyPy)) { Emit $false "SDK 里没有 renpy.py: $renpyPy" @{} }

# 找内置 Python 解释器（不同 SDK 版本目录名可能不同，逐个试）
$pyCandidates = @(
    (Join-Path $Sdk 'lib\py3-windows-x86_64\python.exe'),
    (Join-Path $Sdk 'lib\py3-windows\python.exe'),
    (Join-Path $Sdk 'lib\py3-linux-x86_64\python3'),
    (Join-Path $Sdk 'lib\py3-mac-x86_64\python3')
)
$py = $null
foreach ($c in $pyCandidates) { if (Test-Path -LiteralPath $c) { $py = $c; break } }
if (-not $py) {
    Emit $false "找不到 SDK 内置 Python 解释器。试过: $($pyCandidates -join ' | ')" @{}
}
Log "内置解释器 = $py"
Log "renpy.py   = $renpyPy"
Log "工程       = $Project"

# ---- 清缓存 ----
$cleaned = [ordered]@{ cache_dir_removed = $false; rpyc_removed = 0 }
if (-not $NoClean) {
    $cache = Join-Path $Project 'game\cache'
    if (Test-Path -LiteralPath $cache) {
        Remove-Item -LiteralPath $cache -Recurse -Force
        $cleaned['cache_dir_removed'] = $true
        Log "已删 game\cache"
    } else { Log "game\cache 不存在，无需删" }

    $compiled = Get-ChildItem -LiteralPath $Project -Recurse -Force -File -Include '*.rpyc','*.rpymc' -ErrorAction SilentlyContinue
    if ($compiled) {
        $n = @($compiled).Count
        $compiled | Remove-Item -Force
        $cleaned['rpyc_removed'] = $n
        Log "已删 $n 个 .rpyc/.rpymc"
    } else { Log "无 .rpyc/.rpymc" }
} else {
    Log "⚠️ -NoClean：跳过清缓存，结果可能不可信"
}

# ---- 跑 lint ----
$lintArgs = @($renpyPy, $Project, 'lint')
if ($ErrorCode) { $lintArgs += '--error-code' }
Log ""
Log "命令: `"$py`" $($lintArgs -join ' ')"

$out = & $py @lintArgs 2>&1
$rc = $LASTEXITCODE
$lines = @($out | ForEach-Object { "$_" })

Log "退出码 = $rc"
Log "---- lint 输出（开始，$($lines.Count) 行）----"
foreach ($l in $lines) { [Console]::Error.WriteLine("  $l") }
Log "---- lint 输出（结束）----"

# ---- 空输出告警 + 回读日志辅助判断 ----
$emptyWarning = $false
$logHints = [ordered]@{}
if ($lines.Count -eq 0) {
    $emptyWarning = $true
    Log "⚠️ lint 零输出。**空输出不等于通过**（既有踩坑记录）。"
    Log "   回读工程日志辅助判断："
    foreach ($n in @('log.txt','errors.txt','traceback.txt')) {
        $p = Join-Path $Project $n
        if (Test-Path -LiteralPath $p) {
            $tail = @(Get-Content -LiteralPath $p -Tail 25 -Encoding UTF8 -ErrorAction SilentlyContinue)
            $logHints[$n] = $tail
            Log "   --- $n 末 25 行 ---"
            foreach ($t in $tail) { Log "     $t" }
        }
    }
    # SDK 目录下也可能落 log
    foreach ($n in @('log.txt','errors.txt','traceback.txt')) {
        $p = Join-Path $Sdk $n
        if (Test-Path -LiteralPath $p) {
            $tail = @(Get-Content -LiteralPath $p -Tail 15 -Encoding UTF8 -ErrorAction SilentlyContinue)
            $logHints["sdk_$n"] = $tail
            Log "   --- SDK\$n 末 15 行 ---"
            foreach ($t in $tail) { Log "     $t" }
        }
    }
}

# ---- 扫输出错误特征（补 rc=0 却打 traceback 的假绿灯）----
$errHits = Scan-LintErrors $lines
$tracebackWarning = ($errHits.Count -gt 0)
Log "错误特征扫描：命中 $($errHits.Count) 行（探针白名单已排除 D_<队>| 前缀行）"
if ($tracebackWarning) {
    Log "⚠️ rc=$rc 但输出里有错误特征，判红（防假绿灯）："
    foreach ($h in $errHits) { Log "     $h" }
}

# ---- 判定 ----
# 退出码非 0 = fail；rc=0 但输出含错误特征（非探针）= fail_error_in_output；
# rc=0 零输出 = 存疑（可能 GUI 子系统吞了 stdout）；rc=0 有输出且无错误特征 = 真通过
$verdict = if ($rc -ne 0) { 'fail' }
           elseif ($tracebackWarning) { 'fail_error_in_output' }
           elseif ($emptyWarning) { 'uncertain_empty_output' }
           else { 'pass' }
Log ""
Log "判定 = $verdict"

Emit ($verdict -eq 'pass') $(if ($verdict -ne 'pass') { "lint 判定为 $verdict（退出码 $rc，输出 $($lines.Count) 行，错误特征命中 $($errHits.Count) 行）" } else { $null }) @{
    verdict = $verdict
    exit_code = $rc
    output_line_count = $lines.Count
    empty_output_warning = $emptyWarning
    traceback_warning = $tracebackWarning
    traceback_hit_count = $errHits.Count
    traceback_hit_lines = $errHits
    error_code_flag = [bool]$ErrorCode
    no_clean = [bool]$NoClean
    cleaned = $cleaned
    interpreter = $py
    lint_output = $lines
    log_hints = $logHints
}
