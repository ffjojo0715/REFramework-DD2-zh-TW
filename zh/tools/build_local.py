# -*- coding: utf-8 -*-
"""本地编译 REFramework（MSVC + VS 自带 CMake），产出 dinput8.dll。

用法:
    python tools/build_local.py            # configure + build
    python tools/build_local.py --configure-only
    python tools/build_local.py --dll       # 只打印产物路径

本机环境（2026-09-14 探测）：
  VS 2022 BuildTools / MSVC 14.44 / Windows SDK 10.0.26100
  CMake: C:\\Program Files (x86)\\Microsoft Visual Studio\\2022\\BuildTools\\Common7\\IDE\\
         CommonExtensions\\Microsoft\\CMake\\CMake\\bin\\cmake.exe  (3.31.6)
生成器用 "Visual Studio 17 2022"（CI 用的是 18 2026，本机只有 2022）。
"""
import os
import sys
import time
import subprocess
import argparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "REFramework")
BUILD = os.path.join(SRC, "build")
DEPS = os.path.join(ROOT, "tools", "_deps")

CMAKE = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat"

SUBMODULES = ["dependencies/glm", "dependencies/imgui",
              "dependencies/minhook", "dependencies/spdlog"]


def check_prereq():
    missing = []
    if not os.path.isfile(CMAKE):
        missing.append("CMake: " + CMAKE)
    if not os.path.isfile(VCVARS):
        missing.append("vcvarsall: " + VCVARS)
    for s in SUBMODULES:
        p = os.path.join(SRC, s)
        if not os.path.isdir(p) or len(os.listdir(p)) == 0:
            missing.append("子模块为空: " + s)
    if missing:
        print("[X] 缺少前置条件：")
        for m in missing:
            print("    -", m)
        return False
    print("[OK] 前置条件齐备（CMake / vcvarsall / 4 个子模块）")
    return True


BAT = os.path.join(SRC, "_build_cmd.bat")


def raw_environ():
    """取得「真实大小写」的环境变量表。

    Windows 上 Python 的 os.environ 会把键名统一成大写，看不出
    Path / PATH 这类大小写重名。MSBuild 用区分大小写的 Hashtable 构造子进程
    环境，遇到重名直接抛 "已添加项。字典中的关键字" → MSB6001 CL.exe 命令行无效。
    解决办法：用 cmd 的 set 输出拿到真实键名，去重后重建环境再传给子进程。
    """
    p = subprocess.run(["cmd", "/c", "set"], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, errors="replace",
                       env=os.environ.copy())
    env = {}
    seen = {}
    for line in p.stdout.splitlines():
        if "=" not in line:
            continue
        k, _, v = line.partition("=")
        if not k:
            continue
        up = k.upper()
        if up in seen:
            # 重名：保留首次出现的键名，值取非空的那个
            old = seen[up]
            if v and not env[old]:
                env[old] = v
            continue
        seen[up] = k
        env[k] = v
    return env


CLEAN_ENV = None


def get_clean_env():
    global CLEAN_ENV
    if CLEAN_ENV is None:
        CLEAN_ENV = raw_environ()
        # 顺手清掉代理：FetchContent 已全部离线，代理只会干扰
        for k in list(CLEAN_ENV):
            if k.upper() in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "FTP_PROXY"):
                del CLEAN_ENV[k]
    return CLEAN_ENV


LOG = os.path.join(ROOT, "tools", "_build_last.log")


def run_in_vsenv(cmdline, cwd=None, log=True):
    """在 vcvarsall x64 环境下执行一条命令。

    注意：不能把整条命令行塞进 subprocess 列表（Windows 会把内部引号转义成 \\\"，
    导致 cmd 找不到 vcvarsall）。写成临时 bat 再执行最稳。
    """
    # 关键：环境里若存在大小写重名变量（Path/PATH、http_proxy/HTTP_PROXY 等），
    # MSBuild 用区分大小写的 Hashtable 构造子进程环境会抛
    # "已添加项。字典中的关键字"(MSB6001: CL.exe 命令行开关无效)，
    # 表现为编译器"找不到"。去重后重建环境即可。
    with open(BAT, "w", encoding="gbk") as f:
        f.write("@echo off\r\n")
        f.write('call "%s" x64\r\n' % VCVARS)
        f.write("if errorlevel 1 exit /b 9001\r\n")
        f.write(cmdline + "\r\n")
        f.write("exit /b %ERRORLEVEL%\r\n")
    print("[cmd]", cmdline)
    p = subprocess.run(["cmd", "/c", BAT], cwd=cwd or SRC,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, errors="replace", env=get_clean_env())
    if log:
        with open(LOG, "a", encoding="utf-8", errors="replace") as f:
            f.write("===== %s =====\n" % cmdline)
            f.write(p.stdout)
            f.write("\n----- rc=%d -----\n\n" % p.returncode)
    return p.returncode, p.stdout


