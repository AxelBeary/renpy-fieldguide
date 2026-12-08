#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reachability_graph.py —— Ren'Py 静态调用图 / label 可达性分析工具（C4 腿 1）。

官方 lint 不检查 label 可达性（2026-09-09 批已对 113 页官方文档全库 grep 核实），
本工具补这个盲区：对工程 game 目录做只读静态分析，建 label 调用图，报出：
  不可达 label / 孤儿 label / 死分支（menu 选项指向无出路 label）/
  入口清单 / 动态跳转警告 / 解析警告（带 文件:行号）。

用法：
  python reachability_graph.py <game目录|工程根|.rpy文件> [选项]
选项：
  --exclude <段名>      追加排除目录（按相对路径的任一段匹配；可多次）
  --include-tl          不排除 tl/ 翻译目录（默认排除）
  --with-edges          JSON 里附带全部边（默认只带节点与发现项）
  --no-fail             有发现也退出 0（默认：有 unreachable 或死分支退出 2）
  --version             版本

输出契约：
  结果 JSON 走 stdout，过程日志走 stderr；顶层必有 "ok"；
  参数/路径错误 -> {"ok": false, "error": "..."} 且退出码 1（防假绿灯）；
  正常完成退出码 0（干净）/ 2（有发现）；默认只报告，绝不修改任何被分析文件。

退出码可做 CI 门禁：0=全可达且无死分支；2=有不可达 label 或死分支；1=工具自身错误。

已知局限（详见 README.md）：
  - jump/call expression 与 renpy.jump(变量) 等动态跳转的目标无法静态解析，
    记入 dynamic_jumps 警告；unreachable 结论仅基于静态边，可能高估不可达数。
  - 解析为行级启发式（缩进递归下降），跨行字符串续行、罕见语法可能解析偏差。
  - tl/ 翻译目录默认排除；.rpyc 不扫。

