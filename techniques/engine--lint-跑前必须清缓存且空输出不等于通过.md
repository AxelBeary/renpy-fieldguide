# lint 跑前必须清缓存，且空输出不等于通过

## 适用场景

任何要拿官方 `lint` 结果做判断的场合：CI 门禁、改完脚本自查、验收别人的改动、审计既有工程。

## 做法

**跑 lint 前先清两样东西**：

```powershell
Remove-Item <工程>\game\cache -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem <工程> -Recurse -Force -File -Include *.rpyc,*.rpymc | Remove-Item -Force
```

然后再跑（入口选择见姊妹卡 `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md`）。

**判定"真的通过了"要同时满足三条**：
1. 退出码 0
2. **stdout 有真实报告行**（首行形如 `Ren'Py <版本> lint report, generated at: <时间>`）
3. 报告里的统计数字与工程实际规模对得上（对白块数、menu 数、image 数）

只满足第 1 条不叫通过。

本仓的 `scripts\lint-lab.ps1` 已把清缓存 + 防空绿灯封装好，零输出时会显式告警并回读 `log.txt` / `errors.txt` / `traceback.txt`。

## 出处

- 既有踩坑记录：`skills/renpy-script/` 的验证陷阱节——「lint 有编译缓存短路风险，跑前必须清 `game/cache` 与 `*.rpyc`，空输出≠通过」
- 既有踩坑记录：`（未公开的内部台账）` §4.1 同样记录了这条
- ✅ 本批 2026-09-09 实测复现：`renpy.exe <proj> lint` 得到退出码 3 + 零输出（假信号）；改用内置 Python 并清缓存后得到退出码 0 + 14 行真实报告，其中 `cleaned.rpyc_removed = 6`、`cache_dir_removed = true`
- `[DOC:developer_tools.html]` 官方原话：**"using Lint is not a substitute for thorough testing"**

## 验证状态

✅ 一手实测 + 既有踩坑双重印证。Ren'Py SDK 8.5.3.26051504，Windows，2026-09-09。

## 反例

- **CI 里在脏容器上跑 lint**：上一次构建残留的 `.rpyc` 会让 lint 读旧编译产物，得出不可信结果。CI 必须在干净容器里跑，或先清缓存
- **多路并行同跑 lint**：会互抢引擎缓存，得出不可信结果。前一批的契约书因此明文规定"本批一律不跑官方 lint"。若必须并行，各路跑前自己清缓存，并记录时间点便于事后判断有没有互抢
- **把零输出当成"没问题"**：这是本条要防的核心错误。零输出的真实原因可能是入口用错（游戏被启动了而不是 lint）、工程未被识别、或缓存短路
- **不要为了"看起来干净"而删掉 `game/cache` 之外的东西**。`old-game/` 里的 `.rpyc` 是存档兼容的命脉（承载每行对白/场景的唯一 ID），删了会导致旧存档读不了

## 升级条件

与 `engine--renpy-exe-不吃-lint-参数必须用内置-python-跑-renpy-py.md`、`qa--官方-lint-不查-label-可达性必须自建调用图或-testcase-全跑.md` 三张卡合起来，构成"Ren'Py 静态检查门禁"的完整知识。

**再攒到 CI workflow 的实际配置（清缓存 → lint --error-code → renpy_check → asset_audit → test all 的串联脚本与 GitHub Actions YAML）后，应合并成 `renpy-ci-gate` 技能**——那时才有多步流程 + 坑 + 判断三件套。单纯这三条还不够建技能。
