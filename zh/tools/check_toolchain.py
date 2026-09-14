# -*- coding: utf-8 -*-
"""探测本机是否具备本地编译 REFramework (MSVC + CMake + Windows SDK) 的条件。"""
import os
import glob

print("=== PATH 中的构建工具 ===")
paths = os.environ.get("PATH", "").split(os.pathsep)
tools = ["cl.exe", "cmake.exe", "ninja.exe", "MSBuild.exe", "clang-cl.exe", "g++.exe", "gh.exe", "git.exe"]
found = {}
for t in tools:
    hits = [os.path.join(p, t) for p in paths if p and os.path.isfile(os.path.join(p, t))]
    found[t] = hits[0] if hits else ""
    print(("OK   " if hits else "--   ") + t + "  " + (hits[0] if hits else ""))

print()
print("=== Visual Studio 安装 ===")
vs_dirs = []
for base in [r"C:\Program Files\Microsoft Visual Studio", r"C:\Program Files (x86)\Microsoft Visual Studio"]:
    if os.path.isdir(base):
        for d in sorted(os.listdir(base)):
            p = os.path.join(base, d)
            if os.path.isdir(p):
                vs_dirs.append(p)
                print("  VS dir:", p)
if not vs_dirs:
    print("  未发现 Visual Studio")

print()
print("=== MSVC 工具集 ===")
msvc = []
for pat in [r"C:\Program Files\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*",
            r"C:\Program Files (x86)\Microsoft Visual Studio\*\*\VC\Tools\MSVC\*"]:
    msvc += glob.glob(pat)
if msvc:
    for p in sorted(msvc):
        print("  ", p)
else:
    print("  无 MSVC 工具集")

print()
print("=== Windows SDK ===")
sdk = glob.glob(r"C:\Program Files (x86)\Windows Kits\10\Lib\*")
if sdk:
    for p in sorted(sdk):
        print("  SDK", os.path.basename(p))
else:
    print("  无 Windows SDK")

print()
print("=== 结论 ===")
has_msvc = bool(msvc)
has_cmake = bool(found.get("cmake.exe"))
has_sdk = bool(sdk)
if has_msvc and has_cmake and has_sdk:
    print("  可以本地编译（MSVC + CMake + SDK 齐备）")
else:
    miss = []
    if not has_msvc:
        miss.append("MSVC(Visual Studio 生成工具)")
    if not has_cmake:
        miss.append("CMake")
    if not has_sdk:
        miss.append("Windows SDK")
    print("  不能本地编译，缺少：" + "、".join(miss))
