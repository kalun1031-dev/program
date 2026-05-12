# program
本项目为AGV（自动导引车）控制系统，运行于NVIDIA Jetson Nano平台，负责与STM32F407VET6下位机进行通信，并控制ZDT系列步进电机驱动器
# AGV控制系统 - 项目文档

## 项目概述

本项目为AGV（自动导引车）控制系统，运行于NVIDIA Jetson Nano平台，负责与STM32F407VET6下位机进行通信，并控制ZDT系列步进电机驱动器。

### 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    Jetson Nano (上位机/主控)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │  视觉处理    │  │  任务调度    │  │     通信协议         │ │
│  │  USB摄像头   │  │  状态机     │  │  统一9字节数据包     │ │
│  └──────────────┘  └──────────────┘  └──────────┬───────────┘ │
│                                                   │              │
│                     ┌─────────────────────────────┼──────────────┤
│                     │                   UART5    │              │
└─────────────────────┼───────────────────────────┼──────────────┘
                      │                           │
                      ▼                           ▼
              ┌───────────────┐          ┌───────────────┐
              │   STM32F407   │          │     ZDT      │
              │    下位机     │          │  步进电机    │
              │               │          │   驱动器     │
              └───────────────┘          └───────────────┘
                      │
                      ▼
              ┌───────────────┐
              │    HWT101     │
              │   陀螺仪      │
              └───────────────┘
