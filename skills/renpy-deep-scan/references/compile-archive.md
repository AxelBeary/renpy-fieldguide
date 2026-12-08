# 编译与存档兼容知识（发布相关，防误判+备忘）

触发条件：扫描遇 .rpyc 编译残留、旧存档读入报错，或临近发布需 add_from/old-game 兼容判断时读。
适用范围：Ren'Py 8.x，锚定 SDK 8.5.3；带 tl 翻译的项目在删除编译残留前尤需注意。
失效条件：编译/存档唯一 ID 机制变更即失效 ｜ 复核到期：绑 SDK 8.5.3。

- **编译机制**：.rpy 在启动时按文件时间戳自动增量编译为 .rpyc，平时无需手动编译；强制全量重编译用 `renpy <basedir> compile`（等价启动器 Force Recompile，打包发行版同样可走自带 python：`python.exe <游戏名>.py <basedir> compile`），或任意命令加全局参数 `--compile`。
- **孤儿 rpyc 会被自动删除**：编译时与 .rpy/_ren.py 同名不匹配的 .rpyc 默认被清理（加 `--keep-orphan-rpyc` 保留）。扫描时见到"无对应 rpy 的 rpyc"属编译残留，不算错误；但若项目带 tl，删除前需确认不是译文同步轮尚未归位的孤立块（机制见 `renpy-vn-translation` 的 translate id 算法）。
- **rpyc 内存有台词/场景唯一 ID，存档靠它定位**：与 tl 的 translate id 是同一套机制。更新版改 .rpy 会导致 ID 变化、旧存档读不了；官方解法是项目目录放 `old-game/`（结构与 game/ 一致，存上一版 .rpyc），编译时以它为底保 ID。扫描发现"旧存档读入报错"类线索时，先想到这个方向。
- **add_from**：`renpy <basedir> add_from` 给所有 call 语句补 from 子句（会改写脚本，含 --compile），官方建议发布前执行，保障改动后的游戏找回 call 返回点。
- **备忘：发布轮技能暂不建**——编译/打包是单命令零决策，撑不起独立技能；待自有项目（如某在制项目）临近首个发布版本时，再建 `renpy-release-build` 技能固化"add_from→old-game→打包→包内验证"全流程。
