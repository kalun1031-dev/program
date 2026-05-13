#!/bin/bash
# AGV 上位机启动脚本 - 适配 Jetson Nano 平台
set -e

# 切换到脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

# Jetson Nano 性能优化
if [ -f /etc/nv_tegra_release ]; then
    echo "检测到 Jetson Nano 平台，应用性能优化..."
    # 设置 CPU 为高性能模式
    sudo nvpmodel -m 0 2>/dev/null || true
    # 设置最大CPU频率
    sudo jetson_clocks 2>/dev/null || true
    # 增大串口缓冲区
    sudo sysctl -w net.core.rmem_max=262144 2>/dev/null || true
    echo "Jetson Nano 性能优化完成"
fi

# 设置显示环境变量
export DISPLAY="${DISPLAY:-:0}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"

# 运行主程序
echo "启动 AGV 上位机..."
exec /usr/bin/python3 main.py