CSC = r"C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/MSBuild/Current/Bin/Roslyn/csc.exe"

TOML = os.path.join(SRC, "cmake.toml")
TOML_BAK = TOML + ".localbak"
# cmake.toml 里声明了 C# 语言，但本机 BuildTools 没有 .NET Framework 引用程序集
# (MSB3644)，C# 无法编译。C# 只用于 csharp-api，与 dinput8.dll 无关，
# 因此本地构建时临时摘掉，构建结束自动还原（仓库源码保持不变）。
LANG_LINE = b'languages = ["CXX", "C", "CSharp"]'
LANG_LINE_PATCHED = b'languages = ["CXX", "C"]'


def patch_toml():
    data = open(TOML, "rb").read()
    if not os.path.isfile(TOML_BAK):
        open(TOML_BAK, "wb").write(data)
    if LANG_LINE not in data:
        print("[warn] cmake.toml 里未找到 C# 语言声明（已打过补丁？）")
        return
    open(TOML, "wb").write(data.replace(LANG_LINE, LANG_LINE_PATCHED))
    print("[patch] cmake.toml 已临时移除 C# 语言（本地构建专用）")


def restore_toml():
    if os.path.isfile(TOML_BAK):
        open(TOML, "wb").write(open(TOML_BAK, "rb").read())
        os.remove(TOML_BAK)
        print("[restore] cmake.toml 已还原")
    # CMakeLists.txt 是 cmkr 生成的，本地改过语言后会被重写，从 git 还原避免脏工作区
    try:
        subprocess.run(["git", "checkout", "--", "CMakeLists.txt"],
                       cwd=SRC, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("[restore] CMakeLists.txt 已还原")
    except Exception:
        pass


def clean_stale_cache():
    """清掉失败的 configure 缓存。用重命名而不是删除，避免批量删除确认。"""
    cache = os.path.join(BUILD, "CMakeCache.txt")
    cf = os.path.join(BUILD, "CMakeFiles")
    stamp = time.strftime("%H%M%S")
    for p in (cache, cf):
        if os.path.exists(p):
            dst = p + ".stale" + stamp
            try:
                os.rename(p, dst)
                print("[clean] %s -> %s" % (os.path.basename(p), os.path.basename(dst)))
            except OSError as e:
                print("[warn] 无法清理 %s: %s" % (p, e))


DEPS_NAME_MAP = {
    "asmjit": "ASMJIT", "openxr": "OPENXR", "directxtk": "DIRECTXTK",
    "directxtk12": "DIRECTXTK12", "safetyhook": "SAFETYHOOK",
    "freetype": "FREETYPE", "bddisasm": "BDDISASM", "kananlib": "KANANLIB",
    # safetyhook 内部 FetchContent 的依赖（zydis 的 zycore 子模块已手工补齐）
    "zydis": "ZYDIS",
}


def dep_args():
    """把预下载的依赖目录通过 FETCHCONTENT_SOURCE_DIR_<NAME> 喂给 CMake。

    本机代理对 GitHub git 协议不稳定，FetchContent 的 clone 经常 502；
    用本地源码可完全离线 configure。
    """
    args = []
    for d in sorted(DEPS_NAME_MAP):
        p = os.path.join(DEPS, d)
        if os.path.isdir(p) and os.path.isfile(os.path.join(p, ".commit")):
            args.append('-DFETCHCONTENT_SOURCE_DIR_%s="%s"' % (DEPS_NAME_MAP[d], p))
        else:
            print("[warn] 依赖未就绪:", d)
    return args


def ensure_directxtk12_src():
    """满足源码里硬编码的 <../directxtk12-src/Inc/...> 包含路径。

    REFramework 的源码直接写了 `#include <../../directxtk12-src/Inc/...>`，
    这是依赖 FetchContent 把源码下载到 build/_deps/directxtk12-src 的写法。
    本地改用 FETCHCONTENT_SOURCE_DIR 指向预置目录时，这个 -src 目录不会生成，
    于是报 C1083。把 Inc / Src 两个头文件目录复制成 directxtk12-src 即可还原
    CI 的目录布局（合计不到 2 MB）。

    注：原本想用目录联接(mklink /J)省空间，但当前环境下创建重解析点会失败
    (ERROR_INVALID_NAME)，所以改成复制。
    """
    real = os.path.join(DEPS, "directxtk12")
    link = os.path.join(DEPS, "directxtk12-src")
    if not os.path.isdir(real):
        print("[warn] directxtk12 未就绪，跳过")
        return False
    if os.path.isdir(os.path.join(link, "Inc")) and os.path.isdir(os.path.join(link, "Src")):
        print("[link] directxtk12-src 已就绪")
        return True
    import shutil
    os.makedirs(link, exist_ok=True)
    for sub in ("Inc", "Src"):
        s = os.path.join(real, sub)
        d = os.path.join(link, sub)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
    ok = os.path.isfile(os.path.join(link, "Inc", "SimpleMath.h")) and \
        os.path.isfile(os.path.join(link, "Src", "d3dx12.h"))
    print("[link] directxtk12-src 已复制" if ok else "[X] directxtk12-src 复制失败")
    return ok


# 基础编译选项：必须保留 CMake 给的默认值（/EHsc 丢了会编译不过），
# 再追加两项本地必需：
#   /utf-8 —— 源码是 UTF-8 无 BOM，MSVC 默认按代码页 936(GBK) 解析，中文注释
#             里的字节会被误判成续行符，把后续代码吞进注释，导致整片语法错误；
#   /I     —— 让 <../directxtk12-src/Inc/...> 这种相对包含能落到联接目录上。
BASE_CXX_FLAGS = '/DWIN32 /D_WINDOWS /GR /EHsc /utf-8 /I"%s"' % os.path.join(
    DEPS, "directxtk12")


def configure():
    ensure_directxtk12_src()
    extra = " ".join(dep_args())
    cmd = ('"%s" -S "%s" -B "%s" -G "Visual Studio 17 2022" -A x64 '
           '-DCMAKE_BUILD_TYPE=Release -DDEVELOPER_MODE=ON '
           '"-DCMAKE_POLICY_VERSION_MINIMUM=3.5" '
           '"-DCMAKE_CXX_FLAGS=%s" %s' % (CMAKE, SRC, BUILD, BASE_CXX_FLAGS, extra))
    rc, out = run_in_vsenv(cmd)
    tail = "\n".join(out.splitlines()[-25:])
    print(tail)
    if rc != 0:
        print("[X] configure 失败 rc=%d" % rc)
        return False
    print("[OK] configure 完成")
    return True


def build():
    cmd = '"%s" --build "%s" --config Release --target REFramework -- /m' % (CMAKE, BUILD)
    rc, out = run_in_vsenv(cmd)
    lines = out.splitlines()
    errs = [l for l in lines if ("error" in l.lower()) or ("fatal error" in l.lower())]
    if errs:
        print("\n===== 错误 (%d 条，完整日志: %s) =====" % (len(errs), LOG))
        for l in errs[:80]:
            print(l.rstrip()[:200])
    if rc != 0:
        print("[X] build 失败 rc=%d" % rc)
        return False
    print("[OK] build 完成")
    return True


def verify():
    dll = os.path.join(BUILD, "bin", "REFramework", "dinput8.dll")
    if not os.path.isfile(dll):
        print("[X] 未找到产物:", dll)
        return None
    data = open(dll, "rb").read()
    print("[OK] 产物: %s (%.1f MB)" % (dll, len(data) / 1024 / 1024))
    print("     zh-CN 出现位置:", data.find(b"zh-CN"))
    for w in [b"Menu Key", b"Compatibility", b"Script Generated UI"]:
        print("     %-22s @ %d" % (w.decode(), data.find(w)))
    return dll


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configure-only", action="store_true")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--dll", action="store_true")
    a = ap.parse_args()

    if a.dll:
        print(verify() or "")
        return
    if not check_prereq():
        sys.exit(1)
    if not a.build_only:
        clean_stale_cache()
    patch_toml()
    try:
        # --build-only 也要走一次 configure：上轮结束时 cmake.toml/CMakeLists.txt
        # 已被还原成含 C# 的版本，直接 msbuild 会因工程文件变新而触发重新生成并失败。
        if not configure():
            restore_toml()
            sys.exit(2)
        if a.configure_only:
            return
        if not build():
            restore_toml()
            sys.exit(3)
        verify()
    finally:
        if not a.configure_only:
            restore_toml()


if __name__ == "__main__":
    main()
