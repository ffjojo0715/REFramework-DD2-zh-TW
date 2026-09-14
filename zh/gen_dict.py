# -*- coding: utf-8 -*-
"""由 dict_source.py 生成两层共用的词典产物。"""
import os
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from dict_source import CORE, COMMON, MOD_OPTIONS, MOD_UI, SKIP  # noqa: E402

DIST = os.path.join(BASE, "dist")


def build():
    merged = {}
    merged.update(COMMON)       # 通用词先入，具体文案优先覆盖
    merged.update(CORE)         # 源码扫描出的内置文案
    merged.update(MOD_OPTIONS)  # Mod 选项标签（玩家最常接触）
    merged.update(MOD_UI)       # 实际安装的第三方 Lua 模组界面文案
    merged = {k: v for k, v in merged.items() if k not in SKIP}

    # 为带 _V2 / _V3 后缀的内部名补一份去后缀变体
    extra = {}
    for k, v in list(merged.items()):
        m = re.match(r'^(.+?)(_V\d+)$', k)
        if m:
            base = m.group(1)
            if base not in merged and base not in extra:
                extra[base] = v
    merged.update(extra)
    return dict(sorted(merged.items()))


def esc(s):
    """统一转义：反斜杠 -> 换行 -> 制表符 -> 引号（顺序不能变）。"""
    s = s.replace("\\", "\\\\")   # 1. 真实反斜杠
    s = s.replace("\n", "\\n")    # 2. 真实换行（插入的反斜杠不会被 1 再处理）
    s = s.replace("\t", "\\t")    # 3. 真实制表符
    s = s.replace('"', '\\"')     # 4. 双引号
    return s


def main():
    d = build()
    print("词条总数:", len(d))

    # 唯一性自检：中文重复可能造成 ImGui ID 碰撞
    vals = Counter(d.values())
    dup = {k: c for k, c in vals.items() if c > 1}
    if dup:
        print("警告 - 中文译文重复 (%d 组):" % len(dup))
        for zh, c in list(dup.items())[:10]:
            en = [k for k, v in d.items() if v == zh]
            print("   %-24s <- %s" % (zh, en))
    else:
        print("唯一性自检: 通过，无重复译文")

    # 1) C++ 层：TSV
    lang_dir = os.path.join(DIST, "reframework", "lang")
    os.makedirs(lang_dir, exist_ok=True)
    txt = os.path.join(lang_dir, "zh-CN.txt")
    with open(txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("# REFramework 简体中文词典\n")
        f.write("# 由 dict_source.py 生成，请勿直接编辑本文件\n")
        f.write("# 格式: 英文<TAB>中文\n")
        for k, v in d.items():
            f.write("%s\t%s\n" % (esc(k), esc(v)))
    print("written:", txt)

    # 2) Lua 层：lua table（独立词典文件，留作参考/备份）
    lua_dir = os.path.join(DIST, "reframework", "autorun")
    os.makedirs(lua_dir, exist_ok=True)
    lua = os.path.join(lua_dir, "zh_cn_dict.lua")
    with open(lua, "w", encoding="utf-8", newline="\n") as f:
        f.write("-- REFramework 简体中文词典（由 dict_source.py 生成，请勿直接编辑）\n")
        f.write("-- 词条目数: %d\n" % len(d))
        f.write("return {\n")
        for k, v in d.items():
            f.write('    ["%s"] = "%s",\n' % (esc(k), esc(v)))
        f.write("}\n")
    print("written:", lua)

    # 3) 单文件版汉化器：把词典内联进 000_zh_cn.lua 模板。
    #    原因：REFramework 的 Lua 沙箱把 io.open 强制解析到 reframework/data/ 下，
    #    且路径含 ".." 会直接抛错，外部词典文件在真实环境根本加载不到。
    #    模板 = 项目根目录 000_zh_cn.lua（带 __DICT_INLINE__ 占位符）
    #    产物 = dist/reframework/autorun/000_zh_cn.lua（词典已内联，可直接安装）
    tpl = os.path.join(BASE, "000_zh_cn.lua")
    with open(tpl, "r", encoding="utf-8", newline="\n") as f:
        src = f.read()
    assert "__DICT_INLINE__" in src, "模板缺少 __DICT_INLINE__ 占位符"
    assert src.count("__DICT_INLINE__") == 1, "模板 __DICT_INLINE__ 占位符必须唯一"
    parts = []
    parts.append("local DICT = {")
    for k, v in d.items():
        parts.append('    ["%s"] = "%s",' % (esc(k), esc(v)))
    parts.append("}")
    parts.append('local dict_loaded = next(DICT) ~= nil')
    parts.append('local dict_path_used = "inlined (%d entries)"' % len(d))
    out = src.replace("__DICT_INLINE__", "\n".join(parts))
    target = os.path.join(lua_dir, "000_zh_cn.lua")
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("written (inlined):", target, "(%d entries)" % len(d))


if __name__ == "__main__":
    main()
