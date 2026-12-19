# -*- coding: utf-8 -*-
"""由 dict_source.py 轉換並生成繁體中文（台灣用語）雙層詞典與單檔 Lua 漢化器。"""
import os
import re
import sys
from collections import Counter

import opencc

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BASE)
sys.path.insert(0, BASE)
from dict_source import CORE, COMMON, MOD_OPTIONS, MOD_UI, SKIP  # noqa: E402

cc = opencc.OpenCC("s2twp")

# 台灣遊戲／REFramework 慣用語微調表（在 OpenCC s2twp 之後套用）
TW_GLOSSARY = [
    ("指令碼", "腳本"),
    ("配置", "設定"),
    ("加載", "載入"),
    ("卸載", "卸載"),
    ("外掛程式", "外掛"),
    ("插件", "外掛"),
    ("遊戲對象", "遊戲物件"),
    ("對象", "物件"),
    ("程序集", "組件集"),
    ("組件", "元件"),
    ("激活", "啟用"),
    ("禁用", "停用"),
    ("刷新", "重新整理"),
    ("重載", "重新載入"),
    ("緩存", "快取"),
    ("哈希", "雜湊"),
    ("字節", "位元組"),
    ("數據", "資料"),
    ("文件", "檔案"),
    ("目錄", "資料夾"),
    ("默認", "預設"),
    ("自定義", "自訂"),
    ("打印", "輸出"),
    ("日誌", "日誌"),
    ("控制台", "主控台"),
    ("調試", "除錯"),
    ("窗口", "視窗"),
    ("屏幕", "螢幕"),
    ("光標", "游標"),
    ("鼠標", "滑鼠"),
    ("相機", "鏡頭"),
    ("透傳", "穿透"),
    ("覆蓋層", "疊加層"),
    ("疊加", "疊加"),
    ("熱鍵", "快捷鍵"),
    ("下拉框", "下拉選單"),
    ("勾選框", "核取方塊"),
    ("回車", "Enter"),
    ("鏈表", "鏈結串列"),
    ("信息", "資訊"),
    ("構建", "建置"),
    ("應用", "套用"),
    ("高級", "進階"),
    ("異步", "非同步"),
    ("同步", "同步"),
    ("克隆", "複製"),
    ("分辨率", "解析度"),
    ("幀率", "影格率"),
    ("垂直同步", "垂直同步"),
    ("著色器", "著色器"),
    ("渲染", "渲染"),
    ("內存", "記憶體"),
    ("線程", "執行緒"),
    ("進程", "處理程序"),
    ("本地", "本機"),
    ("網絡", "網路"),
    ("在線", "線上"),
    ("離線", "離線"),
    ("點擊", "點擊"),
    ("雙擊", "雙擊"),
    ("右鍵", "右鍵"),
    ("左鍵", "左鍵"),
    ("程式整合員", "程式集成員"),
    ("例項化", "實例化"),
    ("繫結", "綁定"),
    ("高階", "進階"),
    ("地址", "位址"),
    ("簡體中文", "繁體中文"),
]

# 針對特定英文鍵值強制指定最地道的台灣翻譯
EXACT_OVERRIDES = {
    "Configuration": "設定",
    "Config: %s": "設定檔: %s",
    "Apply": "套用",
    "Application Entry Times": "應用程式進入點耗時",
    "ScriptRunner": "腳本執行器",
    "Script Generated UI": "腳本生成介面",
    "Run script": "執行腳本",
    "Reset scripts": "重設腳本",
    "Spawn Debug Console": "開啟除錯主控台",
    "DeveloperTools": "開發者工具",
    "ObjectExplorer": "物件瀏覽器",
    "LooseFileLoader": "鬆散檔案載入器",
    "PluginLoader": "外掛載入器",
    "FirstPerson": "第一人稱",
    "FreeCam": "自由鏡頭",
    "ManualFlashlight": "手動手電筒",
    "Camera": "鏡頭",
    "Graphics": "圖形設定",
    "Scene": "場景",
    "VR": "VR 設定",
    "Font": "字型",
    "Font Size": "字型大小",
    "Language": "語言",
    "Menu Key": "選單按鍵",
    "Show Cursor Key": "顯示游標按鍵",
    "Remember Menu Open/Closed State": "記住選單開啟／關閉狀態",
    "Draw Cursor With Menu Open": "開啟選單時顯示游標",
    "Transparency": "透明度",
    "Input Passthrough": "輸入穿透",
    "Allows mouse and keyboard inputs to register to the game while the UI is focused.": "介面取得焦點時，仍允許滑鼠與鍵盤輸入傳遞給遊戲。",
    "Makes the UI transparent when not focused.": "介面未取得焦點時呈現半透明。",
    "Default Menu Key: Insert": "預設選單按鍵：Insert",
    "About": "關於",
    "Licenses": "授權條款",
    "No scripts loaded.": "尚未載入任何腳本。",
    "Known scripts:": "已載入腳本：",
    "No Script Errors... yet!": "目前沒有腳本錯誤！",
    "Loaded plugins:": "已載入外掛：",
    "No plugins loaded.": "尚未載入任何外掛。",
}


