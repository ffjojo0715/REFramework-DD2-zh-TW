# -*- coding: utf-8 -*-
"""把 REFramework 的 FetchContent 依赖预先下载到本地，供离线构建使用。

原因：本机代理对 GitHub 的 git 协议不稳定（CONNECT 502 / schannel 断开），
cmake FetchContent 的 git clone 经常失败。改为用 codeload 下载 zip，
再用 -DFETCHCONTENT_SOURCE_DIR_<NAME>=<本地目录> 让 CMake 跳过下载。

用法: python tools/fetch_deps.py
"""
import os
import glob
import time
import shutil
import zipfile
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEPS = os.path.join(ROOT, "tools", "_deps")

# 来自 cmake.toml 的 [fetch-content.*] 段（tag 字段实际是 commit sha）
FETCH = [
    ("asmjit",      "asmjit/asmjit",                 "2a706fd2ba355808cada31ac1eed8ce28caa6b37"),
    ("openxr",      "KhronosGroup/OpenXR-SDK",       "458984d7f59d1ae6dc1b597d94b02e4f7132eaba"),
    ("directxtk",   "microsoft/DirectXTK",           "f5026eb34e7053b1aff325d38db107703f394974"),
    ("directxtk12", "microsoft/DirectXTK12",         "be5dfc7e391aefaa4eeab8e8a08f7e2669e56cbb"),
    ("safetyhook",  "cursey/safetyhook",             "b046e123dc69821f2c375161e0adef3c6d9c9db4"),
    ("freetype",    "freetype/freetype",             "f1cd6dbfa0c98f352b698448f40ac27e8fb3832e"),
    ("bddisasm",    "bitdefender/bddisasm",          "70db095765ab2066dd88dfb7bbcc42259ed167c5"),
    ("kananlib",    "cursey/kananlib",               "43cb5353615dcbc5d4945b1b9ab685b11e8b0d37"),
    # safetyhook 内部用 FetchContent 拉的依赖（见 safetyhook/CMakeLists.txt）
    ("zydis",       "zyantific/zydis",               "v4.0.0"),
]

URLS = [
    "https://codeload.github.com/%s/zip/%s",             # commit sha
    "https://codeload.github.com/%s/zip/refs/tags/%s",   # tag 名
    "https://gh-proxy.com/https://github.com/%s/archive/%s.zip",
]


def download(repo, sha):
    last = ""
    for attempt in range(4):
        for tpl in URLS:
            url = tpl % (repo, sha)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    data = r.read()
                if len(data) > 2000:
                    return data, url
                last = "size %d" % len(data)
            except Exception as e:
                last = "%s %s" % (type(e).__name__, str(e)[:60])
        print("    重试 %d/4 (%s)" % (attempt + 1, last))
        time.sleep(3)
    return None, last


def install(name, repo, sha):
    dst = os.path.join(DEPS, name)
    marker = os.path.join(dst, ".commit")
    if os.path.isfile(marker) and open(marker).read().strip() == sha:
        print("[skip] %-12s 已就绪" % name)
        return True

    print("[down] %-12s %s @ %s" % (name, repo, sha[:8]))
    data, info = download(repo, sha)
    if not data:
        print("[FAIL] %-12s %s" % (name, info))
        return False

    if os.path.isdir(dst):
        shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst, exist_ok=True)
    zp = os.path.join(dst, "x.zip")
    open(zp, "wb").write(data)
    try:
        with zipfile.ZipFile(zp) as z:
            z.extractall(dst)
    except Exception as e:
        print("[FAIL] %-12s 解压失败 %s" % (name, e))
        return False
    os.remove(zp)

    inner = [p for p in glob.glob(os.path.join(dst, "*")) if os.path.isdir(p)]
    if len(inner) != 1:
        print("[FAIL] %-12s 包结构异常" % name)
        return False
    for item in os.listdir(inner[0]):
        shutil.move(os.path.join(inner[0], item), os.path.join(dst, item))
    os.rmdir(inner[0])
    open(marker, "w").write(sha)
    print("[OK  ] %-12s %.1f MB" % (name, len(data) / 1024 / 1024))
    return True


def main():
    ok = True
    for name, repo, sha in FETCH:
        if not install(name, repo, sha):
            ok = False
    print()
    if ok:
        print("依赖全部就绪:", DEPS)
        print("configure 时会用 -DFETCHCONTENT_SOURCE_DIR_<NAME> 指向这些目录")
    else:
        print("有依赖失败，重跑本脚本可断点续传")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
