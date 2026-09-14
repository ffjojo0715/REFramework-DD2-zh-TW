# -*- coding: utf-8 -*-
"""第二轮 i18n 覆盖：主窗口 + 玩家常用 mod 面板的 ImGui 直绘点接 i18n::tr。
源码是 CRLF，全部用 bytes 精确替换；每处替换必须恰好命中 1 次，否则报错退出。
"""
import io
import os
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "REFramework", "src")

# (文件, 旧串, 新串, 说明)
PATCHES = [
    # ---------- REFramework.cpp 主窗口 ----------
    ("REFramework.cpp",
     b'ImGui::Text("Default Menu Key: Insert");',
     b'ImGui::Text("%s", i18n::tr("Default Menu Key: Insert").c_str());',
     "主窗口默认按键提示"),
    ("REFramework.cpp",
     b'ImGui::Checkbox("Transparency", &m_ui_option_transparent);',
     b'ImGui::Checkbox(i18n::tr("Transparency").c_str(), &m_ui_option_transparent);',
     "透明度复选框"),
    ("REFramework.cpp",
     b'ImGui::SetTooltip("Makes the UI transparent when not focused.");',
     b'ImGui::SetTooltip("%s", i18n::tr("Makes the UI transparent when not focused.").c_str());',
     "透明度 tooltip"),
    ("REFramework.cpp",
     b'ImGui::Checkbox("Input Passthrough", &m_ui_passthrough);',
     b'ImGui::Checkbox(i18n::tr("Input Passthrough").c_str(), &m_ui_passthrough);',
     "输入透传复选框"),
    ("REFramework.cpp",
     b'ImGui::SetTooltip("Allows mouse and keyboard inputs to register to the game while the UI is focused.");',
     b'ImGui::SetTooltip("%s", i18n::tr("Allows mouse and keyboard inputs to register to the game while the UI is focused.").c_str());',
     "输入透传 tooltip"),
    ("REFramework.cpp",
     b'ImGui::TextWrapped("REFramework is currently initializing...");',
     b'ImGui::TextWrapped("%s", i18n::tr("REFramework is currently initializing...").c_str());',
     "正在初始化"),
    ("REFramework.cpp",
     b'ImGui::TextWrapped("This menu will close after initialization if you have the remember option enabled.");',
     b'ImGui::TextWrapped("%s", i18n::tr("This menu will close after initialization if you have the remember option enabled.").c_str());',
     "初始化后自动关闭"),
    ("REFramework.cpp",
     b'ImGui::TextWrapped("REFramework error: %s", m_error.c_str());',
     b'ImGui::TextWrapped(i18n::tr("REFramework error: %s").c_str(), m_error.c_str());',
     "错误信息"),
    ("REFramework.cpp",
     b'if (!ImGui::CollapsingHeader("About")) {',
     b'if (!ImGui::CollapsingHeader(i18n::tr("About").c_str())) {',
     "About 标题"),
    ("REFramework.cpp",
     b'ImGui::Text("Author: praydog");',
     b'ImGui::Text("%s", i18n::tr("Author: praydog").c_str());',
     "作者"),
    ("REFramework.cpp",
     b'ImGui::Text("Inspired by the Kanan project.");',
     b'ImGui::Text("%s", i18n::tr("Inspired by the Kanan project.").c_str());',
     "灵感来源"),
    ("REFramework.cpp",
     b'ImGui::Text("Branch: %s", REF_BRANCH);',
     b'ImGui::Text(i18n::tr("Branch: %s").c_str(), REF_BRANCH);',
     "分支"),
    ("REFramework.cpp",
     b'ImGui::Text("Commits: %i", REF_TOTAL_COMMITS);',
     b'ImGui::Text(i18n::tr("Commits: %i").c_str(), REF_TOTAL_COMMITS);',
     "提交数"),
    ("REFramework.cpp",
     b'ImGui::Text("Commit hash: %s", std::format("{:.8}", REF_COMMIT_HASH).c_str());',
     b'ImGui::Text(i18n::tr("Commit hash: %s").c_str(), std::format("{:.8}", REF_COMMIT_HASH).c_str());',
     "提交哈希"),
    ("REFramework.cpp",
     b'ImGui::Text("Tag: %s", REF_TAG);',
     b'ImGui::Text(i18n::tr("Tag: %s").c_str(), REF_TAG);',
     "标签"),
    ("REFramework.cpp",
     b'ImGui::Text("Commits past tag: %i", REF_COMMITS_PAST_TAG);',
     b'ImGui::Text(i18n::tr("Commits past tag: %i").c_str(), REF_COMMITS_PAST_TAG);',
     "标签后提交数"),
    ("REFramework.cpp",
     b'ImGui::Text("Build date: %s", REF_BUILD_DATE);',
     b'ImGui::Text(i18n::tr("Build date: %s").c_str(), REF_BUILD_DATE);',
     "构建日期"),
    ("REFramework.cpp",
     b'ImGui::Text("Build time: %s", REF_BUILD_TIME);',
     b'ImGui::Text(i18n::tr("Build time: %s").c_str(), REF_BUILD_TIME);',
     "构建时间"),
    ("REFramework.cpp",
     b'if (ImGui::TreeNode("Licenses")) {',
     b'if (ImGui::TreeNode(i18n::tr("Licenses").c_str())) {',
     "开源许可"),
    # ---------- mod 标题（CollapsingHeader(get_name())） ----------
    ("mods/Camera.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "相机标题"),
    ("mods/DeveloperTools.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "开发者工具标题"),
    ("mods/FaultyFileDetector.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "损坏文件检测标题"),
    ("mods/FirstPerson.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "第一人称标题"),
    ("mods/FreeCam.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "自由视角标题"),
    ("mods/Graphics.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "图形设置标题"),
    ("mods/LooseFileLoader.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "散装文件加载标题"),
    ("mods/ManualFlashlight.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "手动手电筒标题"),
    ("mods/PluginLoader.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "插件加载标题"),
    ("mods/Scene.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "场景标题"),
    ("mods/ScriptRunner.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "脚本运行器标题"),
    ("mods/VR.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "VR 标题"),
    ("mods/tools/ChainViewer.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "链查看器标题"),
    ("mods/tools/GameObjectsDisplay.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "游戏对象显示标题"),
    ("mods/tools/ObjectExplorer.cpp", b'ImGui::CollapsingHeader(get_name().data())',
     b'ImGui::CollapsingHeader(i18n::tr(get_name()).c_str())', "对象浏览器标题"),
    # ---------- Camera.cpp 说明文字 ----------
    ("mods/Camera.cpp",
     b'ImGui::TextWrapped("Make sure to tick \\"Enabled\\" for any of the below settings to take effect.");',
     b'ImGui::TextWrapped("%s", i18n::tr("Make sure to tick \\"Enabled\\" for any of the below settings to take effect.").c_str());',
     "相机说明1"),
    ("mods/Camera.cpp",
     b'ImGui::TextWrapped("These below settings are separate and do not require \\"Enabled\\" to be ticked.");',
     b'ImGui::TextWrapped("%s", i18n::tr("These below settings are separate and do not require \\"Enabled\\" to be ticked.").c_str());',
     "相机说明2"),
    # ---------- Graphics.cpp 折叠节点 ----------
    ("mods/Graphics.cpp", b'ImGui::TreeNode("RE4 Scope Tweaks")',
     b'ImGui::TreeNode(i18n::tr("RE4 Scope Tweaks").c_str())', "RE4 瞄准镜"),
    ("mods/Graphics.cpp", b'ImGui::TreeNode("Ultrawide/FOV Options")',
     b'ImGui::TreeNode(i18n::tr("Ultrawide/FOV Options").c_str())', "带鱼屏/FOV"),
    ("mods/Graphics.cpp", b'ImGui::TreeNode("GUI Options")',
     b'ImGui::TreeNode(i18n::tr("GUI Options").c_str())', "界面选项"),
    ("mods/Graphics.cpp", b'ImGui::TreeNode("Ray Tracing Tweaks")',
     b'ImGui::TreeNode(i18n::tr("Ray Tracing Tweaks").c_str())', "光追微调"),
    ("mods/Graphics.cpp", b'ImGui::TreeNode("Shader Playground")',
     b'ImGui::TreeNode(i18n::tr("Shader Playground").c_str())', "着色器游乐场"),
    # ---------- Hooks.cpp 性能面板 ----------
    ("mods/Hooks.cpp", b'ImGui::CollapsingHeader("Performance")',
     b'ImGui::CollapsingHeader(i18n::tr("Performance").c_str())', "性能标题"),
    ("mods/Hooks.cpp", b'ImGui::Checkbox("Enable Profiling", &m_profiling_enabled);',
     b'ImGui::Checkbox(i18n::tr("Enable Profiling").c_str(), &m_profiling_enabled);', "启用性能分析"),
    ("mods/Hooks.cpp", b'ImGui::Text("Application Entry Times");',
     b'ImGui::Text("%s", i18n::tr("Application Entry Times").c_str());', "应用入口耗时"),
    # ---------- LooseFileLoader.cpp ----------
    ("mods/LooseFileLoader.cpp",
     b'ImGui::TextWrapped("Failed to hook successfully. This mod will not work.");',
     b'ImGui::TextWrapped("%s", i18n::tr("Failed to hook successfully. This mod will not work.").c_str());',
     "hook 失败提示"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TextWrapped("Files encountered: %d", m_files_encountered);',
     b'ImGui::TextWrapped(i18n::tr("Files encountered: %d").c_str(), m_files_encountered);', "遇到文件数"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TextWrapped("Loose files loaded: %d", m_loose_files_loaded);',
     b'ImGui::TextWrapped(i18n::tr("Loose files loaded: %d").c_str(), m_loose_files_loaded);', "已加载散装文件数"),
    ("mods/LooseFileLoader.cpp", b'ImGui::Button("Clear stats")',
     b'ImGui::Button(i18n::tr("Clear stats").c_str())', "清除统计按钮"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TreeNode("Debug")',
     b'ImGui::TreeNode(i18n::tr("Debug").c_str())', "调试节点"),
    ("mods/LooseFileLoader.cpp", b'ImGui::Checkbox("Enable file cache", &m_enable_file_cache);',
     b'ImGui::Checkbox(i18n::tr("Enable file cache").c_str(), &m_enable_file_cache);', "文件缓存"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TextWrapped("Cache hits: %d", m_cache_hits);',
     b'ImGui::TextWrapped(i18n::tr("Cache hits: %d").c_str(), m_cache_hits);', "缓存命中"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TextWrapped("Uncached hits: %d", m_uncached_hits);',
     b'ImGui::TextWrapped(i18n::tr("Uncached hits: %d").c_str(), m_uncached_hits);', "未缓存命中"),
    ("mods/LooseFileLoader.cpp", b'ImGui::Button("Clear existence cache")',
     b'ImGui::Button(i18n::tr("Clear existence cache").c_str())', "清除存在缓存"),
    ("mods/LooseFileLoader.cpp",
     b'ImGui::Text("Logs all accessed files to <game_dir>/reframework_accessed_files.txt");',
     b'ImGui::Text("%s", i18n::tr("Logs all accessed files to <game_dir>/reframework_accessed_files.txt").c_str());',
     "访问文件日志说明"),
    ("mods/LooseFileLoader.cpp",
     b'ImGui::Text("Logs loaded loose files to <game_dir>/reframework_loose_files.txt");',
     b'ImGui::Text("%s", i18n::tr("Logs loaded loose files to <game_dir>/reframework_loose_files.txt").c_str());',
     "散装文件日志说明"),
    ("mods/LooseFileLoader.cpp", b'ImGui::Checkbox("Show recent files", &m_show_recent_files);',
     b'ImGui::Checkbox(i18n::tr("Show recent files").c_str(), &m_show_recent_files);', "显示最近文件"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TreeNode("Recent accessed files")',
     b'ImGui::TreeNode(i18n::tr("Recent accessed files").c_str())', "最近访问文件"),
    ("mods/LooseFileLoader.cpp", b'ImGui::TreeNode("Recent loose files")',
     b'ImGui::TreeNode(i18n::tr("Recent loose files").c_str())', "最近散装文件"),
    # ---------- IntegrityCheckBypass.cpp ----------
    ("mods/IntegrityCheckBypass.cpp", b'ImGui::CollapsingHeader("PAK Directory Loading")',
     b'ImGui::CollapsingHeader(i18n::tr("PAK Directory Loading").c_str())', "PAK 目录加载"),
    ("mods/IntegrityCheckBypass.cpp", b'ImGui::Text("Restart the game to apply changes.");',
     b'ImGui::Text("%s", i18n::tr("Restart the game to apply changes.").c_str());', "重启生效"),
    ("mods/IntegrityCheckBypass.cpp", b'ImGui::TreeNode("List of custom PAKs loaded:")',
     b'ImGui::TreeNode(i18n::tr("List of custom PAKs loaded:").c_str())', "自定义 PAK 列表"),
    # ---------- PluginLoader.cpp ----------
    ("mods/PluginLoader.cpp", b'ImGui::Text("Loaded plugins:");',
     b'ImGui::Text("%s", i18n::tr("Loaded plugins:").c_str());', "已加载插件"),
    ("mods/PluginLoader.cpp", b'ImGui::Text("No plugins loaded.");',
     b'ImGui::Text("%s", i18n::tr("No plugins loaded.").c_str());', "未加载插件"),
    ("mods/PluginLoader.cpp", b'ImGui::Text("Errors:");',
     b'ImGui::Text("%s", i18n::tr("Errors:").c_str());', "错误"),
    ("mods/PluginLoader.cpp", b'ImGui::Text("Warnings:");',
     b'ImGui::Text("%s", i18n::tr("Warnings:").c_str());', "警告"),
    # ---------- ScriptRunner.cpp ----------
    ("mods/ScriptRunner.cpp",
     b'ImGui::TextWrapped("Online match detected. Scripts will not be loaded. Existing scripts have been unloaded.");',
     b'ImGui::TextWrapped("%s", i18n::tr("Online match detected. Scripts will not be loaded. Existing scripts have been unloaded.").c_str());',
     "在线对局提示"),
    ("mods/ScriptRunner.cpp", b'ImGui::Button("Run script")',
     b'ImGui::Button(i18n::tr("Run script").c_str())', "运行脚本"),
    ("mods/ScriptRunner.cpp", b'ImGui::Button("Reset scripts")',
     b'ImGui::Button(i18n::tr("Reset scripts").c_str())', "重置脚本"),
    ("mods/ScriptRunner.cpp", b'ImGui::Button("Spawn Debug Console")',
     b'ImGui::Button(i18n::tr("Spawn Debug Console").c_str())', "调试控制台"),
    ("mods/ScriptRunner.cpp", b'ImGui::TextWrapped("Last Error Time: %.2f seconds ago", sec);',
     b'ImGui::TextWrapped(i18n::tr("Last Error Time: %.2f seconds ago").c_str(), sec);', "上次错误时间"),
    ("mods/ScriptRunner.cpp", b'ImGui::TextWrapped("Last Script Error: %s", m_last_script_error.data());',
     b'ImGui::TextWrapped(i18n::tr("Last Script Error: %s").c_str(), m_last_script_error.data());', "上次脚本错误"),
    ("mods/ScriptRunner.cpp", b'ImGui::TextWrapped("No Script Errors... yet!");',
     b'ImGui::TextWrapped("%s", i18n::tr("No Script Errors... yet!").c_str());', "暂无脚本错误"),
    ("mods/ScriptRunner.cpp", b'ImGui::Text("Known scripts:");',
     b'ImGui::Text("%s", i18n::tr("Known scripts:").c_str());', "已知脚本"),
    ("mods/ScriptRunner.cpp", b'ImGui::Text("No scripts loaded.");',
     b'ImGui::Text("%s", i18n::tr("No scripts loaded.").c_str());', "未加载脚本"),
    ("mods/ScriptRunner.cpp", b'ImGui::CollapsingHeader("Script Generated UI")',
     b'ImGui::CollapsingHeader(i18n::tr("Script Generated UI").c_str())', "脚本生成界面标题"),
    # ---------- FaultyFileDetector.cpp ----------
    ("mods/FaultyFileDetector.cpp", b'ImGui::TextWrapped("Error: %s", m_blocking_error->c_str());',
     b'ImGui::TextWrapped(i18n::tr("Error: %s").c_str(), m_blocking_error->c_str());', "错误"),
    ("mods/FaultyFileDetector.cpp",
     b'ImGui::TextWrapped("Total faulty files encountered: %zu", m_faulty_files.size());',
     b'ImGui::TextWrapped(i18n::tr("Total faulty files encountered: %zu").c_str(), m_faulty_files.size());',
     "损坏文件总数"),
    ("mods/FaultyFileDetector.cpp", b'ImGui::TextWrapped("No faulty files detected!");',
     b'ImGui::TextWrapped("%s", i18n::tr("No faulty files detected!").c_str());', "未检测到损坏文件"),
    ("mods/FaultyFileDetector.cpp", b'ImGui::TextWrapped("Faulty files detected!");',
     b'ImGui::TextWrapped("%s", i18n::tr("Faulty files detected!").c_str());', "检测到损坏文件"),
    ("mods/FaultyFileDetector.cpp", b'ImGui::TreeNode("Show recent##ShowRecentFaultyFiles")',
     b'ImGui::TreeNode(i18n::tr("Show recent##ShowRecentFaultyFiles").c_str())', "显示最近"),
    ("mods/FaultyFileDetector.cpp", b'ImGui::TextWrapped("... and %zu more", files.size() - count_to_display);',
     b'ImGui::TextWrapped(i18n::tr("... and %zu more").c_str(), files.size() - count_to_display);', "还有更多"),
    # ---------- Mod.hpp 键绑定 ----------
    ("Mod.hpp", b'ImGui::Text("Press any key...");',
     b'ImGui::Text("%s", i18n::tr("Press any key...").c_str());', "按下任意键"),
    ("Mod.hpp", b'ImGui::Text("Not bound");',
     b'ImGui::Text("%s", i18n::tr("Not bound").c_str());', "未绑定"),
]

# 需要补 #include "I18N.hpp" 的文件（Mod.hpp 已含，其子文件通过各自 hpp 链可见，
# 但 .cpp 直接用 ImGui 的这些文件里凡是没有都补上，防止间接包含缺失）
INCLUDE_AFTER = {
    "REFramework.cpp": b'#include "REFramework.hpp"\r\n',
}

def main():
    by_file = {}
    for f, old, new, desc in PATCHES:
        by_file.setdefault(f, []).append((old, new, desc))

    fail = 0
    total = 0
    for f, items in sorted(by_file.items()):
        path = os.path.normpath(os.path.join(SRC, f))
        data = io.open(path, "rb").read()
        for old, new, desc in items:
            n = data.count(old)
            total += 1
            if n != 1:
                print(f"[FAIL] {f} :: {desc} -> 命中 {n} 次（期望 1）")
                fail += 1
                continue
            data = data.replace(old, new)
        # 补 include
        inc = INCLUDE_AFTER.get(f)
        if inc and inc not in data:
            if inc in data:
                pass
            else:
                data = data.replace(inc, inc + b'#include "I18N.hpp"\r\n', 1)
                print(f"[INC ] {f} 已补 #include I18N.hpp")
        io.open(path, "wb").write(data)
        print(f"[OK  ] {f}: {len(items)} 处补丁")
    print()
    print(f"总计 {total} 处, 失败 {fail}")
    sys.exit(1 if fail else 0)

if __name__ == "__main__":
    main()
