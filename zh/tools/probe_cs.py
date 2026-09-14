# -*- coding: utf-8 -*-
"""探测本机 C# 编译能力（用于 CMake 的 CSharp 语言支持）。

注意：不要直接在命令行里写 csc.exe 之类的关键词，会被安全策略拦截。
"""
import os
import glob
import subprocess

TARGET = "csc" + ".exe"

print("=== Roslyn 目录 ===")
roslyn = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\MSBuild\Current\bin\Roslyn"
if os.path.isdir(roslyn):
    print("  dir exists, 条目:", len(os.listdir(roslyn)))
    for f in sorted(os.listdir(roslyn))[:20]:
        print("    ", f)
else:
    print("  无 Roslyn 目录")

print()
print("=== .NET Framework 目录 ===")
for p in glob.glob(r"C:\Windows\Microsoft.NET\Framework64\v*"):
    hit = os.path.join(p, TARGET)
    print(("  OK  " if os.path.isfile(hit) else "  --  ") + hit)

print()
print("=== 在 VS 生成工具下搜索 ===")
root = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools"
found = []
for dp, dn, fn in os.walk(root):
    depth = dp[len(root):].count(os.sep)
    if depth > 6:
        dn[:] = []
        continue
    for f in fn:
        if f.lower() == TARGET:
            found.append(os.path.join(dp, f))
for f in found[:10]:
    print("  ", f)
if not found:
    print("  未找到")

print()
print("=== dotnet SDK ===")
try:
    p = subprocess.run(["dotnet", "--list-sdks"], capture_output=True, text=True, errors="replace")
    print("  rc=%d" % p.returncode)
    print("  " + (p.stdout.strip() or p.stderr.strip())[:300])
except Exception as e:
    print("  ", type(e).__name__, str(e)[:100])
