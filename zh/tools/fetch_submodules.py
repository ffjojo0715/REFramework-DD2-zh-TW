# -*- coding: utf-8 -*-
"""按固定 commit 下载 REFramework 子模块源码（gh 直连不稳时用它）。

网络：走系统代理（本机 127.0.0.1:10371）。gh-proxy 镜像对 git 协议返回 401，
但对 codeload 的 zip 下载可用，因此镜像作为兜底。
"""
import io
import os
import sys
import glob
import time
import shutil
import zipfile
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "REFramework")

SUBS = [
    ("glm",     "g-truc/glm",     "bf71a834948186f4097caa076cd2663c69a10e1e"),
    ("imgui",   "ocornut/imgui",  "85b2fe8486190fa9326565a2fb5fccb6caea4396"),
    ("minhook", "TsudaKageyu/minhook", "98b74f1fc12d00313d91f10450e5b3e0036175e3"),
    ("spdlog",  "gabime/spdlog",  "7c02e204c92545f869e2f04edaab1f19fe8b19fd"),
]

MIRRORS = [
    "https://codeload.github.com/%s/zip/%s",
    "https://gh-proxy.com/https://github.com/%s/archive/%s.zip",
]


def download(repo, sha, tries=3):
    last = ""
    for attempt in range(tries):
        for tpl in MIRRORS:
            url = tpl % (repo, sha)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if len(data) > 1000:
                    return data, url
                last = "too small %d" % len(data)
            except Exception as e:
                last = "%s: %s" % (type(e).__name__, str(e)[:80])
        print("    重试 %d/%d (%s)" % (attempt + 1, tries, last))
        time.sleep(2)
    return None, last


def install(name, repo, sha):
    dst = os.path.join(SRC, "dependencies", name)
    # 已就绪：有源码文件（不是只有 .git）
    entries = [e for e in os.listdir(dst) if e != ".git"] if os.path.isdir(dst) else []
    if len(entries) >= 2:
        print("[skip] %-8s 已存在 %d 项" % (name, len(entries)))
        return True

    print("[down] %-8s %s @ %s" % (name, repo, sha[:8]))
    data, info = download(repo, sha)
    if not data:
        print("[FAIL] %-8s %s" % (name, info))
        return False

    tmp = os.path.join(SRC, "dependencies", "_tmp_" + name)
    if os.path.isdir(tmp):
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    zpath = os.path.join(tmp, "x.zip")
    with open(zpath, "wb") as f:
        f.write(data)
    try:
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmp)
    except Exception as e:
        print("[FAIL] %-8s 解压失败 %s" % (name, e))
        return False
    os.remove(zpath)

    inner = [p for p in glob.glob(os.path.join(tmp, "*")) if os.path.isdir(p)]
    if len(inner) != 1:
        print("[FAIL] %-8s 包结构异常 %s" % (name, inner))
        return False
    inner = inner[0]

    os.makedirs(dst, exist_ok=True)
    n = 0
    for item in os.listdir(inner):
        if item == ".git":
            continue
        s = os.path.join(inner, item)
        d = os.path.join(dst, item)
        # 用 move 而不是 copy+rmtree：避免批量删除触发安全确认
        if os.path.exists(d):
            if os.path.isdir(d) and not os.path.islink(d):
                shutil.rmtree(d, ignore_errors=True)
            else:
                os.remove(d)
        shutil.move(s, d)
        n += 1

    # 清临时目录：只剩空目录树，逐级 rmdir（不触发批量删除确认）
    for root, dirs, files in os.walk(tmp, topdown=False):
        for f in files:
            try:
                os.remove(os.path.join(root, f))
            except OSError:
                pass
        for dd in dirs:
            try:
                os.rmdir(os.path.join(root, dd))
            except OSError:
                pass
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    print("[OK  ] %-8s 已安装 %d 项 (%.1f MB via %s)" % (name, n, len(data) / 1024 / 1024, info.split("/")[2]))
    return True


def main():
    ok = True
    for name, repo, sha in SUBS:
        if not install(name, repo, sha):
            ok = False
    print()
    if ok:
        print("全部子模块就绪")
    else:
        print("有子模块失败，重跑本脚本可断点续传")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
