# check_fabricated_names.py 自测记录（SELFTEST）

- 测试环境：Windows 25H2 / pwsh，`python` = **Python 3.13.14**（系统 系统安装的 Python，
  **不用 `<SDK>` 自带 python，以零风险保证不写 SDK**），仅标准库。
- SDK 语料：`<SDK>`（8.5.3.26051504）。
- **提升注（2026-09-16 主代理收口）**：本工具由 2026-09-15 集群 批 B（U3）交付，原住
  `（未公开的内部台账）`；主代理判定双向自证完整后**提升为 L1 自研工具**，落 `tools/fabricated-names/`，
  夹具随移到本目录 `fixtures/`（`clean/game/clean.rpy`、`infected/game/infected.rpy`）。
  **inbox 原件按仓库惯例保留不删**（与 `tools/reachability/` 提升时 `team-C/reachability-tool/` 原件并存同理；删除类动作归用户）。
  登记进 `tools/manifest.json` 的 `self_written` 段（L1 / in_repo:true）。

---

## 一、主代理 2026-09-16 亲跑（不采信 U3 自述，本机复算）

### 1. `--selftest` 双向自证 —— 8/8 全绿，rc=0

跑了两遍，**inbox 原件**与**提升后 `tools/fabricated-names/` 副本**各一遍，两遍读数完全一致：

```powershell
python <路径>\check_fabricated_names.py --selftest
# 退出码：0
```

回读 stdout JSON（`ok=true / counts.checks=8 / counts.passed=8`），8 道逐条 `pass:true`：

| # | 自证项 | 实测 detail（回读自 JSON） |
|---|---|---|
| 0 | 假绿灯：不存在的路径必须报错 | 抛错 ✅ |
| 1 | 带病夹具：植入的已知臆造名全部报高危 | 报出高危 **8 条**；漏 无；裸名 Pixelate/Flash 命中 |
| 2 | 合规夹具：零高危（不误杀真名字） | 高危 **0** 条；中危 4；在案 2 |
| 3 | 阳性对照：每条通道对已知存在的名字都有灵敏度 | 6 条对照，无灵敏度 **0** |
| 4 | 黑名单新鲜度：名单项在 8.5.3 语料里仍零精确命中 | 22 名（跳 call 形式项 1 名），失效 **0** |
| 5 | 中危档判据在案：`config.overlay_functions` 应判「源码有文档无」 | 实测归类 `src_only` ✅ |
| 6 | 合规夹具：裸名黑名单零误报 | 无 |
| 7 | call 形式判别：`renpy.time()` 升高危、不加括号不得升 | 带括号=high/blacklist ／ 不带括号=medium/src_only ✅ |

阳性对照 6/6 `sensitive:true`：`config.save_json_callbacks`(py) / `renpy.get_time`(py，exact=false 但 tail=true) /
`preferences.text_cps`(rpy) / `gui.text_size`(rpy) / `config.max_texture_size`(doc) / `renpy.slot_json`(doc)。
语料索引（本次现量，build 2.76 秒）：`.py` 165 文件 / 3,052,184 字符；`.rpy` 133 文件 / 1,570,085 字符；
文档 113 页 / 原件 7,287,086 → 去标签 2,515,854 字符。黑名单 22 名 + 裸名 7 个。

### 2. 沙盒校准复跑 —— 与 U3 台账 §3.2/§3.3 逐数吻合

对本仓共享沙盒 `sandbox/renpy-lab/game`（U3 报的高危案例）复跑，主代理现量：

| 口径 | rc | ok | 抽名 | 高 | 中 | 低 | skipped_non_code_high |
|---|---|---|---|---|---|---|---|
| 默认 | **2** | true | 264 | **10** | 104 | 36 | — |
| `--only-code` | **0** | true | 264 | **0** | — | — | **10** |

⇒ 与 U3 台账 §3.2（lab：264 名 / 高 10 / 中 104）、§3.3（`--only-code`：高 10→0、skipped=10、rc=0）**完全一致**。
那 10 条高危全部落在字符串/文档串里（D 路研究队故意写的验尸假名清单与 HUD 文案），活代码误杀 0——
这正是 README「接进提交通道前须先定 `--only-code`」那条的实证依据。

