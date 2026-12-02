@echo off
title ComfyUI (LTX video)
cd /d "%~dp0ComfyUI_windows_portable"
echo ComfyUI aciliyor... Hazir olunca tarayicida http://127.0.0.1:8188 acilir.
echo Kapatmak icin bu pencereyi kapat.
.\python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build
pause
