# -*- coding: utf-8 -*-
"""
gen_chushai_wordlist.py — 外部网页 AI 初筛用「锁定词表」生成工具

来源：2026-09-02 海风友别初筛提示词包更新（替代 08-30 手写快照）。
原则：机器名单不手写（vn-termdb）——先跑 vn-termdb 的 gen_whitelist.py 得 whitelist.json，
再用本工具转成初筛提示词「统一附加补丁」第 2 条可整体粘贴的分语清单。
每次使用初筛通道前现跑一遍，不用陈旧快照。

用法：
  python gen_chushai_wordlist.py --whitelist <tools/out/whitelist.json> --out <锁定词表-初筛用.txt>
"""
import argparse, datetime, json, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")

# 语言码→显示名（新语言在此登记即可，未登记的用语言码原样）
LANG_NAMES = {
    "en": "英语", "ru": "俄语", "es": "西班牙语", "fr": "法语",
    "th": "泰语", "ko": "韩语", "pt_BR": "巴西葡萄牙语", "ja": "日语",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--whitelist", required=True, help="gen_whitelist.py 输出的 whitelist.json")
    ap.add_argument("--out", required=True, help="输出词表 txt 路径")
    ap.add_argument("--order", default="", help="可选：语言顺序（逗号分隔），缺省按 json 内顺序")
    a = ap.parse_args()

    d = json.loads(pathlib.Path(a.whitelist).read_text(encoding="utf-8"))
    w = d["whitelist"]
    order = [x.strip() for x in a.order.split(",") if x.strip()] or list(w.keys())

    today = datetime.date.today().isoformat()
    parts = [
        f"# 锁定词表（初筛用，{today} 从 termdb 经 gen_whitelist.py 现跑重生成）",
        "用法：对应语言提示词的「统一附加补丁」第 2 条清单位置整体粘贴本节。",
        "清单内的词形/拼写/称呼/机关均为项目定案，外部网页 AI 不得报为问题。",
        "标点与排印定案（不在此表、同样不得报）见附加补丁第 5 条。",
        "",
    ]
    for lang in order:
        items = w.get(lang, [])
        seen, texts = set(), []
        for it in items:
            t = it["text"].strip()
            if t and t not in seen:
                seen.add(t)
                texts.append(t)
        texts.sort(key=len, reverse=True)  # 长词组在前，与既有格式一致
        name = LANG_NAMES.get(lang, lang)
        parts.append(f"## {name}（{len(texts)} 条）")
        parts.append("、".join(texts))
        parts.append("")
        print(name, len(texts), "条")

    pathlib.Path(a.out).write_text("\n".join(parts), encoding="utf-8")
    print("written:", a.out)


if __name__ == "__main__":
    main()