### 3. `<SDK>` 零写入核验（禁令：不写 SDK 一字节）

每次跑前后各测一次 `<RenPySDK>\renpy`（引擎源码）与 `<RenPySDK>\doc`（113 页文档）近窗口被改文件数：

| 时点 | `<RenPySDK>\renpy` 近改 | `<RenPySDK>\doc` 近改 |
|---|---|---|
| `--selftest`（inbox）跑前 / 跑后 | 0 / **0** | 0 / **0** |
| `--selftest`（提升副本）跑前 / 跑后 | 0 / **0** | 0 / **0** |

工具设计上无任何写目标文件的开关（U3 台账 §2.4），本次实测坐实：全程只读，SDK 零写入。
（判 SDK 是否被写已按仓库口径排除 `<RenPySDK>\某在制项目`——那是用户另一个项目，就住在 SDK 目录下。）

### 4. 提升完整性核验

- 3 份文件（脚本 + 2 夹具）从 inbox 复制到 `tools/fabricated-names/`，**逐份 SHA256 比对源=目标 MATCH**：
  `check_fabricated_names.py` 50,307 B、`fixtures/clean/game/clean.rpy` 1,818 B、`fixtures/infected/game/infected.rpy` 2,877 B。
- 提升副本在新家跑 `--selftest` 仍 8/8 rc=0（夹具相对定位未断），且**未在新家生成 `__pycache__`**
  （以脚本方式跑 `__main__` 不产 .pyc；U3 当初那个 .pyc 是 `import` 本地模块所致，留在 inbox，已 gitignore、未入库）。

---

## 二、U3 批自跑、本次提升**未复跑**的项（如实标注，转述自 U3 台账 §3.2/§3.3）

下列读数是 U3 交付批自己跑的，主代理本次提升只复跑了上面的 `--selftest` 与沙盒校准，**未逐一复跑**，转述备查：

- 四个官方真工程校准（`<RenPySDK>\gui` / `launcher` / `the_question` / `tutorial`）：合计 709 抽名，**活代码高危 0**，rc 全 0。
- 开关矩阵：`--no-engine-caps`（lab 高 10→5）、`--fail-on medium`（lab gate_hit=true rc=2）、
  `--no-bare`（lab 高 10 不变）、`--include-tl`（lab 文件 34→49、抽名 264→266、高 10 不变）、
  `--version`（rc=0）/ 无参数（rc=1，参数错也走 JSON 通道）。
- lab 中危 104 条构成：`src_only` 75、`member_only` 17、`src_only_member` 5、`ci_recheck_rescued` 7
  （末档是第四通道「大小写不敏感换方式复核」真的在救人、把索引误判高的名字降回中的实证）。

---

## 三、诚实边界（出自 U3 台账 §八，提升未改变这些边界）

1. **检出率未量化**：黑名单外的臆造名只有「末段单词也不存在」才落高危；`config.screens` 型（末段常见词）只落中危。这条边界吃掉多少真病**未证实**。
2. **只发 `.rpyc` 的工程**：判不可并报错的逻辑已实现（与「无 `.rpy`」同分支），未单独造夹具跑。
3. **`.rpyc`-only 模块**（`00db`/`00layeredimage`/`00sshtransition`/`00textshader`）命中时可能落「中（通道不可判）」而非「低」；兜底两档 `doc_only`/`untraced_capped` **未逐项实测**是否真撞上过。
4. **跨版本**：结论只对 8.5.3 成立；换 SDK 须重跑 `--selftest`。「某名字从未存在过」不可证，只能写「8.5.3 不存在」。
5. **未接线**：本工具**未接进 `scripts/pre-push-gates.ps1`**（接线前须先定 `--only-code` 与扫描范围两件事，属未拍板项，交用户）。

---

## 四、复算存证位置

主代理本次提升的过程存证（selftest JSON、沙盒校准 JSON、<RenPySDK> 零写入读数）落**仓库外工作区**
`仓库外工作区\tmp\main-0916-morning\`（可回收区，不进仓库）：`u3-selftest-stdout.json`、
`u3-selftest-promoted.json`、`calib-lab-default.json`、`calib-lab-onlycode.json`。
U3 交付批的原始过程件在 `仓库外工作区\tmp\u3-gate\`（见 U3 台账 §七）。
