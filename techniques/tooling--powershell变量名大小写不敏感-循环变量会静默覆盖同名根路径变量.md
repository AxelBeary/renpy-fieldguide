# PowerShell 变量名大小写不敏感，`$m` 会静默覆盖 `$M`，批量 Move 把文件送进字面量目录

## 适用场景

写 PowerShell 做**批量文件操作**（Move / Copy / 按表生成路径），尤其是一张哈希表数组配一个根路径变量的场合。
任何"脚本打印了成功、文件却不在预期位置"的排查也从这里起。

## 做法

PowerShell 变量名**大小写不敏感**：`$M` 与 `$m` 是同一个变量。典型事故形态：

```powershell
$M = '<盘符>:\root'
foreach ($m in $map) {            # ← 这一行就把 $M 覆盖成当前哈希表了
    $dir = Join-Path $M $m.d      # ← Join-Path <Hashtable> ...
}
```

`Join-Path` 收到哈希表当 `-Path`，会把它**字符串化**成字面量 `System.Collections.Hashtable`，于是文件被
搬到 `<当前目录>\System.Collections.Hashtable\<子目录>\<文件名>`——命令不报错、退出码正常、
连 `-> 成功` 日志都照常打印（因为日志行在 Move 之后且无 try/catch）。

三条硬规矩：

1. **根路径变量名长度 ≥ 3 且不与任何循环变量只差大小写**：用 `$manualRoot` / `$srcBase`，别用 `$M`/`$m` 这种单字母
2. **批量写操作必须逐个 `try { ... -ErrorAction Stop } catch { $failed += ... }`**，末尾统一报失败清单
3. **打印式成功不算成功**：操作完必须回读核实（`Get-ChildItem` 目标目录比对计划条数），
   与 `engine--lint-跑前必须清缓存且空输出不等于通过.md` 是同一条防假绿灯纪律的不同表现

## 出处

- ✅ 本项目 2026-09-10 实测踩坑：D 路人工取料批次里 `sort-inbox.ps1` 把 15 个第三方包（210.3 MB）
  搬进工作区根下的 `System.Collections.Hashtable\`，日志曾报"移动 15 / 计划 15"全成功
- 同批次另有 `-match` 覆盖 `$Matches`（连续两次匹配时后一次清掉前一次的捕获组）、
  数组字面量尾随逗号导致 `ParserError`、`foreach` 数组元素尾逗号等三次小坑，同属"脚本静默出错"家族

## 验证状态

✅ 一手实测（踩坑式）。2026-09-10，Windows，PowerShell 7。`sort-inbox.ps1` 用 `$M` 存根路径、
`foreach ($m in $map)` 作循环变量，15 个第三方包（210.3 MB）被搬进工作区根下的字面量目录
`System.Collections.Hashtable\`，脚本日志当时报"移动 15 / 计划 15"全成功。
事故定位靠全文件系统检索，恢复靠 `fix-misplaced.ps1` 逐个 try/catch 回迁，14 个即时归位、
1 个因被系统进程占用改用 `Copy-Item` 取回，最终 15/15 落位并回读核实。
## 反例

- **不要**以为 `$ErrorActionPreference = 'Stop'` 能救——它会让首个失败直接中断整个脚本，
  反而丢掉其余文件的操作机会；批量场景应显式用 `Continue` + 逐个 try/catch + 末尾汇总
- **不要**把"目标文件被占用"当成致命错误（`Move-Item` 遇句柄占用会失败）：
  可退化成 `Copy-Item` 先把内容送到目的地，原件留给系统释放后再处理
- **不要**在命令行里传中文字面量（会被宿主控制台编码搞成乱码，路径直接失配）；
  中文写进 UTF-8 脚本文件里是安全的，走命令行则要用 `[char]0x5229` 之类码点构造
- **不要**用 `1>file` 重定向取原生程序 stdout（实测得 0 字节）；应 `$out = & exe ... | Out-String`
  再 `[IO.File]::WriteAllText()`

## 升级条件

**已触发并升格**：本会话又攒到 4 条同族实测，已合并为（如 `Join-Path` 对通配符的处理、
`-split` 与正则元字符冲突），→ [`docs/facts/powershell-silent-failure-pitfalls.md`](../docs/facts/powershell-silent-failure-pitfalls.md) 事实卡（5 条全录）。
本卡降为其一节，只保留变量名冲突这一条的完整细节。
