# -*- coding: utf-8 -*-
"""把汉化文件部署到《鬼武者：剑之道》目录。

只新增文件，绝不覆盖已存在的模组；重复运行是幂等的。
用法:
    python tools/deploy.py            # 部署 Lua 层汉化
    python tools/deploy.py --install-dll   # 安装云端编译好的中文 dll（自动备份原文件）
    python tools/deploy.py --restore-dll   # 还原备份的 dll
    python tools/deploy.py --remove   # 卸载 Lua 层
"""
import os
import shutil
import sys
import time

GAME = r"E:\Program Files (x86)\Steam\steamapps\common\OnimushaWotS"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(BASE, "dist", "reframework")

# 源文件 -> 游戏目录内的相对路径
ITEMS = [
    (os.path.join(DIST, "autorun", "000_zh_cn.lua"),
     os.path.join("reframework", "autorun", "000_zh_cn.lua")),
    (os.path.join(DIST, "autorun", "zh_cn_dict.lua"),
     os.path.join("reframework", "autorun", "zh_cn_dict.lua")),
    (os.path.join(DIST, "lang", "zh-CN.txt"),
     os.path.join("reframework", "lang", "zh-CN.txt")),
]


def latest_backup():
    """返回游戏目录里 dinput8.dll 的最新备份文件名（没有则 None）。"""
    cands = [f for f in os.listdir(GAME)
             if f.startswith("dinput8.dll.bak-")]
    return os.path.join(GAME, sorted(cands)[-1]) if cands else None


def check_zh_build(dll):
    """确认这确实是带中文层的构建，而不是上游原版。"""
    if not os.path.isfile(dll):
        print("!! 找不到:", dll)
        return False
    size = os.path.getsize(dll)
    if size < 15 * 1024 * 1024:
        print("!! 体积只有 %.1f MB，疑似不完整" % (size / 1024 / 1024))
        return False
    blob = open(dll, "rb").read()
    ok = blob.find(b"zh-CN") >= 0
    print("   体积 %.1f MB，包含中文层标记: %s" % (size / 1024 / 1024, "是" if ok else "否"))
    if not ok:
        print("!! 这不像是中文构建（原版 dll 里没有 zh-CN），已中止")
    return ok


def install_dll():
    src = os.path.join(BASE, "dist", "cloud", "dinput8.dll")
    print("来源:", src)
    if not check_zh_build(src):
        return 1
    dst = os.path.join(GAME, "dinput8.dll")

    if latest_backup() is None and os.path.isfile(dst):
        bak = os.path.join(GAME, "dinput8.dll.bak-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copyfile(dst, bak)
        print("已备份原 dll ->", os.path.basename(bak))
    else:
        print("备份已存在，跳过:", os.path.basename(latest_backup() or ""))

    shutil.copyfile(src, dst)
    print("已安装中文 dll ->", dst)
    print()
    print("注意：游戏若正在运行，需要完全退出再进才会生效。")
    return 0


def restore_dll():
    bak = latest_backup()
    if not bak:
        print("!! 没有找到备份")
        return 1
    dst = os.path.join(GAME, "dinput8.dll")
    shutil.copyfile(bak, dst)
    print("已从备份还原:", os.path.basename(bak))
    return 0


def main():
    if "--install-dll" in sys.argv:
        return install_dll()
    if "--restore-dll" in sys.argv:
        return restore_dll()

    remove = "--remove" in sys.argv

    if not os.path.isdir(GAME):
        print("!! 游戏目录不存在:", GAME)
        return 1
    # 简单的存在性校验，防止误装到别的游戏
    if not os.path.isfile(os.path.join(GAME, "OnimushaWotS.exe")):
        print("!! 未找到 OnimushaWotS.exe，拒绝部署:", GAME)
        return 1

    if remove:
        for _, rel in ITEMS:
            dst = os.path.join(GAME, rel)
            if os.path.isfile(dst):
                os.remove(dst)
                print("已删除 ", rel)
            else:
                print("不存在  ", rel)
        print("\n卸载完成。")
        return 0

    ok = True
    for src, rel in ITEMS:
        dst = os.path.join(GAME, rel)
        if not os.path.isfile(src):
            print("!! 源文件缺失:", src)
            ok = False
            continue
        if os.path.isfile(dst):
            # 幂等：内容一致则跳过，不一致则覆盖（汉化器自身可更新）
            same = open(src, "rb").read() == open(dst, "rb").read()
            if same:
                print("已是最新  %-42s (%d bytes)" % (rel, os.path.getsize(dst)))
                continue
            print("更新      %-42s %d -> %d bytes"
                  % (rel, os.path.getsize(dst), os.path.getsize(src)))
        else:
            print("新增      %-42s (%d bytes)" % (rel, os.path.getsize(src)))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)

    print()
    autorun = os.path.join(GAME, "reframework", "autorun")
    print("安装目录 autorun 内容:")
    for f in sorted(os.listdir(autorun)):
        print("   ", f)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
