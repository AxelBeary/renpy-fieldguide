# git 推送失败：credential helper 指向未安装的 GCM

> **一句话**：`credential.helper` 若配成 `manager`，而本机实际没有安装 Git Credential Manager，
> 推送会报 `could not read Username for 'https://github.com'`——**看起来像没登录，其实是 helper 不存在**。
> 本机 Git 自带的是 `wincred`，改过来即可。

## 症状

```
$ git push origin main
error: failed to execute prompt script (exit code 1)
fatal: could not read Username for 'https://github.com': No such file or directory
```

**误导点**：报错说「读不到用户名」，容易让人去查登录状态、去 `gh auth login`、
去重新生成 token——但凭据其实**一直都在** Windows 凭据管理器里，只是没人去取。

## 根因

两个配置与实物对不上：

| 项 | 值 | 实际 |
|---|---|---|
| `credential.helper` | `manager` | ❌ 本机没装 Git Credential Manager |
| `credential.helperselector.selected` | `manager` | ❌ 同上，是 Git GUI 的辅助记录，指向不存在的程序 |
| `git --exec-path` 里实际有的 | — | ✅ `git-credential-wincred.exe` |

本例的 git 是发行版定制构建（版本号带 vendor 后缀），**不自带 GCM**，只自带 `wincred`。
而 Windows 凭据管理器里 `git:https://github.com` 条目是存在的（`cmdkey /list` 可查）。

## 诊断步骤（三步定位，别猜）

```bash
# 1. 看 helper 配的是什么
git config --list --show-origin | grep -i credential

# 2. 看这个 helper 到底存在不存在
git --exec-path
ls "$(git --exec-path)" | grep -i credential

# 3. 直接测「能不能取到凭据」（不打印密钥）
printf 'protocol=https\nhost=github.com\n\n' | git credential fill
```

第 3 步是关键判据：
- 报 `failed to execute prompt script` → **helper 不可用**（本例）
- 正常输出 `username` / `password` → 凭据没问题，故障在别处（网络/权限/代理）

## 修法

```bash
# 改前记录原值，便于回滚
git config --get credential.helper
cp -p ~/.gitconfig ~/.gitconfig.bak-$(date +%Y%m%d)

# 换成实际存在的 helper
git config --global credential.helper wincred
git config --global --unset-all credential.helperselector.selected

# 验证：能取到凭据
printf 'protocol=https\nhost=github.com\n\n' | git credential fill

# 验证：能读远端
git ls-remote origin main
```

**回滚**：`git config --global credential.helper manager`，或还原 `.gitconfig` 备份。

## 备选方案（本机未采用，留作参考）

| 方案 | 前提 | 代价 |
|---|---|---|
| 装 Git Credential Manager | 需要下载安装 | 多一个常驻依赖，定制构建未必兼容 |
| `credential.helper store` | 无 | ⛔ **令牌明文落在 `~/.git-credentials`**，不采用 |
| 换 SSH remote | 需配 SSH key | 与本仓现有 https remote 不一致，改动面大 |

## 相关事实

- **与代理无关**：如果你配了 HTTP 代理，先用 `curl -x <代理地址> https://github.com` 验证代理本身通不通；
  代理返回 200 就说明故障不在网络层，不要先怀疑它。
- `credential.helperselector.selected` 只影响 Git GUI 选择哪个 helper，**命令行不看它**。
  留着不致命，但它指向不存在的程序，属于误导性残留，一并清掉。
- pre-push 钩子里的闸门与凭据无关：闸门先跑完（本例全绿）才会尝试连远端，
  所以**看到闸门通过但推送失败 = 问题在凭据/网络层**，不是内容不合规。

## 验证记录（2026-11-19）

- 修复前：`git credential fill` → `could not read Username`，push 失败
- 修复后：`credential fill` 能取到用户名与口令（不记录内容）
- `git ls-remote origin main` 正常返回
- 真实 push 成功（提交区间与远端分支名从略），且 pre-push 闸门全绿
- 在非仓库目录（`~`）测试同样能取到凭据，证明是全局配置且已持久化

## 副作用：仓库根会冒出名为 `CON` 的垃圾文件

排障过程中若在 Git Bash / MSYS 里做过未加引号的重定向（例如把 prompt 输出导向某个
Windows 保留设备名），仓库根会留下一个 35 字节文件，内容是：

```
Username for 'https://github.com': 
```

- **它就是一个普通文件**，不是设备，`cat` / `od` 都能正常读。
- 但在 MSYS shell 里直接 `cat CON` 有时会**阻塞**（CON 是 Windows 保留设备名，
  路径解析会落到设备上）。安全读法是 `cat ./CON`，加 `./` 强制当相对路径。
- 会被 `git status` 显示为 `?? CON`。删掉即可：`rm -f ./CON`。
- 判据：`git check-ignore` 不命中、`git ls-files` 不跟踪、内容以 `Username for` 开头
  ⇒ 就是 prompt 残留，无保存价值。
