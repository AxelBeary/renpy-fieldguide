# 存档签名 savetoken：本机自生成 ECDSA 密钥签 log 字节，异机档判未知签名弹警告，外发存档须 config.save_token_keys 预信任公钥

## 适用场景

- 要给玩家讲清"为什么我 A 机的存档拷到 B 机打开会弹未知/可疑存档的警告"。
- 作者是同一人：要把**测试存档/剧情跳读档/翻译对照档**分发给协作者或自己另一台机器，且**不希望对方每次被警告拦**。
- 排查"读档直接失败/被拒"时要先分清**是签名校验没过，还是脚本结构变了导致回滚找不到停点**——这两类故障现象像、根因不同层。
- 不适用：内容补丁"装没装"（那是打包层，见 `techniques/save--内容补丁装没装用文件是否参与编译表达-init三档建位覆盖对账-build-archive-classify出独立封包.md`）；persistent 迁移（见同族 persistent 卡）。

## 做法

先认清 savetoken 管什么：**它管"这份存档/persistent 的字节是不是被受信任密钥写出来的"（完整性/防篡改提示），不是内容门禁、也不是防作弊。**

1. **签的是 `log` 件**。一个标准存档是 zip，内含 `log`（序列化的游戏态）与 `signatures`。写入时 `signatures = renpy.savetoken.sign_data(log)`；persistent 落盘同理（`dumps + zlib.compress + sign_data(data)`）。
2. **密钥每台机器自生成**。首次运行在该游戏的 `saves/<game>/tokens/security_keys.txt` 里生成一对 ECDSA（曲线 NIST256p）私/公钥；私钥用于签、公钥用于验。所以"A 机造的档"在 B 机验不到本机公钥 → 判未知。
3. **加载校验短路顺序**（`check_load(log, signature)`）：`token_dir is None` 或 无 signing_keys 或 Web(emscripten) → 直接放过；`verify_data` 命中受信任公钥 → 放过；否则弹 `gui.UNKNOWN_TOKEN` 问用户，用户放行再问 `gui.TRUST_TOKEN` 决定是否把该公钥追加进本机 `verifying_keys`（写回 `security_keys.txt`）。
4. **persistent 校验**（`check_persistent`）：升级期 `should_upgrade` 为真时一律放过（不误伤老格式档），否则必须验过。
5. **作者外发不报警的正解 = `config.save_token_keys`**（一个受信任公钥列表）：
   - 在**能签的那台机器**控制台跑 `print(renpy.get_save_token_keys())`，从 `log.txt` 取回公钥串（base64）。
   - 把它填进 `config.save_token_keys`（**必须用 `define` 或写在 `python early` 块**）。之后所有装了这份配置的游戏都会信任用对应私钥签的档。
   - ⚠️ 只能填**公钥（verifying key）**；填了私钥会抛"In config.save_token_keys, the signing key … but the verifying key … is required"。
6. **老档补签是自动的**：`should_upgrade` 驱动 `upgrade_savefile()` 给没有 `signatures` 件的旧档追加签名（保 atime/mtime），首次跑一遍即完成。

## 出处

- `[SDK:renpy/savetoken.py:81-96]`（`sign_data`）、`:99-121`（`verify_data`）、`:141-186`（`check_load` 短路 + UNKNOWN_TOKEN/TRUST_TOKEN 弹窗）、`:188-199`（`check_persistent`）、`:202-219`（`create_token`，NIST256p）、`:221-239`（`upgrade_savefile`）、`:290-353`（`init_tokens`：save_directory None→should_upgrade、token_dir=path_to_saves "tokens"、处理 config.save_token_keys）、`:368-383`（`get_save_token_keys`）。
- `[SDK:renpy/loadsave.py:128]`（zip 写 `signatures=sign_data(self.log)`）、`:622-625`（`load()` 先 `check_load`）。
- `[SDK:renpy/persistent.py:480-484]`（persistent 写入含 `sign_data`）。
- `[SDK:renpy/config.py:1366]`（`save_token_keys = []`）。
- `[DOC:config.html]`（`config.save_token_keys` 原文："a list of keys that the game will trust when loading a save file … allow the game's creator to distribute save files … without displaying a warning"；`print(renpy.get_save_token_keys())` 取钥；"must be set with a define statement, or in a python early block"）。
- 收敛总表见 `docs/facts/persistence-api-facts.md` §三、§六 S7。

## 验证状态

- ✅ 一手（源码级，8.5.3）：签 log 件、密钥本机自生成、check_load 四级短路、get_save_token_keys、save_token_keys 只收公钥否则抛错——逐处读到。
- ✅ 一手（官方文档明文）：save_token_keys 用途与 define/python-early 载体约束、"作者分发不报警"定位。
- ⚠️ 未实测：异机加载未签名/异签档的**实际弹窗文案与用户放行后的行为**；`should_upgrade` 首轮自动补签的端到端。并行期禁跑引擎，待主代理收口坐实。
- ❓ 未证实：签名是否在任何路径下**硬拒**合法但换机的档（源码看是"问用户"而非直接拒；除 persistent 侧 `check_persistent` 在非升级期会直接返回 None 使 load 失败）——persistent 换机加载后果未测。

## 反例

- **把 savetoken 当内容门禁/防作弊**：它只判"字节是不是受信任密钥写的"，改不改得出错乱内容它不管；要"没装则字节不存在"用打包分类（内容补丁卡）。
- **把私钥填进 `config.save_token_keys`**：只认公钥，填私钥直接抛配置错误。
- **`define config.save_token_keys` 写成 `default`**：与 persistent_callback 同理，须早于运行期校验；用 define/python early。
- **误把"读档失败"都怪签名**：老档读不进的常见真因是脚本结构变了、回滚找不到停点（`config.load_failed_label`/"Perhaps the script changed in an incompatible way?"）——先分层判据，再看是不是 `check_load` 返回了 False。
- **指望删 `security_keys.txt` 绕过警告**：会重新生成新密钥、历史签名的档反而更验不过（本批未实测该后果，别赌）。
- **拿它校验"补丁装没装"**：正交层，见持久域事实卡 §3.4。

## 升级条件

- 沙盒两机/两 `save_directory` 对照跑：A 签 B 载，记录 UNKNOWN_TOKEN/TRUST_TOKEN 实际触发与放行后 `verifying_keys` 是否落盘，把 ⚠️ 升 ✅。
- 补一格 `config.save_token_keys` 预信任前后的读档对照，坐实"作者分发不报警"。
- 与 `ship-gate`（发布前内容卫生）对表：分发档与密钥管理是否需要在发布检查单里列一项"外发存档公钥已进 save_token_keys"。
