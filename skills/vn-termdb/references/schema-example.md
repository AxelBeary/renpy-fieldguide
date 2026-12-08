# 条目完整样例（termdb.yaml）

触发条件：要新建或改一条术语，拿不准 `forms` 紧凑式与多变体式怎么选、`inflections`/`bad_forms`/`log` 怎么写，或要用到 `deprecated` 状态时，来这份抄带注释的完整实例。
适用范围：termdb.yaml 的单条目结构；字段字典与状态语义对照见技能根 schema.md，本文件只给一份带内联注释的整条目样例（含 `deprecated` 语义：check 豁免、gen_whitelist 过滤出白名单）。
失效条件：schema 字段增删、或 `deprecated`/`inflections` 的处理逻辑变更时失效 ｜ 复核到期：绑 SDK 8.5.3 ｜ 180 天

```yaml
- id: gangore            # 永不变的编号
  zh: 冈格尔
  type: mech             # character/mech/voice/speaker/world/org/ui/player/method/whitelist
  status: redline        # redline/locked/pending/deprecated（deprecated=已废止，check 豁免、gen_whitelist 过滤出白名单）
  note: >                # 人话口径（短）
    三档机关，禁互改。
  forms:
    en:                  # 单一写法用紧凑式
      - text: Gangore
        scope: 官方名——A线/名册/介绍场景
      - text: Ganger
        scope: 便名——B线旁白专用
    ru: [Гангор]         # 无变体时一行搞定
  inflections:           # 可选：变格/活用形，一并进豁免名单
    ru: [Гангора, Гангором]
  bad_forms:             # 可选：已拍板错字，仅供防回退
    - lang: en
      text: Ganggel
      note: 错字，已修
  log:
    - 2026-08-24 拍板确认为三档机关
```
