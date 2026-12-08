# PowerShell 静默出错家族（首会话 5 次实测，每次都造成真实返工；2026-09-14 B4 核查批后增至 7 条，新增两条均属假绿灯族）

> 判据来源：`techniques/tooling--powershell变量名大小写不敏感-循环变量会静默覆盖同名根路径变量.md`
> 的升级条件——"再攒到 2 条以上同族实测即升格为事实卡"。本会话已攒到 5 条，故升格。
> 共同特征：**命令不报错、退出码正常、日志照打成功，而结果是错的**。

| # | 症状 | 根因 | 正确写法 |
|---|---|---|---|
| 1 | 批量 `Move-Item` 把文件送进字面量目录 `System.Collections.Hashtable\`，日志仍报"15/15 成功" | 变量名**大小写不敏感**：`foreach ($m in $map)` 覆盖了根路径变量 `$M` | 根路径变量名 ≥3 字符且不与循环变量只差大小写；批量写逐个 try/catch + 末尾回读核实 |
| 2 | 取原生程序 stdout 得到 **0 字节**，文件却建了 | `1>file` 重定向对 `msedge --dump-dom` 这类程序不产出内容 | `$out = & exe ... \| Out-String` 再 `[IO.File]::WriteAllText()` |
| 3 | `[IO.File]::WriteAllLines($rel, ...)` 报"找不到路径"，路径前缀被换成**另一个工作区根** | .NET 静态方法用**进程当前目录**，**不跟随** PowerShell 的 `Set-Location` | 对 `[IO.File]::` / `[IO.Path]::` 等一律传**绝对路径** |
| 4 | 正则捕获组取到 `null`，关键词计数全成 0 | 同一表达式里**后一次 `-match` 覆盖了 `$Matches`**，前一次的捕获组被清掉 | 每次匹配后立刻把 `$Matches[1]` 存进变量，或改用 `[regex]::Match()` 显式取 |
| 5 | 脚本 `ParserError: ',' 后缺少表达式` | 数组字面量**尾随逗号**（`@('a','b',)`） | 数组末元素后不加逗号；跨行数组尤其容易漏看 |
| 6 | 取证脚本的 `.out.txt` 只剩前半，却差点被当成"脚本跑完"——假绿灯 | `\| Select-Object -First N` 截断 `Tee-Object`/输出管道会 **upstream-stop**，提前终止被测脚本本身（2026-09-13 B4 核查批主代理亲踩，台账 §6-b-2） | 落盘用 `>file 2>&1` 全量重定向后再分页读；**判"输出完整"前先看总行数**（与本仓"空输出不等于通过"同族） |
| 7 | 取料日志把 28/28 条 **Cloudflare 质询页**记成"全部成功" | 用 `bytes > N` / 固定尺寸阈值判成功：质询页也是几十 KB 完整 HTML，实测清一色 28,783 B 全部"达标"（假绿灯，B4 §1-C9） | 成功与否只看**正文特征串验收**（页特有短语/结构），尺寸只能当辅助信号；同族详 `techniques/tooling--无头edge与cdp长驻实例绕过cloudflare取料.md`「取料验收硬判据」 |

## 附：本会话另外两条非 PowerShell 的静默出错

- **文件写入工具误报失败**：`Write` / `SearchReplace` 回报 `save file ... failed, reason: unknown`，
  但文件**实际已落盘**（实测 3 次）。反之也有一次 `SearchReplace` 报失败且**确实未写入**。
  → 结论：**工具返回值不可信，一律以回读为准**（`Test-Path` + 内容特征串 + 必要时 SHA256）。
- **删除工具在 E: 盘假成功**：回报 success，`Test-Path` 回读仍为 True（G: 盘真实生效）。
  → 删除类动作本就归人工执行，不要依赖工具自报。

## 适用边界

针对 **Windows PowerShell 7 + 宿主沙箱**环境。第 2、3 条与 PowerShell 版本相关；
第 1、4、5 条是 PowerShell 语言特性，跨平台成立。第 6、7 条属「命令不报错、指标照报达标、而结果是错的」假绿灯族：#6 是 PowerShell 管道特性，#7 是取料脚本通用病（不限 PowerShell）。

## 建议后续

这 5 条都属"写脚本时的默认姿势"，值得并进 `docs/CONVENTIONS.md` 的脚本契约节
（现有契约只规定了 stdout/stderr 分流与 dry-run，未覆盖静默出错防御）。