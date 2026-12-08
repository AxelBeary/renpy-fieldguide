<#
.SYNOPSIS
    环境体检：检查 Ren'Py SDK、PowerShell、Python、仓库目录结构与 git 钩子是否就位。只读，不改任何文件。

.DESCRIPTION
    本脚本回答一个问题：这台机器上的环境够不够跑本仓库的东西。

    检查七项：
      1. PowerShell 版本（须 7+；5.1 下中文标点字符类会静默失效）
      2. Ren'Py SDK 可达性（renpy.py 与内置 Python 解释器）
      3. SDK 版本（WARN 级：提不到版本不阻塞通过）
      4. 系统 Python（WARN 级）
      5. 沙盒工程完整性（sandbox/renpy-lab 的关键文件）
      6. 仓库自身关键目录与文件完整性
      7. git 钩子在位（.git/hooks/pre-push 是否引用 pre-push-gates.ps1）

.PARAMETER SdkPath
    Ren'Py SDK 根目录。留空则依次探测环境变量 RENPY_SDK、常见安装位置，都找不到就报缺失。

.PARAMETER RepoRoot
    仓库根，默认取脚本所在目录的上一级。

.EXAMPLE
    pwsh -NoProfile -File scripts\check-env.ps1

.EXAMPLE
    pwsh -NoProfile -File scripts\check-env.ps1 -SdkPath <SDK目录>

.NOTES
    输出契约（对齐 docs/CONVENTIONS.md 第五节）：
      - 结果 JSON 走 stdout，过程日志走 stderr
      - 顶层有 "ok": true/false
      - 参数错误与路径不存在都输出 JSON 并退 1，不给假绿灯
    退出码：0 = 全部必需项通过；1 = 有缺失。
#>

