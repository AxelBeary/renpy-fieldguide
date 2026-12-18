# JSONDB：官方"开发期注解库"而不是玩家存档——写值过 developer 门，删除/`|=`/嵌套改三条都绕门

> L-RPYC 队 2026-10-10 产出。事实源＝官方 8.5.3 `renpy/common/00db.rpyc`（无 `.rpy`）经 unrpyc 还原（265 行）与 SDK 随附 `00db_ren.py`（明文 264 行）逐行对账，本卡行号两侧同值；消费方 `renpy/common/00speechbubble.rpy`（本就有 `.rpy` 源）作为对照。并行期未跑引擎，行为类结论标 ⚠️/❓。

## 适用场景
- 要给**每一句台词**挂一份可版本化的元数据（气泡朝向/窗口面积/是否 retain），或给每条对话/每个 label 存一份"开发期调参结果"，随脚本一起进 git。
- 判断"该用 persistent / 存档 / JSONDB"哪一个：玩家改了设置要落盘＝persistent；通关进度＝存档；**只有开发者在编辑器里调出来的、要跟着源码提交的**＝JSONDB。
- 排查「bubble.json 没写出来」「正式包里点按钮改气泡直接 RuntimeError」「调了半天参数文件里却是空的」。
- 不适用：读写任意 JSON 文件（走 `renpy.loadable`/`open` 与 `techniques/save--槽位-json-挂点-save-json-callbacks-就地改字典返回值被弃-extra-json-最后覆盖.md`）；跨设备同步（persistent）。气泡外观整套旋钮不在本卡，见 [DOC:bubble.html]。

## 做法
1. **暴露面**：`00db` 是 `init -1200 python:` [SDK:renpy/common/00db_ren.py:27]，所以 `JSONDB` [:100] 与内部 `_JSONDBDict` [:31] 直接进 store，游戏侧一行到位：`define data = JSONDB("data.json", default={"enabled": False})`。**两级结构**：第一级键＝字符串、**只读**（`__setitem__` 直接 raise "The keys of a jsondb may not be set directly." [:236-237]；`__delitem__` [:231-234] 却放行）；第二级是读写字典，`db[key]` **取不存在的键就当场用 `default.copy()` 建一个** [:225-229]。除下标外还转发 `__iter__/__reversed__/keys/values/items/__len__` [:239-255]，`json.dump` 之前拿它当普通映射遍历是安全的。
2. **键从哪来**（这才是"每句话一份"的关键）：用 `renpy.get_translation_identifier()` [SDK:renpy/translation/__init__.py:896] 当第一级键——官方气泡就是这么干的 [SDK:renpy/common/00speechbubble.rpy:209,227]。好处是**换语言键不变**（tlid 由语句位置而非文本决定，与 `techniques/i18n--切语言后配音标识符tlid不变一份音频可跨语言复用.md` 同源机制）；代价是**你在前面插一句台词，后面的 tlid 会整体挪位**，老注解会错挂——所以 JSONDB 文件必须和脚本一起提交、一起 review。另有糖：`db.dialogue` 属性＝`self[get_translation_identifier()]` [:257-259]。
3. **两个脏标记各有分工**（读实现才分得清，文档没写）：`changed` 决定"这个条目要不要被写进文件"，`dirty` 决定"整个文件要不要重写" [:33-40]。存盘在 `at_exit_callbacks` 里注册（退出时才落盘）[SDK:renpy/common/00db_ren.py:191]、[SDK:renpy/config.py:1290]；`save()` 先要求"整机或任一条目 dirty"，再把**只有 `changed` 为真的条目**筛出来序列化 [:210-214]。载入时给每条磁盘记录打 `changed=True, dirty=False` [:202-208]。⇒ 三条推论（全部为读码定案）：① 只读不写＝`db[k]` 自动建的条目 `changed` 为假，**永远不会污染 json**（哪怕屏里每句都读一遍）；② 一旦有任何改动，**磁盘上原有全部条目都会被原样重写一遍**（diff 会变大，别当成误改）；③ 崩溃/强退＝这一轮改动全丢，没有中途 flush。
4. **写入门只拦"赋值"，三条路径绕门**（本卡最要紧的一节）：`check(value)` 干两件事——`config.developer` 为假就 `RuntimeError("A JSONDB can only be modified when config.developer is True.")`，以及 `json.dumps(value)` 试序列化 [:44-53]。但它只在 `__setitem__`/`setdefault`/`update` 里被调用 [:55-61,75-91]。于是：
   - **删除类不查门**：`__delitem__`、`clear()` 不跑 `check` [:63-73]，非开发态一样能删并置脏；
   - **`|=` 不查门**：`__ior__` 只置脏再转给 `dict.__ior__` [:93-97]，C 层合并**不会回调你重写的 `__setitem__`** ⇒ 既绕过 developer 门也绕过 JSON 可序列化校验；
   - **嵌套改不置脏**：`row = db[k]` 之后改 `row["style"]["x"] = 1` 只动到内层普通 dict，顶层 `__setitem__` 没被触发 ⇒ 不报错、不置脏，**退出时静默丢改动**。⇒ 一律写成"整份顶层键赋值"（`db[k]["area"] = 新矩形`），要改嵌套就把内层整块取出来复制、改完再赋回顶层。