许可证：MIT。作者：2026-09-09 批 C 队 C4 腿 1（工具开发员）。
"""

import argparse
import json
import re
import sys
from pathlib import Path

VERSION = "1.0.0"
TOOL = "reachability_graph.py"

# ---------------- 正则（label 名支持点号，如 a5_h.who；排除按钮的 label "..." 属性） ----------------
RE_LABEL = re.compile(
    r"^label\s+([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*)\s*(\([^)]*\))?\s*(hide\s*)?:\s*$")
RE_MENU = re.compile(r"^menu(\s+[A-Za-z_][A-Za-z0-9_.]*)?\s*:\s*$")
RE_IF = re.compile(r"^if\s+(.+?):\s*$")
RE_ELIF = re.compile(r"^elif\s+(.+?):\s*$")
RE_ELSE = re.compile(r"^else\s*:\s*$")
RE_WHILE = re.compile(r"^while\s+.+?:\s*$")
RE_FOR = re.compile(r"^for\s+.+?:\s*$")
RE_SCREEN = re.compile(r"^screen\s+[A-Za-z_]\w*")
RE_PY_BLOCK = re.compile(r"^(init\b|python\b)")
RE_TESTSUITE = re.compile(r"^(testsuite|testcase)\b")
RE_JUMP_CALL = re.compile(
    r"^(jump|call)\s+(screen\s+|expression\s+|expr\s+)?([A-Za-z_][A-Za-z0-9_.]*)?")
RE_RETURN = re.compile(r"^return\b")
RE_MENU_ITEM = re.compile(r"^([\'\"])(.*?)\1\s*(if\s+.+?)?\s*:\s*$")
RE_MENU_CAPTION = re.compile(r"^([\'\"]).*\1\s*$")
RE_MENU_SET = re.compile(r"^set\s+")
RE_DOLLAR = re.compile(r"^\$\s*")
# renpy.*("lit")：字面量目标
RE_RENPY_LIT = re.compile(
    r"\brenpy\.(jump_out_of_context|call_in_new_context|call_replay|jump|call)"
    r"\(\s*([\'\"])([A-Za-z_][A-Za-z0-9_.]*)\2")
# renpy.*(非字面量)：动态引用
RE_RENPY_DYN = re.compile(
    r"\brenpy\.(jump_out_of_context|call_in_new_context|call_replay|jump|call)"
    r"\(\s*([^\'\"\s)][^()]*)\)")
RE_JUMP_LIT = re.compile(r"\bJump\s*\(\s*([\'\"])([A-Za-z_][A-Za-z0-9_.]*)\1")
RE_JUMP_DYN = re.compile(r"\bJump\s*\(\s*([^\'\"\s)\[][^()]*)\)")
RE_REPLAY_LIT = re.compile(r"\bReplay\s*\(\s*([\'\"])([A-Za-z_][A-Za-z0-9_.]*)\1")
RE_RUN_JUMP = re.compile(r"\brun\s+Jump\s*\(\s*([\'\"])([A-Za-z_][A-Za-z0-9_.]*)\1")
RE_STR_LIT_ID = re.compile(r"([\'\"])([A-Za-z_][A-Za-z0-9_.]*)\1")
RE_CONFIG_LINE = re.compile(r"\bconfig\.[\w.]+\s*(=|\+=|\bappend\b|\badd\b)|^\s*config\.")
RE_SAY_LINE = re.compile(r"^[A-Za-z_][\w.]*\s+[\"']")
RE_CALLISH = re.compile(r"^(\$|define\b|default\b|[A-Za-z_][\w.]*\s*\()")


def strip_code(line):
    """去字符串内容与注释，供结构判断（借鉴 renpy_check.py 的做法）。"""
    s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', line)
    s = re.sub(r"'(?:[^'\\]|\\.)*'", "''", s)
    idx = s.find("#")
    if idx >= 0:
        s = s[:idx]
    return s.strip()


class Node:
    __slots__ = ("kind", "lineno", "raw", "code", "payload", "children")

    def __init__(self, kind, lineno, raw, code, payload=None):
        self.kind = kind          # label/menu/menu_item/menu_caption/menu_set/if/while/for/
                                  # screen/python/testcase_block/flow/dollar/stmt/block
        self.lineno = lineno
        self.raw = raw
        self.code = code
        self.payload = payload or {}
        self.children = []


def parse_children(lines, i, end, parent_indent, fname, warns, in_menu=False):
    """解析 (parent_indent, 下一个块) 之间的兄弟节点序列。返回 (nodes, next_i)。"""
    nodes = []
    body_indent = None
    while i < end:
        ind = lines[i][3]
        if ind <= parent_indent:
            break
        if body_indent is None:
            body_indent = ind
        if ind < body_indent:
            warns.append({"file": fname, "line": lines[i][0], "level": "warn",
                          "message": f"缩进比块体浅但深于父级（{ind} < {body_indent}），按块结束处理"})
            break
        node, i = parse_one(lines, i, end, body_indent, fname, warns, in_menu)
        nodes.append(node)
    return nodes, i


def parse_one(lines, i, end, ind, fname, warns, in_menu):
    lineno, raw, code, _ = lines[i]

    m = RE_LABEL.match(code)
    if m:
        node = Node("label", lineno, raw, code,
                    {"name": m.group(1), "params": (m.group(2) or "").strip()})
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
        return node, i

    if RE_MENU.match(code):
        node = Node("menu", lineno, raw, code, {"name": (code[4:].strip().rstrip(":").strip() or None)})
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns, in_menu=True)
        return node, i

    m = RE_IF.match(code)
    if m:
        branches = []
        body, i = parse_children(lines, i + 1, end, ind, fname, warns, in_menu)
        branches.append((m.group(1).strip(), body))
        while i < end and lines[i][3] == ind:
            m2 = RE_ELIF.match(lines[i][2])
            if m2:
                body2, i = parse_children(lines, i + 1, end, ind, fname, warns, in_menu)
                branches.append((m2.group(1).strip(), body2))
                continue
            if RE_ELSE.match(lines[i][2]):
                body2, i = parse_children(lines, i + 1, end, ind, fname, warns, in_menu)
                branches.append((None, body2))
                continue
            break
        return Node("if", lineno, raw, code, {"branches": branches}), i

    if RE_WHILE.match(code) or RE_FOR.match(code):
        node = Node("while" if RE_WHILE.match(code) else "for", lineno, raw, code)
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
        return node, i

    if RE_SCREEN.match(code):
        node = Node("screen", lineno, raw, code)
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
        return node, i

    if RE_PY_BLOCK.match(code) and code.endswith(":"):
        node = Node("python", lineno, raw, code, {"init": code.startswith("init") or "early" in code})
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
        return node, i

    if RE_TESTSUITE.match(code) and code.endswith(":"):
        node = Node("testcase_block", lineno, raw, code)
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
        return node, i

    m = RE_JUMP_CALL.match(code)
    if m:
        op, kw, target = m.group(1), m.group(2), m.group(3)
        if kw and kw.strip() == "screen":
            return Node("stmt", lineno, raw, code), i + 1          # call screen xxx -> 非 label 调用
        if kw or not target:                                       # expression 关键字，或目标非标识符
            return Node("flow", lineno, raw, code, {"op": op + "_expr"}), i + 1
        return Node("flow", lineno, raw, code, {"op": op, "target": target}), i + 1

    if RE_RETURN.match(code):
        return Node("flow", lineno, raw, code, {"op": "return"}), i + 1

    if RE_DOLLAR.match(code):
        return Node("dollar", lineno, raw, code), i + 1

    if in_menu and raw.strip()[:1] in ("'", '"'):
        m2 = RE_MENU_ITEM.match(raw.strip())
        if m2:
            node = Node("menu_item", lineno, raw, code,
                        {"caption": m2.group(2), "cond": (m2.group(3) or "").strip() or None})
            node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
            return node, i
        if RE_MENU_CAPTION.match(raw.strip()):
            return Node("menu_caption", lineno, raw, code), i + 1
    if in_menu and RE_MENU_SET.match(code):
        return Node("menu_set", lineno, raw, code), i + 1

    if code.endswith(":"):                                          # transform/style/image/ATL 块等
        node = Node("block", lineno, raw, code)
        node.children, i = parse_children(lines, i + 1, end, ind, fname, warns)
        return node, i

    return Node("stmt", lineno, raw, code), i + 1


def parse_text(text, fname, warns):
    lines = []
    for idx, raw in enumerate(text.splitlines(), 1):
        code = strip_code(raw)
        if not code:
            continue
        lines.append((idx, raw, code, len(raw) - len(raw.lstrip(" "))))
    nodes, _ = parse_children(lines, 0, len(lines), -1, fname, warns)
    return nodes


# ---------------- 顺序流判定：序列执行完后流是否"活着"（能落出块尾） ----------------

def stmt_alive(n):
    k = n.kind
    if k == "flow":
        return n.payload["op"] in ("call", "call_expr")
    if k == "dollar":
        return "renpy.jump(" not in n.raw
    if k == "if":
        branches = n.payload["branches"]
        if not any(c is None for c, _ in branches):
            return True                      # 无 else：条件可假，流可落出
        return any(seq_alive(b) for _, b in branches)
    if k == "menu":
        items = [c for c in n.children if c.kind == "menu_item"]
        if not items:
            return True                      # 无真选项（lint 域），保守视为活
        return any(seq_alive(it.children) for it in items)
    if k == "label":
        return seq_alive(n.children)         # 嵌套 label 块尾
    return True                              # python/while/for/stmt/block/... 保守视为活


def seq_alive(nodes):
    for n in nodes:
        if not stmt_alive(n):
            return False
    return True


# ---------------- 分析器 ----------------

class Analyzer:
    def __init__(self):
        self.labels = {}       # name -> {file,line,has_return,static_out,dynamic_out,fallthrough,in_edges}
        self.edges = []        # {from,to,type,file,line}
        self.seeds = []        # {label,kind,file,line}
        self.menu_choices = [] # {file,menu_line,menu_name,choice_line,caption,targets}
        self.dynamics = []     # {kind,file,line,code}
        self.unresolved = []   # {kind,file,line,code}
        self.warnings = []
        self.files = []        # (path, rel, is_testcases)
        self.excluded = []
        self._current_label = None

    # ---- pass A：登记 label 节点 ----
    def register(self, nodes, fname):
        for n in nodes:
            if n.kind == "label":
                name = n.payload["name"]
                if name in self.labels:
                    old = self.labels[name]
                    self.warnings.append({
                        "file": fname, "line": n.lineno, "level": "error",
                        "message": f"label '{name}' 重复定义（Ren'Py 解析期报错；上次 {old['file']}:{old['line']}，本工具取第一个定义）"})
                else:
                    self.labels[name] = {"file": fname, "line": n.lineno, "has_return": False,
                                         "static_out": False, "dynamic_out": False,
                                         "fallthrough": [], "in_edges": 0}
                self.register(n.children, fname)

    # ---- 边与种子 ----
    def add_edge(self, src, dst, typ, fname, line):
        self.edges.append({"from": src, "to": dst, "type": typ, "file": fname, "line": line})
        info = self.labels.get(dst)
        if info is not None:
            info["in_edges"] += 1
        si = self.labels.get(src)
        if si is not None and typ != "fallthrough":
            si["static_out"] = True

    def _add_fallthrough(self, src, dst, fname, line):
        self.edges.append({"from": src, "to": dst, "type": "fallthrough",
                           "file": fname, "line": line})
        info = self.labels.get(dst)
        if info is not None:
            info["in_edges"] += 1
        si = self.labels.get(src)
        if si is not None:
            si["fallthrough"].append(dst)

    def add_seed(self, name, kind, fname, line):
        self.seeds.append({"label": name, "kind": kind, "file": fname, "line": line})

    def record_dynamic(self, kind, fname, line, code):
        self.dynamics.append({"kind": kind, "file": fname, "line": line, "code": code.strip()})
        info = self.labels.get(self._current_label) if self._current_label else None
        if info is not None:
            info["dynamic_out"] = True

    def record_unresolved(self, kind, fname, line, code):
        self.unresolved.append({"kind": kind, "file": fname, "line": line, "code": code.strip()})

    # ---- pass B：收集边/种子（需要 label 全集已登记） ----
    def collect(self, nodes, fname, is_tc):
        label_seq = []
        for n in nodes:
            if n.kind == "label":
                label_seq.append(n)
                self._body(n.payload["name"], n.children, fname)
            elif n.kind == "screen":
                self._scan_screen(n, fname)
            elif n.kind == "python":
                self._scan_generic(n, fname)
            elif n.kind == "testcase_block" and is_tc:
                self._scan_testcase(n, fname)
            # 其余顶层块无 label 流；config 引用走 pass C
        # 顶层落穿：文件序相邻 label（中间的 screen/init 等非流块不阻断顺序流）
        for a, b in zip(label_seq, label_seq[1:]):
            if seq_alive(a.children):
                self._add_fallthrough(a.payload["name"], b.payload["name"], fname, b.lineno)

    def _body(self, label, nodes, fname):
        self._current_label = label
        for i, n in enumerate(nodes):
            if n.kind == "label":
                sub = n.payload["name"]
                if seq_alive(nodes[:i]):
                    self._add_fallthrough(label, sub, fname, n.lineno)
                self._body(sub, n.children, fname)
                self._current_label = label
            elif n.kind == "menu":
                self._menu(label, n, fname)
            elif n.kind == "if":
                for _, body in n.payload["branches"]:
                    self._body(label, body, fname)
            elif n.kind in ("while", "for"):
                self._body(label, n.children, fname)
            elif n.kind == "flow":
                op = n.payload["op"]
                if op == "return":
                    li = self.labels.get(label)
                    if li is not None:
                        li["has_return"] = True
                elif op == "jump_expr" or op == "call_expr":
                    self.record_dynamic(op, fname, n.lineno, n.raw)
                else:
                    tgt = n.payload["target"]
                    self.add_edge(label, tgt, op, fname, n.lineno)
            elif n.kind in ("dollar", "stmt", "block", "python"):
                self._scan_renpy_in_node(n, label, fname, in_label=True)
                for c in n.children:
                    self._scan_renpy_tree(c, label, fname)

    def _menu(self, label, n, fname):
        def walk(children):
            for c in children:
                if c.kind == "menu_item":
                    targets = []
                    self._collect_static_jumps(c.children, targets)
                    self._body(label, c.children, fname)      # 选项体内出边照记
                    self.menu_choices.append({
                        "file": fname, "menu_line": n.lineno, "menu_name": n.payload.get("name"),
                        "choice_line": c.lineno, "caption": c.payload["caption"],
                        "targets": targets})
                elif c.kind == "if":
                    for _, body in c.payload["branches"]:
                        walk(body)
        walk(n.children)

    def _collect_static_jumps(self, nodes, out):
        for n in nodes:
            if n.kind == "flow" and n.payload["op"] == "jump":
                out.append(n.payload["target"])
            for c in n.children:
                self._collect_static_jumps(c, out)
            if n.kind == "if":
                for _, body in n.payload["branches"]:
                    self._collect_static_jumps(body, out)

    def _scan_renpy_tree(self, n, label, fname):
        self._scan_renpy_in_node(n, label, fname, in_label=True)
        for c in n.children:
            self._scan_renpy_tree(c, label, fname)

    def _scan_renpy_in_node(self, n, label, fname, in_label):
        if n.kind == "flow":
            return
        for m in RE_RENPY_LIT.finditer(n.raw):
            api, target = m.group(1), m.group(3)
            if in_label and label:
                typ = "py_jump" if "jump" in api else "py_call"
                self.add_edge(label, target, typ, fname, n.lineno)
            else:
                self.add_seed(target, "renpy_api", fname, n.lineno)
        for m in RE_RENPY_DYN.finditer(n.raw):
            self.record_unresolved(f"renpy.{m.group(1)}(动态参数)", fname, n.lineno, n.raw)
            if in_label and label and "jump" in m.group(1):
                li = self.labels.get(label)
                if li is not None:
                    li["dynamic_out"] = True

    def _scan_screen(self, n, fname):
        def walk(node):
            for m in RE_JUMP_LIT.finditer(node.raw):
                self.add_seed(m.group(2), "screen_action", fname, node.lineno)
            for m in RE_JUMP_DYN.finditer(node.raw):
                self.record_unresolved("Jump(动态参数)", fname, node.lineno, node.raw)
            for m in RE_REPLAY_LIT.finditer(node.raw):
                self.add_seed(m.group(2), "replay", fname, node.lineno)
            for m in RE_RENPY_LIT.finditer(node.raw):
                self.add_seed(m.group(3), "renpy_api", fname, node.lineno)
            for c in node.children:
                walk(c)
        walk(n)

    def _scan_generic(self, n, fname):
        def walk(node):
            for m in RE_RENPY_LIT.finditer(node.raw):
                self.add_seed(m.group(3), "renpy_api", fname, node.lineno)
            for m in RE_RENPY_DYN.finditer(node.raw):
                self.record_unresolved(f"renpy.{m.group(1)}(动态参数)", fname, node.lineno, node.raw)
            for m in RE_JUMP_LIT.finditer(node.raw):
                self.add_seed(m.group(2), "screen_action", fname, node.lineno)
            for m in RE_REPLAY_LIT.finditer(node.raw):
                self.add_seed(m.group(2), "replay", fname, node.lineno)
            for c in node.children:
                walk(c)
        walk(n)

    def _scan_testcase(self, n, fname):
        def walk(node):
            m = RE_RUN_JUMP.search(node.raw)
            if m:
                self.add_seed(m.group(2), "testcase", fname, node.lineno)
            for m2 in RE_RENPY_LIT.finditer(node.raw):
                self.add_seed(m2.group(3), "renpy_api", fname, node.lineno)
            for c in node.children:
                walk(c)
        walk(n)

    # ---- pass C：字符串引用识别（启发式，保守方向：多算可达） ----
    # 行内字符串字面量精确命中已知 label 名 -> 假定入口。两类：
    #   config.* 赋值/append 行（回调注册） -> config_reference
    #   其他调用形态行（$ / define / default / 标识符(...)，如官方 tutorial 的
    #   Tutorial("label名", ...) 数据驱动入口） -> assumed_entry
    # say 台词/菜单选项行排除，防台词文本恰好同名误 seed。
    def scan_configs(self, fname, text):
        for idx, raw in enumerate(text.splitlines(), 1):
            st = raw.strip()
            if not st or st[:1] in ("'", '"') or RE_SAY_LINE.match(st):
                continue                      # 裸 say / 角色台词行不扫
            code = strip_code(raw)
            if not code:
                continue
            is_config = bool(RE_CONFIG_LINE.search(code))
            if not is_config and not RE_CALLISH.match(code):
                continue
            kind = "config_reference" if is_config else "assumed_entry"
            for m in RE_STR_LIT_ID.finditer(raw):
                lit = m.group(2)
                if lit in self.labels:
                    self.add_seed(lit, kind, fname, idx)

    # ---- 图分析 ----
    def analyze(self):
        seed_names = set()
        for s in self.seeds:
            if s["label"] in self.labels:
                seed_names.add(s["label"])
            else:
                self.warnings.append({
                    "file": s["file"], "line": s["line"], "level": "error",
                    "message": f"入口引用的 label '{s['label']}' 不存在（kind={s['kind']}）"})
        if "start" in self.labels:
            seed_names.add("start")
            self.add_seed("start", "start", self.labels["start"]["file"], self.labels["start"]["line"])
        else:
            self.warnings.append({
                "file": "-", "line": 0, "level": "warn",
                "message": "未找到 label start（可达性种子仅由 testcase/config/screen 引用构成）"})

        succ = {}
        for e in self.edges:
            succ.setdefault(e["from"], set()).add(e["to"])
        reachable = set()
        stack = sorted(seed_names)
        while stack:
            cur = stack.pop()
            if cur in reachable:
                continue
            reachable.add(cur)
            for t in succ.get(cur, ()):
                if t not in reachable:
                    stack.append(t)

        unreachable = []
        orphans = []
        for name in sorted(self.labels):
            info = self.labels[name]
            if name not in reachable:
                if info["in_edges"] == 0 and name not in seed_names:
                    orphans.append(name)
                    unreachable.append({"name": name, "file": info["file"], "line": info["line"],
                                        "reason": "孤儿：无任何入边且非入口"})
                else:
                    unreachable.append({"name": name, "file": info["file"], "line": info["line"],
                                        "reason": f"入边 {info['in_edges']} 条，但来源均不可达"})

        dead = []
        for mc in self.menu_choices:
            if not mc["targets"]:
                continue
            no_exit = [t for t in mc["targets"] if t in self.labels and not self._has_exit(t, set())]
            if mc["targets"] and len(no_exit) == len(mc["targets"]):
                dead.append(mc)

        return seed_names, reachable, unreachable, orphans, dead

    def _has_exit(self, name, seen):
        if name in seen:
            return True
        seen.add(name)
        info = self.labels.get(name)
        if info is None:
            return True
        if info["has_return"] or info["static_out"] or info["dynamic_out"]:
            return True
        if info["fallthrough"]:
            return self._has_exit(info["fallthrough"][0], seen)
        return False


# ---------------- 主流程 ----------------

class JsonArgParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps({"ok": False, "error": f"参数错误: {message}"}, ensure_ascii=False))
        sys.exit(1)


def resolve_game_root(p):
    if p.is_file():
        return p, "file"
    if p.is_dir():
        if p.name == "game":
            return p, "dir"
        g = p / "game"
        if g.is_dir():
            return g, "dir"
        return p, "dir_no_game_sub"
    return None, "missing"


def collect_rpy_files(root, mode, exclude_segs):
    files, excluded = [], []
    if mode == "file":
        return [root], []
    for f in sorted(root.rglob("*.rpy")):
        rel_parts = f.relative_to(root).parts
        if any(seg in exclude_segs for seg in rel_parts):
            excluded.append(f.relative_to(root).as_posix())
        else:
            files.append(f)
    return files, excluded


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    ap = JsonArgParser(prog=TOOL, add_help=True,
                       description="Ren'Py 静态调用图 / label 可达性分析（JSON stdout / 日志 stderr）")
    ap.add_argument("target", help="game 目录 / 工程根 / .rpy 文件")
    ap.add_argument("--exclude", action="append", default=[], metavar="段名",
                    help="追加排除目录（按相对路径段匹配，可多次）")
    ap.add_argument("--include-tl", action="store_true", help="不排除 tl/ 翻译目录")
    ap.add_argument("--with-edges", action="store_true", help="JSON 附带全部边")
    ap.add_argument("--no-fail", action="store_true", help="有发现也退出 0")
    ap.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")
    args = ap.parse_args(argv)

    def fail(msg):
        print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
        return 1

    target = Path(args.target)
    if not target.exists():
        return fail(f"路径不存在: {args.target}（防假绿灯：目录打错时不得静默返回 0 个问题）")
    root, mode = resolve_game_root(target)
    if root is None:
        return fail(f"路径不存在: {args.target}")

    exclude_segs = set()
    if not args.include_tl:
        exclude_segs.add("tl")
    for x in args.exclude:
        exclude_segs.add(x)

    files, excluded = collect_rpy_files(root, mode, exclude_segs)
    print(f"[reachability] 分析目标: {root}（mode={mode}）", file=sys.stderr)
    print(f"[reachability] .rpy 文件: {len(files)} 个，排除 {len(excluded)} 个", file=sys.stderr)

    az = Analyzer()
    texts = {}
    for f in files:
        fname = f.relative_to(root).as_posix() if mode != "file" else f.name
        try:
            texts[fname] = f.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            try:
                texts[fname] = f.read_text(encoding="gb18030")
                print(f"[reachability] 非 UTF-8，已按 GB18030 兜底读取: {fname}", file=sys.stderr)
            except Exception as e:
                az.warnings.append({"file": fname, "line": 0, "level": "error",
                                    "message": f"无法读取文件（既非 UTF-8 也非 GB18030）: {e}"})
        except Exception as e:
            az.warnings.append({"file": fname, "line": 0, "level": "error",
                                "message": f"无法读取文件: {e}"})

    # pass A：登记节点；testcase 文件判定：文件名 testcases* 或顶层含 testcase_block（
    # 队伍前缀命名规则下 testcase 文件不一定叫 testcases*.rpy，内容判定更本质）
    for fname in texts:
        nodes = parse_text(texts[fname], fname, az.warnings)
        az.register(nodes, fname)
        texts[fname] = (texts[fname], nodes)
        is_tc = fname.startswith("testcases") or any(n.kind == "testcase_block" for n in nodes)
        az.files.append((fname, is_tc))

    # pass B：边与种子
    for fname, is_tc in az.files:
        _, nodes = texts[fname]
        az.collect(nodes, fname, is_tc)
        az.scan_configs(fname, texts[fname][0])

    seed_names, reachable, unreachable, orphans, dead = az.analyze()

    labels_out = []
    for name, info in sorted(az.labels.items(), key=lambda kv: (kv[1]["file"], kv[1]["line"])):
        labels_out.append({"name": name, "file": info["file"], "line": info["line"],
                           "is_entry": name in seed_names, "in_edges": info["in_edges"],
                           "reachable": name in reachable})

    result = {
        "ok": True,
        "tool": TOOL,
        "version": VERSION,
        "project": str(root),
        "counts": {
            "files_scanned": len(az.files), "files_excluded": len(excluded),
            "labels": len(az.labels), "entries": len(seed_names), "edges": len(az.edges),
            "reachable": len(reachable & set(az.labels)),
            "unreachable": len(unreachable), "orphans": len(orphans),
            "dead_branches": len(dead), "dynamic_jumps": len(az.dynamics),
            "unresolved_references": len(az.unresolved), "warnings": len(az.warnings),
        },
        "excluded_files": excluded,
        "caveats": (["存在动态跳转（jump/call expression 或 renpy.jump 动态参数），"
                     "静态图无法覆盖其目标；unreachable 结论仅基于静态边，可能高估不可达数量。"
                    ] if az.dynamics else []),
        "entries": az.seeds,
        "unreachable": unreachable,
        "orphans": [{"name": n} for n in orphans],
        "dead_branches": [
            {"file": d["file"], "menu_line": d["menu_line"], "menu_name": d["menu_name"],
             "choice_line": d["choice_line"], "caption": d["caption"], "targets": d["targets"],
             "note": "menu 选项 jump 指向的 label 无任何出路（无 jump/call/return/动态跳转，"
                     "且落穿链最终掉出文件尾）"}
            for d in dead],
        "dynamic_jumps": az.dynamics,
        "unresolved_references": az.unresolved,
        "warnings": az.warnings,
        "labels": labels_out,
    }
    if args.with_edges:
        result["edges"] = az.edges

    has_findings = bool(unreachable or dead)
    if not args.no_fail and has_findings:
        code = 2
    else:
        code = 0
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"[reachability] label {len(az.labels)} / 边 {len(az.edges)} / 入口 {len(seed_names)}；"
          f"不可达 {len(unreachable)}（孤儿 {len(orphans)}）、死分支 {len(dead)}、"
          f"动态跳转 {len(az.dynamics)}、警告 {len(az.warnings)} -> 退出码 {code}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