[CmdletBinding()]
param(
    [string]$SdkPath = '',
    [string]$RepoRoot = ''
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'

function Log { param([string]$m) [Console]::Error.WriteLine("[check-env] $m") }

function Emit {
    param([bool]$okVal, [string]$errMsg, $payload)
    $obj = [ordered]@{
        ok         = $okVal
        tool       = 'check-env'
        mode       = 'READ-ONLY'
        checked_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    }
    if ($errMsg) { $obj['error'] = $errMsg }
    if ($payload) { foreach ($k in $payload.Keys) { $obj[$k] = $payload[$k] } }
    [Console]::Out.WriteLine(($obj | ConvertTo-Json -Depth 8))
    if ($okVal) { exit 0 } else { exit 1 }
}

# ---- 推导仓库根 ----
if (-not $RepoRoot) {
    if ($PSScriptRoot) { $RepoRoot = Split-Path -Parent $PSScriptRoot }
    else { Emit $false '未传 -RepoRoot 且无法从 $PSScriptRoot 推出仓库根' $null }
}
$RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot).TrimEnd('\', '/')

# ---- SDK 根解析 ----
# 不给 SDK 就按候选表探测：环境变量优先，再试几个常见安装位置。
# 硬编码某台机器的单一绝对路径会让换机器的人永远看到「SDK 不存在」，所以只探测、不写死。
if (-not $SdkPath) {
    $sdkCandidates = @()
    if ($env:RENPY_SDK) { $sdkCandidates += $env:RENPY_SDK }
    $sdkCandidates += @(
        'C:\renpy', 'D:\renpy', 'E:\renpy',
        (Join-Path $HOME 'renpy'),
        (Join-Path $HOME 'Documents\renpy')
    )
    foreach ($cand in $sdkCandidates) {
        if ($cand -and (Test-Path -LiteralPath (Join-Path $cand 'renpy.py'))) { $SdkPath = $cand; break }
    }
}

Log "=== 环境验证开始 ==="
Log "仓库根   = $RepoRoot"
Log "SDK 路径 = $SdkPath"

# ---- 结果收集 ----
$checks = [ordered]@{}
$missing = [System.Collections.Generic.List[string]]::new()

# ====================================================================
# 1. PowerShell 版本
# ====================================================================
Log ""
Log "--- [1/7] PowerShell 版本 ---"
$psVer = $PSVersionTable.PSVersion
$psMajor = $psVer.Major
$psOk = ($psMajor -ge 7)
$checks['powershell'] = [ordered]@{
    version  = "$psVer"
    major    = $psMajor
    required = '>= 7'
    ok       = $psOk
}
if ($psOk) { Log "  ✅ PowerShell $psVer (>= 7)" }
else       { Log "  ❌ PowerShell $psVer —— 须 pwsh 7+（5.1 下中文标点字符类静默失效）"; $missing.Add("powershell: 当前 $psVer，须 >= 7") }

# ====================================================================
# 2. Ren'Py SDK 可达性
# ====================================================================
Log ""
Log "--- [2/7] Ren'Py SDK 可达性 ---"
$sdkExists = [bool]$SdkPath -and (Test-Path -LiteralPath $SdkPath)
$sdkRenpyPy = $false
$sdkPythonExe = $false
$sdkPythonPath = ''

if (-not $sdkExists) {
    Log "  ❌ 未找到 SDK 目录（可用 -SdkPath 指定，或设环境变量 RENPY_SDK）"
    $missing.Add("renpy_sdk: 未找到 SDK 目录")
    $checks['renpy_sdk'] = [ordered]@{
        path       = $SdkPath
        exists     = $false
        renpy_py   = $false
        python_exe = $false
        ok         = $false
    }
} else {
    Log "  ✅ SDK 目录存在: $SdkPath"

    $renpyPyPath = Join-Path $SdkPath 'renpy.py'
    $sdkRenpyPy = (Test-Path -LiteralPath $renpyPyPath)
    if ($sdkRenpyPy) { Log "  ✅ renpy.py 存在" }
    else { Log "  ❌ renpy.py 不存在: $renpyPyPath"; $missing.Add("renpy_sdk: renpy.py 缺失") }

    # 内置 Python 解释器（多版本目录名逐个试）
    $pyCandidates = @(
        (Join-Path $SdkPath 'lib\py3-windows-x86_64\python.exe'),
        (Join-Path $SdkPath 'lib\py3-windows\python.exe'),
        (Join-Path $SdkPath 'lib\py3-linux-x86_64\python3'),
        (Join-Path $SdkPath 'lib\py3-mac-x86_64\python3')
    )
    foreach ($c in $pyCandidates) {
        if (Test-Path -LiteralPath $c) {
            $sdkPythonExe = $true
            $sdkPythonPath = $c
            break
        }
    }
    if ($sdkPythonExe) { Log "  ✅ 内置 Python 解释器: $sdkPythonPath" }
    else { Log "  ❌ 内置 Python 解释器不存在（试过 $($pyCandidates.Count) 个候选路径）"; $missing.Add("renpy_sdk: 内置 Python 解释器缺失") }

    $sdkOk = $sdkRenpyPy -and $sdkPythonExe
    $checks['renpy_sdk'] = [ordered]@{
        path           = $SdkPath
        exists         = $true
        renpy_py       = $sdkRenpyPy
        python_exe     = $sdkPythonExe
        python_path    = $sdkPythonPath
        ok             = $sdkOk
    }
}

# ====================================================================
# 3. SDK 版本提取
# ====================================================================
Log ""
Log "--- [3/7] SDK 版本 ---"
$sdkVersion = ''
$sdkVersionSource = ''
$renpyPyPath = if ($SdkPath) { Join-Path $SdkPath 'renpy.py' } else { '' }

$vcVersionPy = if ($SdkPath) { Join-Path $SdkPath 'renpy\vc_version.py' } else { '' }
$versionPy = if ($SdkPath) { Join-Path $SdkPath 'renpy\version.py' } else { '' }
$versionFile = if ($vcVersionPy -and (Test-Path -LiteralPath $vcVersionPy)) { $vcVersionPy } elseif ($versionPy -and (Test-Path -LiteralPath $versionPy)) { $versionPy } else { '' }
if ($versionFile) {
    try {
        $vContent = [System.IO.File]::ReadAllText($versionFile, [System.Text.Encoding]::UTF8)
        if ($vContent -match "version\s*=\s*'([^']+)'") {
            $sdkVersion = $Matches[1]
            $sdkVersionSource = (Split-Path -Leaf $versionFile)
        } elseif ($vContent -match 'version\s*=\s*"([^"]+)"') {
            $sdkVersion = $Matches[1]
            $sdkVersionSource = (Split-Path -Leaf $versionFile)
        }
    } catch { Log "  ⚠️ 读取版本文件失败: $($_.Exception.Message)" }
}

if (-not $sdkVersion -and $sdkRenpyPy) {
    try {
        $rpyContent = [System.IO.File]::ReadAllText($renpyPyPath, [System.Text.Encoding]::UTF8)
        if ($rpyContent -match 'version\s*=\s*"([^"]+)"') {
            $sdkVersion = $Matches[1]
            $sdkVersionSource = 'renpy.py'
        }
    } catch { Log "  ⚠️ 读取 renpy.py 失败: $($_.Exception.Message)" }
}

if (-not $sdkVersion -and $sdkPythonExe) {
    try {
        $verOut = & $sdkPythonPath -c "import renpy; print(renpy.version)" 2>$null
        if ($verOut) { $sdkVersion = ($verOut | Select-Object -First 1).Trim(); $sdkVersionSource = 'runtime' }
    } catch { }
}

if ($sdkVersion) {
    Log "  ✅ SDK 版本: $sdkVersion (来源: $sdkVersionSource)"
} else {
    Log "  ⚠️ SDK 版本提取失败（SDK 可用但版本未知，不影响通过判定）"
}

$checks['sdk_version'] = [ordered]@{
    version = $sdkVersion
    source  = $sdkVersionSource
    ok      = [bool]$sdkVersion   # WARN 级：不阻塞通过
}

# ====================================================================
# 4. 系统 Python 可用性
# ====================================================================
Log ""
Log "--- [4/7] 系统 Python ---"
$sysPython = ''
$sysPythonVersion = ''
$sysPythonOk = $false

foreach ($cmd in @('python', 'python3', 'py')) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        $sysPython = $found.Source
        try {
            $rawVer = & $sysPython --version 2>&1
            $sysPythonVersion = ($rawVer | Select-Object -First 1).ToString().Trim()
        } catch { $sysPythonVersion = '(版本提取失败)' }
        $sysPythonOk = $true
        break
    }
}