```

---

## 目录结构

```
2025GongChuang_AGV-main/
│
├── 2025GongChuang_AGV-main/
│   │
│   ├── 程序/
│   │   ├── 上位机/国赛决赛/          # Jetson Nano 主程序
│   │   │   ├── main.py               # 程序入口
│   │   │   ├── model.py              # 数据模型定义
│   │   │   ├── presenter.py          # 业务逻辑控制器
│   │   │   ├── task.py               # 任务状态机
│   │   │   ├── stm32.py              # STM32通信控制器
│   │   │   ├── ZDT.py                # ZDT步进电机控制
│   │   │   ├── comm_protocol.py       # 通信协议实现
│   │   │   ├── data_converter.py      # 数据格式转换工具
│   │   │   ├── video_processor.py     # 视频处理与二维码识别
│   │   │   ├── video_window.py        # 视频显示窗口
│   │   │   ├── robocal.py             # 机械臂运动学计算
│   │   │   ├── positional_PID.py      # PID控制器
│   │   │   ├── matter_params.py       # 物料参数配置
│   │   │   ├── detect_platform.py     # 平台自动检测
│   │   │   ├── bluetooth_client.py    # 蓝牙通信模块
│   │   │   ├── config/
│   │   │   │   └── communication_config.py  # 通信配置管理
│   │   │   └── HMI/                   # 人机界面
│   │   │       ├── hmi_view.py        # HMI视图
│   │   │       ├── Ui_hmi_view.py    # UI生成器
│   │   │       └── QtMyWidgets.py    # 自定义Qt组件
│   │   │
│   │   └── 下位机/Chassis_v2.0/      # STM32下位机程序
│   │       ├── Drive/
│   │       │   ├── Include/           # 头文件
│   │       │   │   ├── jetson.h       # Jetson通信接口
│   │       │   │   ├── comm_protocol.h # 通信协议头文件
│   │       │   │   ├── motor.h        # 电机驱动
│   │       │   │   ├── Servo.h        # 舵机控制
│   │       │   │   ├── hwt101.h      # 陀螺仪
│   │       │   │   ├── OLED.h        # OLED显示
│   │       │   │   └── ...
│   │       │   └── Source/            # 源文件
│   │       │       ├── jetson.c       # Jetson通信实现
│   │       │       ├── comm_protocol.c # 协议实现
│   │       │       └── ...
│   │       ├── MY/
│   │       │   └── main.c            # 主程序
│   │       └── Project/              # Keil工程文件
│   │
│   ├── README_JETSON.md              # Jetson Nano详细部署指南
│   ├── JETSON_CONFIG.md              # Jetson Nano配置说明
│   ├── JETSON_QUICK_START.md         # 快速开始指南
│   ├── setup_jetson.sh               # 环境配置脚本
│   ├── run_jetson.sh                 # 启动脚本
│   ├── requirements_jetson.txt       # Python依赖列表
│   └── detect_platform.py            # 平台检测脚本
│
└── (其他文件)
```

---

## 通信协议

### 数据包格式

**统一9字节数据包格式**：

| 字节索引 | 内容 | 说明 |
|:--------:|:----:|:-----|
| 0 | 0x39 | 包头（固定） |
| 1 | Command | 命令类型 |
| 2-7 | Data[6] | 6字节数据负载 |
| 8 | 0xFF | 包尾（固定） |

### 命令类型定义

| 命令 | 代码 | 功能 | 数据格式 |
|:----:|:----:|:----:|:--------|
| CMD_SERVO_MOVE | 0x41 | 舵机控制 | [addr][angle_L][angle_H][0][0][0] |
| CMD_CIRCLE_CENTER | 0x31 | 圆心设置 | [x_L][x_H][y_L][y_H][0][0] |
| CMD_POS_CALI | 0x32 | 位置标定 | [enable][direction][0][0][0][0] |
| CMD_CLEAR_GYRO | 0x51 | 陀螺清零 | [state][0][0][0][0][0] |
| CMD_MOVE_ABS | 0x21 | 绝对移动 | [x_L][x_H][y_L][y_H][time][0] |
| CMD_MOVE_REL | 0x22 | 相对移动 | [x_L][x_H][y_L][y_H][time][0] |
| CMD_ROTATE | 0x61 | 车辆旋转 | [angle_L][angle_H][speed][0][0][0] |
| CMD_LED | 0x71 | LED控制 | [state][0][0][0][0][0] |

### 通信接口

| 接口 | 设备路径 | 波特率 | 用途 |
|:----:|:--------:|:------:|:-----|
| UART5 | - | 115200 | Jetson与STM32通信 |
| UART4 | - | 115200 | STM32与HWT101陀螺仪通信 |

### 响应协议

下位机响应到位信号：

| 信号 | 字节序列 | 说明 |
|:----:|:--------:|:-----|
| CarReached | 39 FF FF 39 | 小车移动到位 |
| RotateReached | 40 FF FF 40 | 小车旋转到位 |

---

## 硬件规格

### 主控单元

| 组件 | 型号 | 规格 |
|:----:|:----:|:-----|
| 上位机 | NVIDIA Jetson Nano | 4GB/2GB, 128核心Maxwell GPU |
| 下位机 | STM32F407VET6 | 84MHz, 512KB Flash, LQFP-100 |

### 执行器

| 组件 | 数量 | 规格 |
|:----:|:----:|:-----|
| 步进电机 | 4 | 4相, 1.8°步距角, 12V |
| 舵机 | 4 | MG996R, 金属齿轮, 0-270° |
| 电机驱动器 | 4 | A4988/DRV8825 |

### 传感器

| 组件 | 型号 | 规格 |
|:----:|:----:|:-----|
| 陀螺仪 | HWT101 | UART, 115200, 100Hz, ±2000°/s |
| 主摄像头 | USB摄像头 | 物料识别 |
| 二维码摄像头 | USB摄像头 | 二维码扫描 |

### 显示

| 组件 | 型号 | 规格 |
|:----:|:----:|:-----|
| OLED | SSD1306 | 0.96寸, 128×64, I2C接口 |
| 状态LED | 贴片LED | PC13, 红色 |
| 补光LED | 白光LED | PC5, 高亮度 |

---

## 部署指南

### Jetson Nano环境配置

#### 1. 系统要求

- NVIDIA Jetson Nano 4GB 或 2GB
- SD卡至少64GB（建议128GB）
- JetPack SDK 4.6+
- Python 3.6+

#### 2. 自动配置（推荐）

```bash
# 克隆项目
cd ~
git clone <repository_url>
cd 2025GongChuang_AGV-main/2025GongChuang_AGV-main

# 运行自动配置脚本
chmod +x setup_jetson.sh
./setup_jetson.sh
```

#### 3. 手动配置

```bash
# 更新系统包
sudo apt update
sudo apt upgrade -y

# 安装基础依赖
sudo apt install -y python3-dev python3-pip libatlas-base-dev
sudo apt install -y libjasper-dev libtiff5-dev libqtgui5

# 安装Python依赖
pip3 install pyserial numpy opencv-python-headless PySide6 pyzbar pillow

# 配置用户权限
sudo usermod -a -G dialout $USER
sudo usermod -a -G video $USER
```

#### 4. 性能优化

```bash
# 设置最大性能模式
sudo nvpmodel -m 0

# 锁定最高频率
sudo jetson_clocks

# 监控状态
sudo tegrastats
```

#### 5. 运行程序

```bash
# 使用启动脚本
chmod +x run_jetson.sh
./run_jetson.sh

# 或手动运行
cd 程序/上位机/国赛决赛
python3 main.py
```

### STM32下位机部署

1. 使用Keil MDK打开 `Project/STM32F407.uvprojx`
2. 编译项目
3. 通过ST-Link或J-Link下载到STM32F407VET6
4. 确保UART5连接正确（PD2=RX, PC12=TX）

---

## 使用说明

### 平台选择

程序支持多平台自动检测，也可在 `model.py` 中手动设置：

```python
class RobotModel:
    def __init__(self):
        # 0 = Windows
        # 1 = Linux
        # 2 = Jetson Nano
        self.platform = 2