5. **落盘位置＝`config.gamedir`，读盘位置＝文件覆盖层**：`save()` 用 `os.path.join(config.gamedir, self.fn)` 先写 `.new` 再改名 [:216-222]，而读取走 `renpy.loadable`/`renpy.open_file` [:196-200]（可命中归档）。⇒ 它是**给源码目录写注解**的机制：打包后的只读分发、以及 gamedir 不可写的平台都写不动；文件一旦被塞进 archive，"松文件写回 gamedir 优先于归档内副本"的两侧分叉要自己防（⚠️ 覆盖层优先级本批未核）。构造必须发生在 init 期，否则 `raise Exception("JSONDBs can only be created during init.")` [:170-171] ⇒ **别用 `default` 建带 db 的对象**（⚠️ 未实测）。
6. **消费面样板（bubble.json 就是这套的实例）**：`bubble.db_filename = "bubble.json"` [SDK:renpy/common/00speechbubble.rpy:42]、`db = None` [:75]，**惰性开库**——只有第一个 `_open_db=True`（默认）的 `BubbleCharacter` 构造时才 `db = JSONDB(db_filename)` [:122-140]，且强制要求角色带 image tag [:131-132]。之后每句话把 `db[tlid]` 的行**叠在 tag 默认值之上**（`for k, v in db[tlid].items()` 覆盖 `bubble.tag_properties[image_tag]`）[:251-255]，读 `clear_retain` 决定是否清 retain [:209-214]。写侧全在开发态编辑器里：`CycleBubbleProperty`/`ToggleClearRetain`/`SetWindowArea` 三个 Action 用 `db[tlid]["properties"|"clear_retain"|"area"] = ...` 并在撤销路径上 `del` [:269-343]，屏 `_bubble_editor` 仅在 `config.developer` 且 `bubble.active` 时进 `always_shown_screens` [:397-406]、[SDK:renpy/common/00keymap.rpy:56,492]、[SDK:renpy/common/_developer/developer.rpym:76-79]。引擎自带的 `bubble.character` 显式 `_open_db=False`（演示角色不开库）[:375-381] ⇒ **想整套不用 JSONDB，就把 db 关掉**，气泡外观照用 `define bubble.properties = {...}`（官方模板形状 [SDK:gui/game/screens.rpy:1472-1499]，值里放 `Transform`/样式属性）。
7. 文档锚注意：`00db` 的 docstring 写的是 `:doc: jsondb` [:102]，但8.5.3 的 113 页与 8.6.2 的 117 页官方文档**都没有 `jsondb.html`**（8.6.2 四通道复核 0/0/0/0），JSONDB 条目实际在 `python.html` ⇒ 引用一律写 [DOC:python.html]，别照源码里那个 `:doc:` 目标去造一个不存在的页名锚（本批锚点闸会直接判 DOC_MISSING）。