if ($sysPythonOk) {
    Log "  ✅ 系统 Python: $sysPythonVersion ($sysPython)"
} else {
    Log "  ⚠️ 系统 PATH 上未找到 python / python3 / py（SDK 内置 Python 仍可用，不影响核心功能）"
}

$checks['system_python'] = [ordered]@{
    found   = $sysPythonOk
    path    = $sysPython
    version = $sysPythonVersion
    ok      = $sysPythonOk   # WARN 级：不阻塞通过
}

# ====================================================================
# 5. 沙盒工程完整性
# ====================================================================
Log ""
Log "--- [5/7] 沙盒工程 ---"
$labRoot = Join-Path $RepoRoot 'sandbox\renpy-lab'
$labChecks = [ordered]@{}
$labOk = $true

if (-not (Test-Path -LiteralPath $labRoot)) {
    Log "  ❌ 沙盒工程目录不存在: $labRoot"
    $missing.Add("sandbox: sandbox\renpy-lab 不存在")
    $labOk = $false
} else {
    # 沙盒工程的引擎侧半边不入库（.gitignore 已排除），clone 后需要自己放 SDK；
    # 这里只查我们自己写的那半边在不在。
    $labFiles = @('game\00shared.rpy', 'game')
    foreach ($lf in $labFiles) {
        $lfPath = Join-Path $labRoot $lf
        $lfExists = (Test-Path -LiteralPath $lfPath)
        $labChecks[$lf] = $lfExists
        if ($lfExists) { Log "  ✅ $lf" }
        else { Log "  ❌ $lf 缺失"; $missing.Add("sandbox: $lf 缺失"); $labOk = $false }
    }
    $labChecks['engine_present'] = (Test-Path -LiteralPath (Join-Path $labRoot 'renpy'))
    if ($labChecks['engine_present']) {
        Log "  ✅ 引擎侧已就位（renpy/ 存在）"
    } else {
        Log "  ⚠️ 引擎侧未就位（renpy/ 不存在）——跑 lint 前需把 SDK 里的运行时装进沙盒，见 docs/WORKFLOWS.md"
    }
}

$checks['sandbox'] = [ordered]@{
    root = $labRoot
    items = $labChecks
    ok = $labOk
}

# ====================================================================
# 6. 仓库自身关键目录完整性
# ====================================================================
Log ""
Log "--- [6/7] 仓库关键目录 ---"
$repoDirs = @('scripts', 'docs', 'skills', 'tools', 'sandbox', 'techniques')
$repoChecks = [ordered]@{}
$repoOk = $true

foreach ($rd in $repoDirs) {
    $rdPath = Join-Path $RepoRoot $rd
    $rdExists = (Test-Path -LiteralPath $rdPath)
    $repoChecks[$rd] = $rdExists
    if ($rdExists) { Log "  ✅ $rd/" }
    else { Log "  ❌ $rd/ 缺失"; $missing.Add("repo: $rd/ 缺失"); $repoOk = $false }
}

