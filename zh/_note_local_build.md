
## 本地编译 REFramework 成功（20:24）——彻底摆脱云端 CI
产物：REFramework/build/bin/REFramework/dinput8.dll 22.1MB，zh-CN@19777332；已装进游戏目录（原版备份 bak-20260914-163244 保留）。
本地全流程 ~4.5 分钟（云端 CI 要 15-20 分钟）。入口：python tools/build_local.py（--configure-only / --build-only / --dll）

### 七道关卡与解法（按踩坑顺序）
1. **cmake.toml 声明 C# 语言**（languages=["CXX","C","CSharp"]）→ BuildTools 无 .NET Framework 引用程序集，报 MSB3644。
   解法：build_local.py 临时把该行改成 ["CXX","C"]，构建完自动还原（仓库源码不变）。
2. **FetchContent 要联网**（8 个依赖 + zydis 内部的 zycore）→ 本机代理对 GitHub git 协议 502。
   解法：tools/fetch_deps.py + fetch_zycore.py + fetch_submodules.py 下 zip 解压到 tools/_deps/<name>（带 .commit 标记），
   configure 时用 -DFETCHCONTENT_SOURCE_DIR_<UPPER>=<dir> 喂给 CMake，完全离线。
3. **cmkr 引导器也要联网** → tools/bootstrap_cmkr.py 自己编译一份 cmkr 放进缓存目录，第二次就跳过下载。
4. **MSB6001 CL.exe 命令行开关无效 / 已添加项字典中的关键字** —— **真凶是环境变量大小写重名**（Path/PATH、http_proxy/HTTP_PROXY）。
   MSBuild 用**区分大小写**的 Hashtable 构造子进程环境，重名直接抛异常，表现为「找不到编译器」。
   解法：build_local.py::raw_environ() 用 cmd 的 set 输出拿真实键名，去重后 env= 传给 subprocess（205 个变量，零重名）。
   注意：Python 的 os.environ 在 Windows 会把键名全转大写，看不出重名，必须走 cmd 的 set 输出。
5. **硬编码的 directxtk12-src 路径**：源码写死 `#include <../../directxtk12-src/Inc/...>`，依赖 FetchContent 把源码下载到
   build/_deps/directxtk12-src。用了 FETCHCONTENT_SOURCE_DIR 后这个 -src 目录不会生成 → C1083。
   解法：把 Inc/Src（合计 1.9MB）复制到 tools/_deps/directxtk12-src/，并在 CMAKE_CXX_FLAGS 加 /I 指向 tools/_deps/directxtk12。
   坑：mklink /J 建联接在本环境失败（ERROR_INVALID_NAME），只能复制。
6. **MSVC C4819 + 1800 条假语法错误**：I18N.hpp 是 UTF-8 无 BOM，MSVC 按代码页 936(GBK) 解析，
   中文注释里的字节被误判成续行符，把后面 7 行代码吞进注释 → 行号整体错位、struct/函数声明全崩。
   解法：CMAKE_CXX_FLAGS 加 **/utf-8**。**必须保留 CMake 默认值** /DWIN32 /D_WINDOWS /GR /EHsc（丢了 /EHsc 编译不过）。
   判断依据：报错行号与磁盘内容系统性偏移 ~7 行 + 大量 C2143/C4430/C2447，且第一条是 C4819。
7. **cmkr 生成的 CMakeLists.txt 是显式文件清单**，新增 .cpp 不会自动进 → I18N 做成 header-only（全文 inline + 函数内 static）。

### 复现命令
    python tools/fetch_submodules.py      # 4 个空子模块（glm/imgui/minhook/spdlog）
    python tools/fetch_deps.py            # 8 个 FetchContent 依赖（+zydis）
    python tools/fetch_zycore.py          # zydis 的 zycore 子模块
    python tools/bootstrap_cmkr.py        # 离线编 cmkr
    python tools/build_local.py           # configure + build
    python tools/deploy.py --install-dll  # 备份原版 + 安装