## 出处
- 一手：unrpyc 还原 `00db.rpyc` ↔ SDK 随附 `00db_ren.py` 明文逐行对账（行号同值，差异仅注释/许可头）；还原明文留仓库外工作区不进仓库。`00speechbubble.rpy` 本就有源，直接读 [SDK:renpy/common/00speechbubble.rpy]。
- 官方：[DOC:python.html]（JSONDB 类条目）、[DOC:bubble.html]（气泡面）。
- 仓库既有：`docs/facts/deep-customization-map.md` §JSONDB 行（口径正确但只一句"只能开发态改"，无门与脏标记的拆解）；`techniques/i18n--切语言后配音标识符tlid不变…`（tlid 稳定性）。

## 验证状态
- ✅ 一手读码：两级结构与只读第一级、tlid 作键、`changed`/`dirty` 分工与载入打标记、`at_exit` 落盘、gamedir 写/覆盖层读、init 期构造守卫、四条绕门路径（删除、`|=`、嵌套改）、BubbleCharacter 惰性开库与 `_open_db=False`、开发态编辑器三 Action 与屏挂载。
- 🔁 两路独立实证：unrpyc 还原 ↔ 随附 `_ren.py`；`00db` 与消费方 `00speechbubble.rpy` 两侧互证（写入形状与读取形状对得上）。
- ⚠️ 存疑（未实测）：`|=` 与嵌套改的静默行为、非开发态 `del` 真的把文件改了、`default` 期构造撞 init 守卫、归档与松文件的优先级分叉。
- ❓ 未证实：并行期禁跑引擎，本卡零实跑读数；本机 `<SDK>` 全树**没有一个 `bubble.json` 落盘**（只读到代码里的文件名常量），故"退出一写"的真实 diff 未取证。

## 反例
- **别把 JSONDB 当玩家进度存**：正式包 `config.developer` 为假，写值直接 RuntimeError [:45-46]；docstring 自己也说玩家数据请用 persistent/存档 [:110-112]。给玩家"每句话调朝向"这类运行时需求只能自建（persistent + 自己的 json 挂点）。
- 别以为"能写文件"＝"改了就一定落盘"：嵌套改不置脏（第 4 条第 3 项）、崩溃不经 `at_exit`（第 3 条③），两种表现都是"我改了但 json 里没变"，报错为零。
- 别用 `db[k] = v` 建条目（第 1 条 raise），也别只靠 `keys()` 判断"这句话调过没有"——**读一下就建内存条目**，要用 `"x" in db[tlid]` 查具体字段（官方编辑器正是这么判的 [SDK:renpy/common/00speechbubble.rpy:274,334]）。
- 别在需要"运行时才决定的朝向"时把答案写进 JSONDB：JSONDB 是**编译期/开发期注解**，改了要重跑开发者路径并退出才落盘，玩家侧看不到也改不动。
- 别把 `bubble.properties` 的值当作被校验对象来信任：开发期那段"必须可 JSON 序列化"的自检写的是 `for i in v`，当 `v` 是 dict（官方模板形状）时迭代到的是**键名**，值里的 `Transform` 一律不被检 [SDK:renpy/common/00speechbubble.rpy:398-403] ⇒ 校验实际是空转，真正会炸的是运行期 `save()`（第 4 条门内那次 `json.dumps` 只查顶层赋值）。⚠️ 读码结论，未实测。
- 什么时候别用本卡：数据量大/要查询排序（走 `docs/facts/persistence-api-facts.md` 那条 persistent 路线）。

## 升级条件
- 主代理收口实机三夹具：①开发态改一行→退出，取 json diff 证明"全量条目重写"；②正式模式（`config.developer` 假）下分别试 `db[k]["a"]=1`、`del`、`|=`、嵌套改，取四种真实报错/静默形态，把第 4 条与"⚠️ 存疑"升 ✅；③`_open_db=False` 与不带 image tag 的构造，取 raise 文本。
- 若实机确认"`|=`/嵌套改静默丢"成立，把这三条做成自建静态检查（扫 `JSONDB` 变量上的 `|=`、`del`、二级下标赋值），登记进 `skills/renpy-deep-scan` 只读扫描面；同时请主代理在 `docs/facts/persistence-api-facts.md` 与本卡之间定唯一事实源（本卡=机制与坑，facts=选型判据），避免双写。
- 核一次文件覆盖层优先级（归档 vs gamedir 松文件）后，把第 5 条的 ⚠️ 定案。
