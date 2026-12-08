# label_callbacks 做运行时分支埋点，abnormal 参数区分落穿与跳入

## 适用场景

统计"玩家实际走了哪些分支"（验证 testcase 覆盖面、找运行时无人踏足的死枝）；排查"跳错分支"类报障时给每个 label 到达打点取证。静态调用图（reachability_graph.py）查的是结构死角，本条补的是**运行时真实足迹**，两者互补。

## 做法

```renpy
init python:
    def _branch_probe(labelname, abnormal):
        store.branch_log.append((labelname, abnormal))   # 回调内禁交互、禁抛异常
    if _branch_probe not in config.label_callbacks:      # 防重复注册
        config.label_callbacks.append(_branch_probe)
```

回调签名 `(labelname, last_abnormal)`：**True = jump / call / 新 context 进入；False = 上一 label 顺序落穿**。每个 label 执行都触发一次。官方测试框架自己就用它记录到达过的 label（[SDK:renpy/test/testexecution.py:130-131]）——运行时可用性有官方背书。

**替代方案：拿不到 label 回调上下文时，用文件行号反查"我此刻在哪个 label 里"**。通路是三件稳定 API 的组装：`renpy.get_all_labels()` 给出全部 label 名（[SDK:renpy/exports/scriptexports.py]），`renpy.game.script.namemap[名字]` 上能读到该 label 的 `.filename` 与 `.linenumber`（[SDK:renpy/script.py]），当前行号由 `renpy.exports.get_filename_line()` 给；然后**按文件名分桶、桶内按行号降序排，取第一个"行号小于当前行"的那个 label** 即所在 label。表要**惰性建 + 缓存复用**（第一次调用才遍历全部 label，之后查表）。社区一份事件调度器就是这么定位"注册语句自己属于哪个 label"的，并允许作者显式写 label 名覆盖反查结果（lemmasoft tid 46143，附件 `01event_handler.rpy`，本批在本机该附件副本上读到该函数，逻辑与上句一致）。

⚠️ 两条限定：① 本条只做读码转录，本仓**未在 8.5.3 实跑过**这条路；② `renpy.game.script.namemap` 属引擎内部件而非公开契约，跨版本引用前先按 `qa--臆造API名黑名单-写config或renpy前先在SDK-grep.md` 的四通道核名。它是给"属性名魔法"（读 `当前事件的剩余次数`一类语法）当支撑件的，**不构成独立配方**，别单拿它做埋点方案。

## 出处

- [SDK:renpy/execution.py:287-296]（第二参数语义的源码定义："True if there has just been an abnormal transfer of control, like the start of a context, a jump, or a call. (Returns are considered to be normal.)"）
- [SDK:renpy/ast.py:1151-1152]（Label.execute 触发点）；[SDK:renpy/ast.py:2244-2246]（CDS 触发点与 cds_label_callbacks 开关）
- [SDK:renpy/config.py:376-379,1547]（定义与开关默认值）
- [SDK:renpy/test/testexecution.py:130-131]（官方自用先例）
- 沙盒实测（jump/call/落穿三形态）读数原文如下（逐字抄自 C3 探针记录 `c3-raw.md`「实测数据」段 L23-L28，源日志 `game/saves/c-runtime-probe.log` 末轮 L208-L213）：

  ```text
  [C3] label_callback 到达: label=c_cb_entry      abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_jump_target abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_call_target abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_ft_entry   abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_ft_a       abnormal=True  (jump/call/新context)
  [C3] label_callback 到达: label=c_cb_ft_b       abnormal=False (顺序落穿)
  ```

- lemmasoft Cookbook tid 46143「Event Handler with Lexer based controls」+ 附件 `01event_handler.rpy`（帖面无授权声明 → 版权保留，只拆方法、代码一行不搬）——「替代方案」那一段的实现样本出处。本批在本机该附件副本上核到：文件内有个把"文件名 + 行号"反查 label 名的函数，它遍历 `renpy.get_all_labels()`、取 `renpy.game.script.namemap[k]` 上的 `.filename` 与 `.linenumber` 按文件名分桶，桶内按行号**降序**排序后再取第一个行号小于当前行的那个 label；映射表惰性构建、建完复用。

## 验证状态

✅ 沙盒实测（2026-09-09，Ren'Py 8.5.3.26051504）：jump 到达 → True；call 到达 → True；顺序落穿（不 return 落入下一 label）→ False；用例 c3_label_callbacks / c3_label_fallthrough 全 PASS。已收进 renpy-script/references/staging-syntax.md §6。

⚠️ 「替代方案：行号反查 label」（2026-09-23 并入本批 tid 46143 调研）：三件 API 的存在性在本机 8.5.3 源码核到（`get_all_labels` 在 `renpy/exports/scriptexports.py`、`namemap` 节点的 `.filename` / `.linenumber` 在 `renpy/script.py` 自身报错路径上就在用），**分桶降序反查这套组合本仓未实跑**，定级 ⚠️ 存疑（读码级），升 ✅ 需在沙盒跑一次"从任意 python 块反查所在 label 名"的对照。

## 反例

- **menu 选择本身不置 abnormal**：选项块首句 last_abnormal=False（除非选项内首句是 jump）——别拿 abnormal 直接当"玩家做了选择"的信号，要配合选项体内的打点
- 回调内**禁交互、禁抛异常**：在里面 renpy.pause 或 raise 会把主流程带崩
- CDS（自定义 screen 语句）的触发受 `config.cds_label_callbacks` 开关影响（默认 True）——依赖 CDS 埋点前先确认开关
- **必须防重复注册**：init 会多轮执行（读档、回滚越点等），不判重就 append 会重复埋点、日志翻倍
- 打点数据别写进会被存档跟踪的变量还指望它跨存档一致——存档恢复的是存档时刻的足迹，读档前的足迹不会补录（存档语义见 save 卡与 C5 实测）

## 升级条件

与 reachability_graph.py（静态调用图）组成"静态找结构死角、运行时验实际走到"的双口径分支审计流程后，可并入 renpy-deep-scan；届时补一张"静态 vs 运行时对账"卡（口径差异怎么解读）。
