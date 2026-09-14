# -*- coding: utf-8 -*-
"""补齐 zydis 的 zycore 子模块（zip 包里不含子模块内容）。

zydis v4.0.0 的 dependencies/zycore 是 git submodule，指向 zyantific/zycore-c。
这里下载对应版本源码直接填进去，避免 cmake 再去联网拉。
"""
import os
import glob
import shutil
import zipfile
import urllib.request
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DST = os.path.join(ROOT, "tools", "_deps", "zydis", "dependencies", "zycore")

REPO = "zyantific/zycore-c"
CANDS = ["v1.2.0", "v1.1.0", "master"]
URLS = [
    "https://codeload.github.com/%s/zip/refs/tags/%s",
    "https://codeload.github.com/%s/zip/%s",
]


def download(repo, ref):
    for tpl in URLS:
        url = tpl % (repo, ref)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if len(data) > 2000:
                return data, url
        except Exception as e:
            print("    %s -> %s" % (url.split("/")[2], type(e).__name__))
    return None, "全部失败"


def main():
    if os.path.isdir(DST) and len(os.listdir(DST)) > 3:
        print("[skip] zycore 已就绪:", DST, len(os.listdir(DST)), "项")
        return 0

    os.makedirs(DST, exist_ok=True)
    for ref in CANDS:
        print("[down] %s @ %s" % (REPO, ref))
        data, info = download(REPO, ref)
        if not data:
            continue
        zp = os.path.join(DST, "_x.zip")
        open(zp, "wb").write(data)
        try:
            with zipfile.ZipFile(zp) as z:
                z.extractall(DST)
        except Exception as e:
            print("    解压失败", e)
            continue
        os.remove(zp)
        inner = [p for p in glob.glob(os.path.join(DST, "*")) if os.path.isdir(p)]
        if len(inner) != 1:
            print("    包结构异常", inner)
            continue
        for item in os.listdir(inner[0]):
            shutil.move(os.path.join(inner[0], item), os.path.join(DST, item))
        os.rmdir(inner[0])
        print("[OK  ] zycore 已安装 (%s, %.1f MB)" % (ref, len(data) / 1024 / 1024))
        print("      CMakeLists:", os.path.isfile(os.path.join(DST, "CMakeLists.txt")))
        return 0
    print("[FAIL] zycore 下载失败")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
