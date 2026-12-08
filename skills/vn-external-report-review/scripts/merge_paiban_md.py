# -*- coding: utf-8 -*-
"""
merge_paiban_md.py — 七语（多语）全量拍板材料汇编工具

来源：2026-09-01 海风友别外部报告批（总纲＋七语队列草稿 431→515 条拼装交付）。

约定：
  - 每语一份队列草稿 _queue_draft_<lang>.md（由汇编子代理从核验报告/裁决书提取，七字段格式）
  - 总纲 _header_*.md 由主代理撰写（总览表/先裁事项/待复核标记）
  - 本工具按语言顺序拼装，草稿内标题自动降一级（避免与总纲 H1 打架，代码块内不动）
  - 输出存项目内 artifacts 目录并告知用户路径（2026-09-02 起不交付桌面）
  - 条目销账后：改草稿源文件→重跑本工具重生成主文件（不要在主文件上手补）

用法：
  python merge_paiban_md.py --base <artifacts批次目录> --header <总纲文件名> --langs en,es,fr,th,ko,pt,ru --out <输出文件名>
"""
import argparse, pathlib, re, sys

sys.stdout.reconfigure(encoding="utf-8")
CN_NUM = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]


def demote(text: str) -> str:
    """草稿内标题降一级；代码块内不动。"""
    out, in_fence = [], False
    for ln in text.split("\n"):
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(ln)
            continue
        if not in_fence and re.match(r"^#{1,5}\s", ln):
            ln = "#" + ln
        out.append(ln)
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="artifacts 批次目录")
    ap.add_argument("--header", required=True, help="总纲文件名（位于 base 下）")
    ap.add_argument("--langs", required=True, help="逗号分隔语言码，拼装顺序")
    ap.add_argument("--titles", default="", help="可选：lang=显示名 逗号分隔（缺省用语言码）")
    ap.add_argument("--out", required=True, help="输出主文件名（写入 base 下）")
    a = ap.parse_args()

    base = pathlib.Path(a.base)
    langs = [x.strip() for x in a.langs.split(",") if x.strip()]
    titles = {}
    for kv in a.titles.split(","):
        if "=" in kv:
            k, v = kv.split("=", 1)
            titles[k.strip()] = v.strip()

    parts = [(base / a.header).read_text(encoding="utf-8")]
    for i, lang in enumerate(langs):
        draft = base / f"_queue_draft_{lang}.md"
        if not draft.exists():
            print(f"⚠ 缺草稿，跳过: {draft.name}")
            continue
        title = titles.get(lang, lang)
        parts.append(f"\n\n# 第{CN_NUM[i]}部分·{title}\n\n")
        parts.append(demote(draft.read_text(encoding="utf-8")))

    out = base / a.out
    text = "".join(parts)
    out.write_text(text, encoding="utf-8")
    print("written:", out, len(text), "chars")


if __name__ == "__main__":
    main()
