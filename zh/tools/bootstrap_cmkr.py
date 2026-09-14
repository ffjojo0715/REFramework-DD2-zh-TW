# -*- coding: utf-8 -*-
"""离线自举 cmkr：下载源码 → 本地编译 → 安装到 build/_cmkr_<tag>/bin/cmkr.exe。

原因：cmkr.cmake 会先 rm -rf build/_cmkr_<tag> 再 git clone（本机代理掐断 GitHub
git 协议，502）。但只要 build/_cmkr_<tag>/bin/cmkr.exe 已存在，它就直接复用缓存，
跳过 clone/build（cmkr.cmake 116-118 行）。
"""
import io
import os
import glob
import time
import shutil
import zipfile
import subprocess
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "REFramework")
TAG = "v0.2.44"

CMAKE = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat"

CMKR_SRC = os.path.join(ROOT, "tools", "_cmkr_src")
CMKR_CACHE = os.path.join(SRC, "build", "_cmkr_" + TAG)
CMKR_EXE = os.path.join(CMKR_CACHE, "bin", "cmkr.exe")
BAT = os.path.join(ROOT, "tools", "_cmkr_cmd.bat")

URLS = [
    "https://codeload.github.com/build-cpp/cmkr/zip/refs/tags/" + TAG,
    "https://gh-proxy.com/https://github.com/build-cpp/cmkr/archive/refs/tags/" + TAG + ".zip",
]


def run(cmdline):
    # 关键：本机环境变量同时存在 http_proxy/HTTP_PROXY（大小写两版），
    # MSBuild 用不区分大小写的 Hashtable 建进程时会抛
    # "已添加项。字典中的关键字 HTTPS_PROXY" (MSB6001) -> 编译器检测失败。
    # 这里统一清掉小写版本，只保留大写。
    with open(BAT, "w", encoding="gbk") as f:
        f.write("@echo off\r\n")
        for v in ["http_proxy", "https_proxy", "all_proxy", "ftp_proxy", "no_proxy"]:
            f.write("set %s=\r\n" % v)
        f.write('call "%s" x64\r\n' % VCVARS)
        f.write("if errorlevel 1 exit /b 9001\r\n")
        f.write(cmdline + "\r\n")
        f.write("exit /b %ERRORLEVEL%\r\n")
    p = subprocess.run(["cmd", "/c", BAT], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, errors="replace")
    return p.returncode, p.stdout


def download():
    last = ""
    for attempt in range(3):
        for url in URLS:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if len(data) > 5000:
                    print("[down] %.1f MB  %s" % (len(data) / 1024 / 1024, url.split("/")[2]))
                    return data
                last = "size %d" % len(data)
            except Exception as e:
                last = "%s %s" % (type(e).__name__, str(e)[:70])
        print("   重试 %d/3 (%s)" % (attempt + 1, last))
        time.sleep(2)
    return None


def main():
    if os.path.isfile(CMKR_EXE):
        print("[skip] cmkr.exe 已存在:", CMKR_EXE)
        return 0

    if not (os.path.isdir(CMKR_SRC) and os.path.isfile(os.path.join(CMKR_SRC, "CMakeLists.txt"))):
        data = download()
        if not data:
            print("[FAIL] 下载 cmkr 源码失败:", "网络不通")
            return 1
        if os.path.isdir(CMKR_SRC):
            shutil.rmtree(CMKR_SRC, ignore_errors=True)
        os.makedirs(CMKR_SRC, exist_ok=True)
        zp = os.path.join(CMKR_SRC, "x.zip")
        open(zp, "wb").write(data)
        with zipfile.ZipFile(zp) as z:
            z.extractall(CMKR_SRC)
        os.remove(zp)
        inner = [p for p in glob.glob(os.path.join(CMKR_SRC, "*")) if os.path.isdir(p)]
        if len(inner) != 1:
            print("[FAIL] 包结构异常")
            return 1
        for item in os.listdir(inner[0]):
            shutil.move(os.path.join(inner[0], item), os.path.join(CMKR_SRC, item))
        os.rmdir(inner[0])
        print("[OK  ] cmkr 源码就绪:", CMKR_SRC)

    os.makedirs(CMKR_CACHE, exist_ok=True)

    steps = [
        ('配置', '"%s" -S "%s" -B "%s" -DCMAKE_BUILD_TYPE=Release -DCMAKE_UNITY_BUILD=ON -DCMKR_GENERATE_DOCUMENTATION=OFF'
         % (CMAKE, CMKR_SRC, os.path.join(CMKR_SRC, "bld"))),
        ('编译', '"%s" --build "%s" --config Release --parallel' % (CMAKE, os.path.join(CMKR_SRC, "bld"))),
        ('安装', '"%s" --install "%s" --config Release --prefix "%s" --component cmkr'
         % (CMAKE, os.path.join(CMKR_SRC, "bld"), CMKR_CACHE)),
    ]
    for name, cmd in steps:
        print("[%s] %s" % (name, cmd[:110]))
        rc, out = run(cmd)
        if rc != 0:
            print(out[-3000:])
            print("[FAIL] %s 失败 rc=%d" % (name, rc))
            return 2
    if not os.path.isfile(CMKR_EXE):
        print("[FAIL] 未产出", CMKR_EXE)
        for p in glob.glob(os.path.join(CMKR_CACHE, "**", "cmkr*"), recursive=True):
            print("   发现:", p)
        return 3
    print("[OK  ]", CMKR_EXE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