$repoFiles = @('AGENTS.md', 'README.md', 'LICENSE', 'NOTICE', '.gitignore')
foreach ($rf in $repoFiles) {
    $rfPath = Join-Path $RepoRoot $rf
    $rfExists = (Test-Path -LiteralPath $rfPath)
    $repoChecks[$rf] = $rfExists
    if ($rfExists) { Log "  ✅ $rf" }
    else { Log "  ❌ $rf 缺失"; $missing.Add("repo: $rf 缺失"); $repoOk = $false }
}

$checks['repo_structure'] = [ordered]@{
    root = $RepoRoot
    dirs_and_files = $repoChecks
    ok = $repoOk
}

# ====================================================================
# 7. git 钩子在位检查
# ====================================================================
Log ""
Log "--- [7/7] git 钩子在位 ---"
$hookPath = Join-Path $RepoRoot '.git\hooks\pre-push'
$hookOk = $false
$hookDetail = ''
$hookPathObj = [ordered]@{ path = $hookPath }

if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot '.git'))) {
    Log "  ⚠️ 这不是 git 仓库（无 .git/），跳过钩子检查"
    $hookOk = $true
    $hookDetail = 'not_a_repo'
} elseif (-not (Test-Path -LiteralPath $hookPath)) {
    Log "  ❌ .git/hooks/pre-push 不存在"
    $hookDetail = '缺失'
    $missing.Add("git_hooks: .git/hooks/pre-push 不存在——运行 pwsh -File scripts\install-hooks.ps1 -Apply 安装")
} else {
    $hookContent = ''
    try { $hookContent = [System.IO.File]::ReadAllText($hookPath, [System.Text.Encoding]::UTF8) } catch { }
    if ($hookContent -match 'pre-push-gates\.ps1') {
        $tplPath = Join-Path $RepoRoot 'scripts\hooks\pre-push'
        if (Test-Path -LiteralPath $tplPath) {
            $hookHash = (Get-FileHash -LiteralPath $hookPath -Algorithm SHA256).Hash
            $tplHash  = (Get-FileHash -LiteralPath $tplPath -Algorithm SHA256).Hash
            if ($hookHash -eq $tplHash) {
                Log "  ✅ pre-push 钩子在位且与模板一致"
                $hookOk = $true
                $hookDetail = 'ok'
            } else {
                Log "  ⚠️ pre-push 钩子在位但内容与仓库模板不一致（可能被手动修改）"
                $hookOk = $true   # 仍 pass——引用正确脚本即可用，不一致只 WARN
                $hookDetail = 'drift'
            }
        } else {
            Log "  ✅ pre-push 钩子在位且引用 pre-push-gates.ps1（无模板可对比）"
            $hookOk = $true
            $hookDetail = 'ok_no_template'
        }
    } else {
        Log "  ❌ pre-push 钩子存在但未引用 pre-push-gates.ps1（可能是旧版或无关钩子）"
        $hookDetail = 'wrong_content'
        $missing.Add("git_hooks: pre-push 内容不匹配——运行 pwsh -File scripts\install-hooks.ps1 -Apply 更新")
    }
}

$hookPathObj['exists'] = (Test-Path -LiteralPath $hookPath)
$hookPathObj['detail'] = $hookDetail
$hookPathObj['ok'] = $hookOk
$checks['git_hooks'] = $hookPathObj

# ====================================================================
# 汇总
# ====================================================================
Log ""
Log "=== 汇总 ==="

$overallOk = $psOk -and $sdkExists -and $sdkRenpyPy -and $sdkPythonExe -and $repoOk -and $labOk -and $hookOk

$summary = [ordered]@{
    powershell     = $checks['powershell']
    renpy_sdk      = $checks['renpy_sdk']
    sdk_version    = $checks['sdk_version']
    system_python  = $checks['system_python']
    sandbox        = $checks['sandbox']
    repo_structure = $checks['repo_structure']
    git_hooks      = $checks['git_hooks']
}

if ($overallOk) {
    Log "✅ 全部必需项通过"
} else {
    Log "❌ 有 $($missing.Count) 项缺失："
    foreach ($m in $missing) { Log "   · $m" }
}

$payload = [ordered]@{
    checks  = $summary
    missing = $missing.ToArray()
    missing_count = $missing.Count
    verdict = $(if ($overallOk) { 'pass' } else { 'fail' })
}

Emit $overallOk $(if (-not $overallOk) { "环境验证失败：$($missing.Count) 项缺失（见 missing 数组）" } else { $null }) $payload
