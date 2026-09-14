@echo off
chcp 936 >nul
title REFramework 中文 dll 云端编译
cd /d "%~dp0"

echo ============================================================
echo   REFramework 中文 dll —— 云端编译
echo ============================================================
echo.
echo   第 1 步：拿一个 classic token
echo.
echo   我现在帮你打开生成页面，权限已经预勾好了。
echo   打开后你只要做两件事：
echo.
echo     A. 拉到页面最底下
echo.
echo     B. 点绿色的 [ Generate token ]
echo.
echo     C. 复制那串 ghp_ 开头的长字符
echo        （不是上面那个 Note 输入框里的名字）
echo.
echo   ★ 如果打开后那一堆勾选框是空的，手动勾这两个：
echo        [x] repo      （点它会自动勾上里面全部子项）
echo        [x] workflow
echo     其余一律不勾。
echo.
echo   看不懂？打开这个图文说明：
echo     %~dp0怎么拿token.html
echo.
echo ============================================================
echo.
echo   正在打开浏览器...
start "" "https://github.com/settings/tokens/new?description=REFramework-ZH&scopes=repo,workflow"
echo.
echo   如果浏览器没反应，手动打开这个网址：
echo     https://github.com/settings/tokens/new
echo.
echo ------------------------------------------------------------
echo.
set "GH_TOKEN="
set /p GH_TOKEN=   把 token 粘到这里（点右键粘贴），然后按回车:
if not defined GH_TOKEN (
  echo.
  echo   没有输入 token，已取消。
  pause
  exit /b 1
)
echo.
echo   开始：建仓库 -^> 推送 -^> 云端编译 -^> 下载
echo   编译大约 10-20 分钟，期间不要关这个窗口。
echo.
"C:\Users\35161\AppData\Local\Programs\Python\Python312\python.exe" "%~dp0tools\make_repo_and_push.py" "%GH_TOKEN%"
echo.
echo ------------------------------------------------------------
echo   结束。上面的输出请复制给 AI 看。
echo.
echo   别忘了去删掉这个 token：
echo     https://github.com/settings/tokens
echo.
pause
