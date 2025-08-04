#!/bin/bash

# AI教育助手启动脚本

# 检查是否安装了Python 3.10
if ! python3.10 --version &> /dev/null
then
    echo "未找到Python 3.10，请先安装Python 3.10"
    exit 1
fi

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3.10 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "安装项目依赖..."
pip install -r requirements.txt

# 启动应用，使用localhost作为主机地址
echo "启动AI教育助手..."
export APP_HOST=localhost
python3.10 main.py