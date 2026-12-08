# 槽位 JSON 挂点：save_json_callbacks 就地改字典、返回值被弃、extra_json 最后覆盖，读回走 slot_json/FileJson

## 适用场景

- 要在**存档界面**显示自定义元数据：章节名、玩家名、游玩时长、结局标记、难度、封面副标题——而**不反序列化整份存档**。
- 要给"继续游戏/读档"界面喂一份人类可读的副信息，或给外部工具（存档清单、统计）一个不碰 pickle 的读取面。
- 排查"我明明在回调里写了字段，读出来 JSON 里却没有"。
- 不适用：什么值会进存档本体（归 `techniques/save--define-与对象字段修改都不进存档只有-default-与顶层赋值进.md`，那是 `log` 件）；跨机分发不报警（归同族存档签名卡）。

## 做法

一个标准存档 zip 里有个独立的 `json` 件（元数据），与真身 `log` 分开。往它写自定义字段的**唯一挂点**就是 `config.save_json_callbacks`。

1. **引擎先塞 5 个保留键**（写死在 `renpy.save()` 里）：`_save_name`（＝`extra_info`）、`_renpy_version`（`list(version_tuple)`）、`_version`（`config.version`）、`_game_runtime`、`_ctime`。`_` 开头的键是引擎自用，回调别改。
2. **回调遍历就地改**：紧随其后 `for i in config.save_json_callbacks: i(json)`。
   - 🔴 **返回值被丢弃**（没有 `json = i(json)`）——回调必须**直接改传进来的那个 dict**，写 `return d` 无效。
   - 只能写 JSON 兼容类型（数/字符串/bool/None/list/dict）。
3. **`extra_json` 最后覆盖**：回调跑完才 `if extra_json is not None: json.update(extra_json)`。⇒ **同键名优先级：引擎默认键 < 各回调 < `extra_json`**（extra_json 用 `renpy.save(..., extra_json={...})` 传入，keyword-only）。
4. **注册**：`config.save_json_callbacks` 是列表，官方在 `init python:` 里 `config.save_json_callbacks.append(fn)`。
5. **读回**（两条面）：
   - `renpy.slot_json(slot)` → 整个元数据 dict（**含自定义字段**；读回是 `RevertableDict`；空槽返回 None）。
   - 屏函数 `FileJson(name, key)` → `key=None` 回整 dict，`key="yourfield"` 回该字段（存档存在但无该键回 `missing`）。注意 `FileSaveName` 只是 `FileJson(..., "_save_name")` 的封装，读不到自定义字段。
6. **触发时机**：回调只在 `renpy.save()` 内被遍历（含自动存档路径，因其最终也进 `save()`）。⚠️ 未实测 autosave 是否总带上你的回调，别把它当"每帧同步的外部状态"。

最小骨架：
```renpy
init python:
    def _save_extra(d):
        d["player"] = player_name          # 就地改，不 return
        d["chapter"] = current_chapter
    config.save_json_callbacks.append(_save_extra)

# 读回（存档界面里）
# text "[ FileJson(slot, 'chapter', missing='?') ]"
```

## 出处

- `[SDK:renpy/loadsave.py:205-211]`（5 个默认键构造）、`:213-214`（`for i in config.save_json_callbacks: i(json)`——**无返回值接收**）、`:216-219`（extra_json.update 后 json_dumps）、`:135`（`save` 签名含 `extra_json`）、`:560-581`（`slot_json`）、`:720-762`（`wrap_json`→RevertableDict）。
- `[SDK:renpy/config.py:532]`（`save_json_callbacks = []`）。
- `[SDK:renpy/common/00action_file.rpy:280-321]`（`FileJson` 读 `renpy.slot_json`、默认键清单、`key=None` 回整 dict）、`:324-332`（`FileSaveName`＝`FileJson(..., "_save_name")`）。
- `[DOC:config.html]`（`save_json_callbacks` 原文："Each callback is called with a Python dictionary that will eventually be saved … should modify that dictionary"；`_-prefixed keys … should not be changed`；`init python` append 样例；"FileJson(slot) and renpy.slot_json(slot) will recover the state of the d dict … at the moment the game was saved"）。
- `[DOC:save_load_rollback.html]`（`renpy.slot_json` 返回字段清单含自定义字段）。
- 收敛总表见 `docs/facts/persistence-api-facts.md` §二 2.4、§六 S4。

## 验证状态

- ✅ 一手（源码级，8.5.3）：5 默认键、回调遍历不接返回值、extra_json 最后 update、slot_json/FileJson 读回路径、FileSaveName 只封装 _save_name——逐处读到。
- ✅ 一手（官方文档明文）：回调就地改、`_` 键勿动、JSON 兼容类型、读回语义。
- ⚠️ 未实测：autosave 路径是否总触发回调；回调抛异常时对存档写入的影响（源码看是 `for i: i(json)` 无 try，异常会冒到 `save()`——未跑引擎坐实）。

## 反例

- **回调 `return` 新 dict**：引擎不接返回值，`json` 仍是原对象，自定义字段永远进不了槽位——这是本域头号静默坑（S4）。正确写法是就地 `d[k]=v`、不 return。
- **改 `_save_name`/`_ctime` 等 `_` 前缀引擎键**：官方明写勿动；要显示章节名走 extra_info 或自建键名。
- **指望 `FileJson` 能读到 `FileSaveName` 那层的字段**：`FileSaveName` 只读 `_save_name`；自定义字段得用 `FileJson(name, "yourfield")` 或 `renpy.slot_json`。
- **塞不可 JSON 序列化的值**（对象/tuple 混 set）：`json_dumps` 阶段出问题；只放数/串/bool/None/list/dict。
- **把它当存档内容用**：槽位 JSON 是**元数据**，改它不改游戏态；真状态在 `log` 件（归 define 卡与 loadsave）。
- **想同名覆盖 extra_json 与回调**：`extra_json` 最后 update 会盖掉回调写的同键——键名冲突时记牢这个次序。

## 升级条件

- 沙盒实测"回调 return vs 就地改"两格的读回差异，坐实 S4；补"回调抛异常 → save 是否失败"的对照。
- 与既有 `save--list_saved_games…` 卡对表：`list_saved_games` 的 `extra_info` 就是从这份 JSON 的 `_save_name` 读的，两卡可互指一次读档目录全景。
- 若官方给 `renpy.save` 增补"元数据合并策略"参数，本卡"extra_json 最后覆盖"次序随之改写（判据：读该版 `loadsave.save` 签名与 json 组装段）。
