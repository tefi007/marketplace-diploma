@echo off
rem Создаёт задачу планировщика Windows: ежедневная загрузка в 7:00.
rem Запускать от имени администратора не обязательно,
rem но задача создастся для текущего пользователя.
rem Перед запуском поправьте путь к проекту и пароль.

set PROJECT_DIR=C:\Users\Tefi\Desktop\Kimi_stat\marketplace_diploma

schtasks /Create /TN "Marketplace daily load" /SC DAILY /ST 07:00 ^
  /TR "\"C:\Windows\py.exe\" \"%PROJECT_DIR%\src\daily_load.py\"" ^
  /F

echo.
echo Задача создана. Проверить: планировщик задач -^> "Marketplace daily load"
echo Пароль базы задаётся переменной DB_PASSWORD в системе (setx DB_PASSWORD ...)
pause
