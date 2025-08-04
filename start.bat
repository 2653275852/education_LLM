@echo off
REM AI教育助手启动脚本 (Windows)

REM 检查是否安装了Python 3.10
python --version | findstr "3.10" >nul 2>&1
if %errorlevel% neq 0 (
    echo 未找到Python 3.10，请安装Python 3.10
    pause
    exit /b 1
)

REM 创建虚拟环境（如果不存在）
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate

REM 安装依赖
echo 安装项目依赖...
pip install -r requirements.txt

REM 启动应用，使用localhost作为主机地址
echo 启动AI教育助手...
set APP_HOST=localhost
python main.py

pause