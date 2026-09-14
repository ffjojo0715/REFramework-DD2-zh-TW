# -*- coding: utf-8 -*-
"""打包简体中文版 REFramework 为发布包（对齐官方 Nightly 结构）。

官方 Nightly 包只有两个文件：
    dinput8.dll
    reframework_revision.txt
中文版多出两个必须随 dll 一起分发的资源（词典 + Lua 汉化器），
再加一份中文安装说明。
"""
import io
import os
import sys
import time
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASES = os.path.join(ROOT, "releases")
STAGE = os.path.join(ROOT, "releases", "_stage")

VERSION = "v1.0"
BUILD_DATE = time.strftime("%Y%m%d")
UPSTREAM = "0a07faae46a6fc1c51cd1699a0cf99a3f9c2679f"
LOCAL = "ea9609cc9bcbe2d2f72706bb00f8b4d3e51e8e57"

GAME_DLL = os.path.join(
    r"E:\Program Files (x86)\Steam\steamapps\common\OnimushaWotS", "dinput8.dll")

FILES = [
    # (源, 包内相对路径)
    (os.path.join(ROOT, "dist", "cloud", "dinput8.dll"), "dinput8.dll"),
    (os.path.join(ROOT, "dist", "reframework", "lang", "zh-CN.txt"),
     os.path.join("reframework", "lang", "zh-CN.txt")),
    (os.path.join(ROOT, "dist", "reframework", "autorun", "000_zh_cn.lua"),
     os.path.join("reframework", "autorun", "000_zh_cn.lua")),
]

README = """REFramework 简体中文版 {ver}
构建日期：{date}
适用游戏：鬼武者 剑之道（Onimusha: Way of the Sword）RE Engine 全系通用

==================== 这是什么 ====================
在官方 REFramework 基础上增加简体中文界面，分两层：
  1) 框架自带菜单（C++ 层）——已编译进 dinput8.dll，词典为 reframework/lang/zh-CN.txt
  2) 第三方 Lua 模组界面（Lua 层）——由 reframework/autorun/000_zh_cn.lua 实时翻译
两层都做了，缺任何一层都会有一半界面是英文。

==================== 安装步骤 ====================
1. 把本压缩包里的所有内容，解压到【游戏根目录】
   （就是 OnimushaWotS.exe 所在的那个文件夹）
2. 如果目录里已经有 dinput8.dll，请先备份再覆盖
3. 目录结构应如下所示：
       OnimushaWotS/
         dinput8.dll                        <- 中文版主程序
         reframework/
           lang/zh-CN.txt                   <- 中文词典
           autorun/000_zh_cn.lua            <- 模组界面汉化器
4. 启动游戏，按 Insert 打开菜单

首次进入若仍是英文：菜单里找到「语言 / Language」下拉框，
手动选一次「简体中文」，选择会被记住，之后永久生效。

==================== 卸载 / 还原 ====================
- 只还原框架：删掉 dinput8.dll，换回你备份的原版 dll
- 只关掉模组汉化：删掉 reframework/autorun/000_zh_cn.lua
- 只关掉框架汉化：把 Language 切回 English

==================== 改翻译 ====================
词典在 reframework/lang/zh-CN.txt（框架用）与
reframework/autorun/000_zh_cn.lua 顶部的 DICT 表（模组用），
两者同源，改完重进游戏即可生效。

==================== 版本信息 ====================
上游基线 commit : {upstream}
中文版 commit   : {local}
词典条数        : {entries}
""".replace("\n", "\r\n")

REVISION = (UPSTREAM + " (upstream)\r\n" + LOCAL + " (zh-cn)\r\n")


def count_entries():
    p = os.path.join(ROOT, "dist", "reframework", "lang", "zh-CN.txt")
    n = 0
    for line in io.open(p, encoding="utf-8"):
        s = line.strip("\n")
        if s and not s.startswith("#"):
            n += 1
    return n


def main():
    miss = [(s, d) for s, d in FILES if not os.path.isfile(s)]
    if miss:
        for s, _ in miss:
            print("[X] 缺少文件:", s)
        return 1

    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(STAGE, exist_ok=True)

    for src, rel in FILES:
        dst = os.path.join(STAGE, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        print("[add] %-42s %8.1f KB"
              % (rel, os.path.getsize(dst) / 1024))

    entries = count_entries()
    with io.open(os.path.join(STAGE, "reframework_revision.txt"), "w",
                 encoding="utf-8", newline="") as f:
        f.write(REVISION)
    print("[add] %-42s" % "reframework_revision.txt")

    readme = README.format(ver=VERSION, date=time.strftime("%Y-%m-%d"),
                           upstream=UPSTREAM, local=LOCAL, entries=entries)
    with io.open(os.path.join(STAGE, "使用说明.txt"), "w",
                 encoding="utf-8", newline="") as f:
        f.write(readme)
    print("[add] %-42s" % "使用说明.txt")

    name = "REFramework-zh-CN_%s_%s.zip" % (VERSION, BUILD_DATE)
    zpath = os.path.join(RELEASES, name)
    if os.path.isfile(zpath):
        os.remove(zpath)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for r, _, fs in os.walk(STAGE):
            for fn in sorted(fs):
                fp = os.path.join(r, fn)
                z.write(fp, os.path.relpath(fp, STAGE))

    print()
    print("[OK] 发布包: %s  (%.2f MB)"
          % (zpath, os.path.getsize(zpath) / 1048576))
    with zipfile.ZipFile(zpath) as z:
        for i in z.infolist():
            print("     %-42s %8.1f KB" % (i.filename, i.file_size / 1024))

    # 与游戏目录当前 dll 做一致性校验
    if os.path.isfile(GAME_DLL):
        a = io.open(GAME_DLL, "rb").read()
        b = io.open(os.path.join(STAGE, "dinput8.dll"), "rb").read()
        print()
        print("[check] 与游戏目录已装 dll 一致:", a == b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
