# -*- coding: utf-8 -*-
"""诊断两个编译错误：directxtk12 包含路径、I18N.hpp 行号错位。"""
import io
import os
import glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "REFramework", "src")

print("=========== 1. directxtk12 包含路径 ===========")
for p in ["mods/BackBufferRenderer.hpp", "REFramework.hpp"]:
    fp = os.path.join(SRC, p)
    s = io.open(fp, encoding="utf-8", errors="replace").read()
    print("---", p, "---")
    for i, l in enumerate(s.splitlines(), 1):
        if "directxtk" in l.lower() or "SimpleMath" in l or "GraphicsMemory" in l:
            print("  %3d %s" % (i, l.strip()[:140]))

print()
print("=========== 2. I18N.hpp 真实内容 ===========")
IH = os.path.join(SRC, "I18N.hpp")
st = os.stat(IH)
print("size=%d mtime=%s" % (st.st_size, st.st_mtime))
raw = io.open(IH, "rb").read()
print("BOM:", raw[:3] == b"\xef\xbb\xbf", "| CRLF:", b"\r\n" in raw, "| 裸 CR:",
      raw.count(b"\r") != raw.count(b"\r\n"))
print("字节行数(\\n):", raw.count(b"\n"))
text = raw.decode("utf-8-sig", errors="replace")
lines = text.splitlines()
print("splitlines 行数:", len(lines))
for i in (24, 25, 26, 31, 32, 33, 86, 87, 88, 94, 95, 96):
    if i <= len(lines):
        print("  %3d| %s" % (i, lines[i - 1]))

print()
print("=========== 3. 是否存在同名 I18N.hpp ===========")
for p in glob.glob(os.path.join(ROOT, "**", "I18N.hpp"), recursive=True):
    print("  ", p.replace(ROOT, "."), os.path.getsize(p))

print()
print("=========== 4. 是否启用 unity build ===========")
for name in ["CMakeLists.txt", "cmake.toml"]:
    fp = os.path.join(ROOT, "REFramework", name)
    if os.path.isfile(fp):
        s = io.open(fp, encoding="utf-8", errors="replace").read()
        for i, l in enumerate(s.splitlines(), 1):
            if "UNITY" in l.upper() or "utf-8" in l.lower() or "/utf" in l.lower():
                print("  %s:%d %s" % (name, i, l.strip()[:140]))
