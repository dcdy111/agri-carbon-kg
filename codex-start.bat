@echo off
chcp 65001 >nul
title Codex CLI - BeeCode API
echo ========================================
echo     Codex CLI - BeeCode API 配置
echo ========================================
echo.
echo 正在设置环境变量并启动 Codex...
echo.

set OPENAI_BASE_URL=https://beecode.cc/v1
set OPENAI_API_KEY=sk-7cb30098135aad5c44a191ad97e8c232f7a47353cfabc2a1c825edb9a3e59033

codex

pause
