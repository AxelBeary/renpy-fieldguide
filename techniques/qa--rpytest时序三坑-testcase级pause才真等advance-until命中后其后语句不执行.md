# rpytest 时序三坑：testcase 级 pause 才真等待、脚本级 pause 被 advance 点掉、advance until 命中后其后语句不再执行

## 适用场景
写 Ren'Py 自动化测试（`renpy.sh <proj> test <suite>`，即 rpytest / testcase 块）时，需要"等一段时间再断言"或"跳到某句台词再做动作/打完成标记"。8.5.3 的 testcase 语法下这三条时序行为反直觉，照日常写剧本的直觉写会**超时**或**断言到陈旧状态**。仅适用于 testcase 自动化测试，不适用于手动跑游戏。

## 做法
1. **要真等待 → 用 testcase 块里的 `pause <秒>`**：写在 `testcase` 块内的 `pause 4.0` 是真延迟——实测该 testcase 总时序 9.426 s 里含这 4 s。**写在剧本/label 里的脚本级 `pause` 不是等待，是一次"交互"**，会被测试的自动推进（`advance`）当对话点掉，达不到"等 N 秒再测动画/回调"的目的。
2. **`advance until "台词"` 命中后，其后的语句不再执行**：完成标记 / 断言 / 探针打点必须写在 `advance until` 的**目标台词之前**。实测反例：把 `RUN1|COMPLETE` 写在目标台词之后 → rpytest 永远等不到这个标记，一路撑到 **241 s 超时**才失败。
3. 因此"跑完某段再记录结果"的正确写法是：`advance until "目标台词"` → 紧接着一行就写完成标记（此时目标台词已显示、其后剧本尚未推进），不要指望标记写在更后面还能被打到。

## 出处
本项目 S 路 2026-09-15 沙盒实测（Ren'Py 8.5.3.26051504）：裁决与原始探针读数见仓库台账 `（未公开的内部台账）`（❓2 tag_transform 回调时序节记 testcase 级 pause 4.0 生效、方法学节记 advance until 后置标记 241 s 超时实例）。官方 test/testcase 语法 [DOC:cli.html]、[DOC:developer_tools.html]。

## 验证状态
✅ 一手实测（8.5.3.26051504 / Windows / 2026-09-15）：testcase 级 `pause` 真等待（时序含 4 s）、脚本级 pause 被 advance 点掉、advance until 后置标记超时（241 s）三条均实跑复现；同批 3 个 testcase 全 PASSED（时序 13.666 s）佐证正常路径。

## 反例
- 拿剧本里的脚本级 `pause` 当"等动画跑完"的等待用 → 被 advance 点掉，等待失效，断言读到动画没跑完的陈旧帧。
- 完成标记 / 断言写在 `advance until "目标台词"` 之后 → 永不触发，测试超时（不是"没断言到"，是整条 suite 卡死到超时）。
- 三条只对 8.5.3 的 rpytest 实测成立；换引擎版本须重跑复测，不得直接外推。

## 升级条件
若攒够"rpytest 自动化测试"主题的多条（时序、输入焦点见姊妹卡、断言口径、teardown 挂起与杀进程），可合并成一组 `qa--rpytest-*` 卡或并进某技能的"自动化测试"库房节；单条时序坑暂以本卡承载。
