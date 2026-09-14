# REFramework 简体中文版

在官方 [REFramework](https://github.com/praydog/REFramework) 基础上增加**简体中文界面**，保留全部原有功能。

- 上游基线：`0a07faae46a6fc1c51cd1699a0cf99a3f9c2679f`
- 中文版提交：`ea9609cc9bcbe2d2f72706bb00f8b4d3e51e8e57`
- 首个发布版本：**v1.0**（2026-09-14）
- 已验证游戏：鬼武者 剑之道（Onimusha: Way of the Sword）

---

## 一、汉化是怎么做的

界面文字来自两个完全不同的层，必须**两层都做**才会全中文：

| 层 | 覆盖范围 | 实现方式 | 运行时读的文件 |
|---|---|---|---|
| **C++ 层** | 框架自带菜单：主窗口、Configuration、各模组标题与选项 | 绘制点包一层 `i18n::tr()`，查词典翻译 | `reframework/lang/zh-CN.txt` |
| **Lua 层** | 第三方 Lua 模组自己画的界面（如自动拾取） | 包装 `imgui.*` 绘制函数，绘制前替换文本 | `reframework/autorun/000_zh_cn.lua` |

关键设计：

- **未命中回退英文**——词典缺词不会导致崩溃或空白，只是那一条保持英文。
- **语言项持久化**——菜单里 `Language` 下拉框的选择写进 `config.ini`，切一次永久生效。
- **系统语言自动检测**——首次启动按系统语言自动选 `zh-CN`。
- **词典单文件内联**——Lua 层的词典直接内联进 `000_zh_cn.lua`，不读外部文件。这是因为 REFramework 的 Lua 沙箱把 `io.open` 的路径强制拼到 `reframework/data/` 下，且路径含 `..` 会直接抛异常炸掉整个脚本。

## 二、目录结构

```
REFramework/              源码（含 i18n 改动）
  src/I18N.hpp            翻译层（header-only，见下方注意事项）
  src/Mod.hpp             模组绘制统一出口，12 处接翻译
  src/REFramework.cpp     主窗口绘制，83 处接翻译
  dependencies/           依赖源码（已全部入库，无需拉子模块）
  zh/                     汉化工具链（词典源、构建/部署/发布脚本）
zh/                       工具链（与仓库外的工作副本同源）
  dict_source.py          词典源，改翻译就改这里
  gen_dict.py             生成双端词典 + 单文件版汉化器
  tools/build_local.py    本地编译（约 4.5 分钟）
  tools/deploy.py         安装到游戏目录 / 还原
  tools/make_release.py   打发布包
  dist/                   词典与汉化器产物
```

## 三、本地编译

相比云端 CI（15–20 分钟），本地只要 **4.5 分钟**。前置条件：VS 2022 生成工具 + MSVC + Windows SDK + CMake（VS 自带即可）。

```bat
:: 首次：拉取依赖源码（全部离线预置，无需联网编译）
python tools/fetch_submodules.py
python tools/fetch_deps.py
python tools/fetch_zycore.py
python tools/bootstrap_cmkr.py

:: 之后每次改代码
python tools/build_local.py            :: 配置 + 编译
python tools/deploy.py --install-dll   :: 备份原版并安装
python tools/make_release.py           :: 打发布包
```

常用参数：`--configure-only`、`--build-only`、`--dll`（只看产物路径）。

### 踩过的坑（改工具链前务必先看）

1. **环境变量大小写重名会炸 MSBuild**。`Path`/`PATH`、`http_proxy`/`HTTP_PROXY` 同时存在时，MSBuild 用区分大小写的 Hashtable 构造子进程环境会抛异常，表现为「找不到 C++ 编译器」。`build_local.py` 用 `cmd /c set` 取真实键名去重后重传环境。注意 Python 的 `os.environ` 在 Windows 会把键名全转大写，看不出重名。
2. **MSVC 需要 `/utf-8`**。`I18N.hpp` 是 UTF-8 无 BOM，MSVC 默认按 GBK 解析，中文注释里的字节被当成续行符吞掉后续代码行，会爆出上千条假语法错误且行号整体偏移。
3. **cmkr 生成的 `CMakeLists.txt` 是显式文件清单**，新增 `.cpp` 不会自动进编译。所以 `I18N.hpp` 做的是 header-only（全文 `inline` + 函数内 `static` 单例）。
4. **`cmake.toml` 声明了 C# 语言**，但纯 BuildTools 环境没有 .NET Framework 引用程序集。`build_local.py` 会在构建时临时摘掉 C#、结束自动还原，仓库源码不变。
5. **源码硬编码了 `<../../directxtk12-src/Inc/...>`**，离线模式不会生成该目录，需要预置。
6. **Windows 无管理员时 `mklink /J` 可能失败**，依赖目录用复制而非联接。

## 四、改翻译

改 `zh/dict_source.py` 里对应的一行，然后：

```bat
python gen_dict.py                 :: 重新生成双端词典 + 单文件汉化器
python tools/deploy.py             :: 部署到游戏目录
```

Lua 层支持热重载（改完重进游戏即可），C++ 层重进游戏生效。

想看哪些词还没翻：游戏里导出的未翻译词条会写到 `reframework/data/zh_cn_missing.txt`。

## 五、发布

`tools/make_release.py` 会生成对齐官方 Nightly 结构的 zip（约 12.8 MB）：

```
dinput8.dll                      中文版主程序
reframework_revision.txt         上游 + 中文版 commit
reframework/lang/zh-CN.txt       中文词典
reframework/autorun/000_zh_cn.lua  模组界面汉化器
使用说明.txt
```

## 六、卸载 / 还原

```bat
python tools/deploy.py --restore-dll   :: 还原原版 dll（备份带时间戳）
```

- 只关模组汉化：删 `reframework/autorun/000_zh_cn.lua`
- 只关框架汉化：菜单里 `Language` 切回 English
