# -*- coding: utf-8 -*-
"""词典一致性测试：
   1) 用与 src/I18N.cpp 完全相同的规则解析 zh-CN.txt（转义还原逻辑复刻）
   2) 与 Lua 词典的键集合比对，确保两层文案不漂移
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(BASE, "dist", "reframework", "lang", "zh-CN.txt")
LUA = os.path.join(BASE, "dist", "reframework", "autorun", "zh_cn_dict.lua")


def unescape(s: str) -> str:
    """复刻 I18N.cpp 的 unescape：\\n \\t \\\\ 以及 \\X -> X"""
    out = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            if nxt == "n":
                out.append("\n"); i += 2
            elif nxt == "t":
                out.append("\t"); i += 2
            elif nxt == "\\":
                out.append("\\"); i += 2
            else:
                out.append(nxt); i += 2
        else:
            out.append(s[i]); i += 1
    return "".join(out)


def parse_tsv(path):
    d = {}
    with open(path, "r", encoding="utf-8", newline="") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.endswith("\r"):
                line = line[:-1]
            if not line or line[0] == "#":
                continue
            tab = line.find("\t")
            if tab == -1:
                continue
            k = unescape(line[:tab])
            v = unescape(line[tab + 1:])
            if k:
                d[k] = v
    return d


def parse_lua(path):
    d = {}
    pat = re.compile(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)",\s*$')
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            m = pat.match(line.rstrip("\n"))
            if m:
                d[unescape(m.group(1))] = unescape(m.group(2))
    return d


def main():
    tsv = parse_tsv(TSV)
    lua = parse_lua(LUA)
    print("TSV 条目:", len(tsv))
    print("LUA 条目:", len(lua))

    ok = True
    if len(tsv) != len(lua):
        print("FAIL 条目数不一致"); ok = False
    else:
        print("PASS 条目数一致")

    if tsv == lua:
        print("PASS 两层词典内容完全一致")
    else:
        ok = False
        print("FAIL 内容存在差异:")
        for k in list(set(tsv) ^ set(lua))[:10]:
            print("   key diff:", repr(k))
        for k in set(tsv) & set(lua):
            if tsv[k] != lua[k]:
                print("   val diff:", repr(k), repr(tsv[k]), repr(lua[k]))

    # 关键条目抽查
    checks = {
        "Configuration": "配置",
        "Enabled": "启用",
        "Script Generated UI": "脚本生成界面",
        "Light power on zones: %i\n": "通电光照区域数: %i\n",
        "Go into your Windows Graphics settings and disable \"Hardware-accelerated GPU scheduling\"":
            "请到 Windows 图形设置中关闭「硬件加速 GPU 调度」",
    }
    for k, expect in checks.items():
        got = tsv.get(k)
        if got == expect:
            print("PASS 转义还原正确: %r" % (k[:46],))
        else:
            ok = False
            print("FAIL 转义还原: %r -> %r (期望 %r)" % (k[:46], got, expect))

    # 格式化占位符必须保留
    bad = [k for k in tsv if re.search(r"%[0-9]*[sdifuzxpX]", k)
           and not re.search(r"%[0-9]*[sdifuzxpX]", tsv[k])]
    if bad:
        ok = False
        print("FAIL 以下条目丢失了格式化占位符:", bad[:10])
    else:
        print("PASS 所有格式化占位符均完整保留")

    print("\nRESULT:", "ALL PASS" if ok else "HAS FAILURES")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
