# tools/vendor/ — 宽松许可的第三方工具原件（L2 层）

只放 **MIT / BSD / Apache** 许可的第三方工具，且**必须原样保留其 LICENSE 与版权声明**。

GPL / AGPL 许可的工具**不放这里也不入库**，只登记在 [`../manifest.json`](../manifest.json) 里，按 [`../manifest.json`](../manifest.json) 的登记自行拉到仓库外的独立目录。理由见 [`../../docs/CONVENTIONS.md`](../../docs/CONVENTIONS.md) 第四节。

## 当前 1 个

### unrpyc

| 项 | 值 |
|---|---|
| 用途 | 把 Ren'Py 编译产物 `.rpyc` / `.rpymc` 反编译回可读 `.rpy` / `.rpym` |
| 来源 | https://github.com/CensoredUsername/unrpyc |
| 版本 | git tag **`v2.0.4`**（commit `3ae8334ed71a05535927dcc559663d3aca51215b`，2026-02-23）；**但源码自报 `v2.0.3`**（`unrpyc.py:25` 的 `__version__`）。两个口径详见下方说明 |
| 许可 | **MIT**，Copyright (c) 2012-2024 Yuri K. Schlesner, CensoredUsername, Jackmcbarn（见 `unrpyc/LICENSE`） |
| 主脚本 | `unrpyc/unrpyc.py` |
| 实测适配 | Ren'Py **7.3.5 ~ 8.5.2**，101/101 零失败 |

**用法**：

```powershell
# 整棵目录批量反编译（-c = --clobber 覆盖已存在的产物）
python tools\vendor\unrpyc\unrpyc.py -c <含 .rpyc 的目录>

# 单文件
python tools\vendor\unrpyc\unrpyc.py <文件.rpyc>
```

⚠️ **CLI 没有 `-o` 参数**，输出落在输入文件同目录。完整签名是 `python unrpyc.py [--try-harder] [-p N] <rpyc文件...>`。

⚠️ **`.rpymc` 的还原产物后缀是 `.rpym`**，别把后缀不匹配误判成失败（这是前一批的真实教训）。

## vendor 的是子集，不是全量

按 CONVENTIONS 第四节「vendor 的忠实性」，排除项如下，均已记入 `manifest.json` 的 `notes`：

| 排除 | 原因 |
|---|---|
| `.git/` | VCS 内部状态，与工具功能无关 |
| `.github/` | 上游 CI 配置，本仓不用 |
| `__pycache__/`、`*.pyc` | Python 字节码缓存 |
| `testcases/compiled/` | 28 个 `.rpyc` 回归夹具约 885 KB，跑工具用不到（`testcases/originals/` 与 `expected/` 的 `.rpy` 源码保留了） |

落地 82 个文件。

**已知副作用（忠实 vendoring 的结果，不是 bug）**：上游 `unrpyc/.gitignore` 被原样保留，其第 8 行是 `*.txt`，导致 `un.rpyc/requirements.txt`（16 B，属我们不用的子工具）在本仓也被 git 忽略。上游另有 `!un.rpyc` 一行专门处理"目录名叫 `un.rpyc` 会被 `*.rpyc` 规则误伤"的问题，所以目录本身没被挡。

## 版本口径说明（两个口径同时为真，不是谁错了）

本批核实到两个看似矛盾的事实：

| 证据 | 值 | 怎么拿到的 |
|---|---|---|
| git tag | **`v2.0.4`** | `git tag --points-at HEAD` 返回 `v2.0.4`；`git describe --tags` 也是 `v2.0.4`（精确命中，无 offset） |
| 源码版本串 | **`v2.0.3`** | `[SDK:tools/vendor/unrpyc/unrpyc.py:25]` → `__version__ = 'v2.0.3'` |
| 运行时自报 | **`v2.0.3`** | 实跑输出 `Unrpyc v2.0.3 results summary:` |
| HEAD commit | `3ae8334`（2026-02-23）标题 `Install un.rpyc build requirements during testing.` | `git log -1` |
| 本克隆里有无 v2.0.3 tag | **没有** | `git rev-list -n1 v2.0.3` → `fatal: ambiguous argument 'v2.0.3': unknown revision` |

**裁定**：上游把 commit `3ae8334` 打上了 `v2.0.4` 的 tag，**但没有同步 bump 源码里的 `__version__`**。所以：

- 仓库外研究区的 `22_unpacked_rpy_recovery.md`（原 21 号）、原 `99_workflows.md` §1.1、`closed_source_survey/_CONTRACT.md` §1.1 写 **v2.0.3 没有错**——那是工具自报版本，是合理口径
- 本仓建库批一度判定“既有报告把版本号写错了”，**该判定本身是错的，已撤回**。错因：只看了 `git describe --tags` 就下结论，没去读源码里的版本串，也没实跑一次看工具自报什么
- **引用时最准确的写法是：`tag v2.0.4 / 自报 v2.0.3`（commit 3ae8334）**

这条教训已写进 `docs/CONVENTIONS.md` 的证据标注要求：**判版本不能只看一个信号源**。tag、源码版本串、运行时自报三者可能互不一致，必须三个都看。
