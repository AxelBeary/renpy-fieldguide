# 无头 Edge `--dump-dom` 过 Cloudflare bot 规则；需人工过勾的站改用 CDP 长驻实例

## 适用场景

调研第三方工具/站点时，`Invoke-WebRequest` / `curl` 返回 403 或"请稍候…"，而**同一 URL 用浏览器能打开**。
典型是 Cloudflare 的 bot 规则（lemmasoft 版块与帖子、BOOTH 店铺页、Codeberg raw 端点等）。
也适用于"必须登录/必须过一次人机验证才能看"的站点批量取正文与批量下包。

## 做法

**先分清是哪一层拦的**，三种通道的能力不同（实测分层）：

| 通道 | 能过 bot 规则 | 能过 JS 质询 | 能过交互式勾选框 |
|---|---|---|---|
| `Invoke-WebRequest`（换浏览器 UA 也没用） | ❌ | ❌ |  |
| **无头 Edge `--headless=new --dump-dom`** | ✅ | 多数 ✅ | ❌ |
| 可见 Edge + CDP 远程调试端口 | ✅ | ✅ | ✅（人工点一次） |

根因是 **TLS/客户端指纹**，与 UA 字符串无关。无头 Edge 与桌面 Edge 同一套网络栈，所以 bot 规则层通常直接放行。

**取料验收硬判据（2026-09-13 B4 批实证，每次取料必做）**：

- **每次取料前做正文特征串验收**：命中页特有的短语/结构（如帖子标题、楼容器 id、已知楼层内容）才算成功，否则整批重跑或换通道。
- **禁用 `bytes > N` / 固定尺寸作成功判据**：Cloudflare 质询页本身就是几 KB～几十 KB 的完整 HTML——实测 `viewtopic` 28 条请求返回体**清一色 28,783 B**（`仓库外工作区\archive\evidence-tmp-rescue-20261119\lsoft-pass6-bodies.log`），字节数全部"达标"，实为 28/28 全拿的质询页；同日 pass7 改走登录长驻 CDP 实例一次取成 ⇒ **同一站两条通道结果相反，通道能力非恒定，不得凭上次能过就免验收**。

```powershell
# 通道一：无头取渲染后 DOM
& $edge --headless=new --disable-gpu --user-data-dir="<临时profile>" `
    --virtual-time-budget=20000 --dump-dom $url 2>$null | Out-String   # 必须管道捕获
```

```powershell
# 通道二：可见实例 + CDP（需要人工过一次勾选框时用）
& $edge --user-data-dir="<固定profile>" --remote-debugging-port=9222 --remote-allow-origins=* $url1 $url2
Invoke-RestMethod "http://<CDP端点>/json/new?<urlencoded>" -Method Put   # 开标签
# 取正文：对该 tab 的 webSocketDebuggerUrl 发 Runtime.evaluate
#   expression = document.documentElement.outerHTML, returnByValue = $true
# 免确认下载：浏览器级 WS 发 Browser.setDownloadBehavior {behavior='allow'; downloadPath='<目录>'}
```

四个实测细节：

1. **必须管道捕获 stdout**。`1>file` 重定向实测得到 0 字节
2. **必须先 `[Console]::OutputEncoding = UTF8`**，否则日文/中文按 GBK 解码成全乱码（设 `PYTHONIOENCODING` 无效）
3. **交互式质询的凭证常是会话级 cookie**：可见实例干净关闭后 itch/lemmasoft 的凭证丢失（BOOTH、PyPI 的 `cf_clearance`
   是持久 cookie，能留）。所以**过完勾不要关窗口**，改用 CDP 驱动它
4. **`--user-data-dir` 决定实例归属**：不指定会并入已在跑的 Edge 实例，参数被忽略、窗口开到你日常 profile 里

## 出处

- ✅ 本项目 2026-09-10 实测（D 路人手取料批次）。lemmasoft `viewforum.php?f=51` 与 BOOTH 店铺页：
  `Invoke-WebRequest` 403，无头 Edge 200；itch `game-assets/*` 列表与 reddit wiki：无头 Edge 吃质询，
  可见 Edge + 人工过一次勾选框后 CDP 取到正文（85 KB / 455 KB）
- ✅ 同批：`Browser.setDownloadBehavior` 免掉 Edge 新 profile 的"保留/放弃"确认，人工点击的 15 个包
  （210 MB）直接落到指定收件夹
- ⚠️ 未用 `dumpbin` 核实过"bot 规则看 TLS 指纹"的机制层判定，属现象级结论：换 UA 无效、换浏览器内核有效是实测的
- 本仓既有卡 `tooling--混淆包与-net-程序集的免工具只读逆向取证法.md` 同属"不装东西也能取证"一族

## 验证状态

✅ 一手实测。2026-09-10，Windows，Edge 152.0.4191.66。同一 URL 三通道对照结果可重现：
`Invoke-WebRequest`（含伪浏览器 UA）对 lemmasoft 版块页 / BOOTH 店铺页 / itch `game-assets/*`
一律 403；无头 Edge `--dump-dom` 对前两者返回 200 真实正文（28,630 / 134,496 字符），
对 itch 列表页返回"请稍候…"；可见 Edge + CDP 在人工过一次勾选框后取到 85,741 字符真实列表。
下载侧 `Browser.setDownloadBehavior` 一次调用即免掉确认弹窗，15 个包直接落到指定目录。
## 反例

- **不要**把"机器 403"一律归因成"必须人工浏览器"。实测本批 12 条人工项里，**只有 2 条真需要人工点**
  （Turnstile 勾选框），其余是 bot 规则层，无头即可
- **不要**为了省事代用户点人机验证框。那是站点明确要求人做的动作，越界且会让取到的数据失去可信度
- **不要**用 `--headless`（旧版）或 `--dump-dom` 去取需要登录态的页：新 profile 没有你的 cookie
- **不要**指望抓 Codeberg/Gitea **仓库首页 HTML** 拿 README：正文是 htmx 懒加载，初始 `<article>` 只有一句提示条。
  改走 `https://codeberg.org/api/v1/repos/<owner>/<repo>/raw/<file>`（实测可用，而 `/raw/branch/main/` 路径会 504）
- **不要**把无头 Edge 的 `--dump-dom` 结果当"页面可达"的证据：域名已死时它会返回 **Chromium 自己的错误页**
  （实测 320 KB、`<title>` 是域名本身）。必须回看正文特征串再下结论
- **不要**用返回体大小判取料成功：2026-09-13 实测无头通道 28/28 全拿同尺寸质询页（28,783 B），
  任何 `bytes > N` 阈值都会把它记成成功——见上方「取料验收硬判据」（同族病已并入
  `docs/facts/powershell-silent-failure-pitfalls.md` 假绿灯族）

## 升级条件

已备齐"分层判据 + 两通道命令 + 四个细节 + 五条反例"，若再补进**定时/批量取料的脚本骨架**
（清单驱动的 fetch-many），应升格为 `renpy-ecosystem-survey` 技能的一节，或独立成
`web-fetch-bypass-bot-rules` 技能；届时把本卡的命令段迁走，只留坑与判据。
