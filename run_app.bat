@echo off
chcp 65001 > nul
title Classroom Manager - ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន
echo កំពុងដំណើរការកម្មវិធីគ្រប់គ្រងថ្នាក់រៀន...
python "%~dp0main.py"
if %errorlevel% neq 0 (
    echo.
    echo មានបញ្ហាក្នុងការដំណើរការកម្មវិធី!
    pause
)
