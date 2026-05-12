# 国赛决赛程序目录

本目录包含AGV控制系统的上位机程序，运行于NVIDIA Jetson Nano平台。

## 主要文件

| 文件 | 功能 |
|:----:|:-----|
| main.py | 程序入口 |
| model.py | 全局数据模型 |
| presenter.py | 应用控制器 |
| task.py | 任务状态机 |
| stm32.py | STM32通信控制 |
| ZDT.py | ZDT电机控制 |
| comm_protocol.py | 通信协议 |
| data_converter.py | 数据转换工具 |
| video_processor.py | 视频处理 |
| video_window.py | 视频显示 |
| robocal.py | 机械臂运动学 |
| positional_PID.py | PID控制器 |
| bluetooth_client.py | 蓝牙通信 |
| detect_platform.py | 平台检测 |
| matter_params.py | 物料参数 |
| config/communication_config.py | 通信配置 |

## HMI目录

人机界面组件：

- hmi_view.py - 主视图
- Ui_hmi_view.py - UI生成器
- QtMyWidgets.py - 自定义组件

## 快速开始

```bash
cd 程序/上位机/国赛决赛
python3 main.py
```

或使用项目根目录的启动脚本：

```bash
cd 2025GongChuang_AGV-main
./run_jetson.sh
```

## 详细文档

请参考项目根目录的 `README.md` 获取完整的项目文档。

---

**版本**: 2.0.0
**更新日期**: 2026-05-06