def to_tw(text: str) -> str:
    tw = cc.convert(text)
    for src, dst in TW_GLOSSARY:
        tw = tw.replace(src, dst)
    # 修正 OpenCC 可能把「套用程式」改壞的情況
    tw = tw.replace("套用程式", "應用程式")
    return tw


def build():
    merged = {}
    merged.update(COMMON)
    merged.update(CORE)
    merged.update(MOD_OPTIONS)
    merged.update(MOD_UI)
    merged = {k: v for k, v in merged.items() if k not in SKIP}

    extra = {}
    for k, v in list(merged.items()):
        m = re.match(r"^(.+?)(_V\d+)$", k)
        if m:
            base = m.group(1)
            if base not in merged and base not in extra:
                extra[base] = v
    merged.update(extra)

    tw_dict = {}
    for k, v in merged.items():
        if k in EXACT_OVERRIDES:
            tw_dict[k] = EXACT_OVERRIDES[k]
        else:
            tw_dict[k] = to_tw(v)

    for k, v in EXACT_OVERRIDES.items():
        tw_dict.setdefault(k, v)

    return dict(sorted(tw_dict.items()))


def esc(s: str) -> str:
    s = s.replace("\\", "\\\\")
    s = s.replace("\n", "\\n")
    s = s.replace("\t", "\\t")
    s = s.replace('"', '\\"')
    return s


def main():
    d = build()
    print("繁體中文詞條總數:", len(d))

    # 1) C++ 層詞典：lang/zh-TW.txt
    lang_dir = os.path.join(REPO, "lang")
    os.makedirs(lang_dir, exist_ok=True)
    txt = os.path.join(lang_dir, "zh-TW.txt")
    with open(txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("# REFramework 繁體中文詞典 (台灣用語)\n")
        f.write("# 由 zh/gen_dict_tw.py 生成\n")
        f.write("# 格式: 英文<TAB>繁體中文\n")
        for k, v in d.items():
            f.write("%s\t%s\n" % (esc(k), esc(v)))
    print("written:", txt)

    # 2) Lua 層獨立詞典（參考用）
    autorun_dir = os.path.join(REPO, "autorun")
    os.makedirs(autorun_dir, exist_ok=True)
    lua_dict = os.path.join(autorun_dir, "zh_tw_dict.lua")
    with open(lua_dict, "w", encoding="utf-8", newline="\n") as f:
        f.write("-- REFramework 繁體中文詞典（由 zh/gen_dict_tw.py 生成）\n")
        f.write("-- 詞條數: %d\n" % len(d))
        f.write("return {\n")
        for k, v in d.items():
            f.write('    ["%s"] = "%s",\n' % (esc(k), esc(v)))
        f.write("}\n")
    print("written:", lua_dict)

    # 3) 單檔內聯版 Lua 漢化器：autorun/000_zh_tw.lua
    tpl = os.path.join(BASE, "000_zh_tw.lua")
    with open(tpl, "r", encoding="utf-8", newline="\n") as f:
        src = f.read()
    assert "__DICT_INLINE__" in src and src.count("__DICT_INLINE__") == 1
    parts = ["local DICT = {"]
    for k, v in d.items():
        parts.append('    ["%s"] = "%s",' % (esc(k), esc(v)))
    parts.append("}")
    parts.append("local dict_loaded = next(DICT) ~= nil")
    parts.append('local dict_path_used = "inlined (%d entries)"' % len(d))
    out = src.replace("__DICT_INLINE__", "\n".join(parts))

    target = os.path.join(autorun_dir, "000_zh_tw.lua")
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("written (inlined):", target)


if __name__ == "__main__":
    main()
