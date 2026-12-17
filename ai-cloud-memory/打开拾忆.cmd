@echo off
setlocal
chcp 65001 >nul
title 拾忆 - MemoLeaf
echo 正在启动拾忆 MemoLeaf。使用过程中请保留本窗口，结束时请点击页面右上角的退出。
where py.exe >nul 2>nul
if errorlevel 1 goto fallback
py -3 -X utf8 -B "%~dp0scripts\app.py" --access write
goto done
:fallback
call python -X utf8 -B "%~dp0scripts\app.py" --access write
:done
if errorlevel 1 (
echo 请确认已安装 Python 3.9 或更高版本，并且上一个会话已退出。也可以把上面的提示告诉智能体。
pause
)