```

### 串口配置

| 平台 | STM32串口 | ZDT串口 |
|:----:|:---------:|:-------:|
| Windows | COMx | COMx |
| Linux | /dev/ttyUSB0 | /dev/ttyUSB1 |
| Jetson Nano | /dev/ttyTHS1 | /dev/ttyTHS0 |

### 常用控制命令

```python
from stm32 import STM32Controller

controller = STM32Controller(use_bluetooth=False)

# 舵机控制
controller.Servo_Move(addr=1, angle=180.0)

# 夹爪控制
controller.Gripper_En(sta=1)  # 1=闭合, 0=打开, 2=半闭合

# 车辆移动
controller.CarMove_Rel(XYt=[100, 100, 5])  # 相对移动
controller.CarMove_Abs(XYt=[500, 500, 10])  # 绝对移动

# 车辆旋转
controller.Car_Rotate(angle=90, speed=50)

# LED控制
controller.LED_En(state=1)
```

---

## 故障排查

### 常见问题

#### 1. 摄像头无法打开

```bash
# 检查设备
ls -la /dev/video*

# 测试摄像头
nvgstcapture-1.0

# 检查权限
groups $USER
```

#### 2. 串口连接失败

```bash
# 列出串口设备
ls -la /dev/tty*

# 检查权限
ls -l /dev/ttyTHS1
sudo chmod 666 /dev/ttyTHS1

# 检查串口被占用
lsof /dev/ttyTHS1
```

#### 3. 蓝牙连接失败

```bash
# 绑定rfcomm设备
sudo rfcomm bind 0 <MAC地址>

# 检查绑定状态
rfcomm
```

#### 4. 程序运行缓慢

```bash
# 启用最大性能
sudo nvpmodel -m 0
sudo jetson_clocks

# 监控资源使用
top
free -h
sudo tegrastats
```

### 调试技巧

1. **串口调试**：使用 `minicom` 或 `cutecom` 验证通信
2. **数据监控**：程序会自动打印接收到的HEX数据
3. **日志记录**：检查控制台输出获取错误信息

---

## 项目文件说明

### 核心模块

| 文件 | 功能 | 依赖 |
|:----:|:----:|:----:|
| main.py | 程序入口，初始化各模块 | model, presenter |
| model.py | 全局数据模型，Qt信号槽机制 | PySide6 |
| presenter.py | 应用控制器，协调各模块 | model, stm32, ZDT |
| task.py | 任务状态机，控制任务流程 | model |
| stm32.py | STM32通信，支持蓝牙/串口 | pyserial, comm_protocol |
| comm_protocol.py | 通信协议打包/解析 | - |
| ZDT.py | ZDT步进电机控制 | pyserial |
| video_processor.py | 视频处理和二维码识别 | cv2, pyzbar |

### 辅助模块

| 文件 | 功能 |
|:----:|:-----|
| data_converter.py | 数据格式转换工具 |
| detect_platform.py | 平台自动检测 |
| bluetooth_client.py | 蓝牙通信管理 |
| robocal.py | 机械臂运动学计算 |
| positional_PID.py | 位置式PID控制器 |
| matter_params.py | 物料参数配置 |

---

## 维护指南

### 代码规范

1. **缩进**：使用4空格
2. **命名**：驼峰命名法
3. **注释**：关键函数添加docstring
4. **类型提示**：建议使用类型注解

### 版本管理

```bash
# 查看当前分支
git branch

# 查看修改状态
git status

# 提交更改
git add .
git commit -m "描述"

# 推送更改
git push
```

### 性能优化建议

1. **CPU优化**：
   - 使用多线程分配工作负载
   - 降低图像处理分辨率
   - 使用TensorRT进行推理加速

2. **内存优化**：
   - 使用 `opencv-python-headless`
   - 限制帧队列大小
   - 定期清理Python缓存

3. **网络优化**：
   - 使用有线连接
   - 禁用不必要的网络服务

---

## 更新日志

| 日期 | 版本 | 更新内容 |
|:----:|:----:|:---------|
| 2026-05-06 | 2.0.0 | 统一通信协议，集成适配Chassis_v2.0 |
| 2026-05-01 | 1.0.0 | 初始版本，支持Jetson Nano部署 |

---

## 许可证

本项目仅供学习和技术交流使用。

---

**文档版本**: 2.0.0
**最后更新**: 2026-05-06
**适用平台**: NVIDIA Jetson Nano, Windows, Linux
**协议版本**: COMM_PROTOCOL_V2.0
