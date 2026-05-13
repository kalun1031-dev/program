import sys
import os


def detect_platform():
    """
    自动检测当前运行平台
    返回值:
        0 - Windows
        1 - Linux (普通)
        2 - Jetson Nano
    """
    if sys.platform == 'win32':
        return 0
    
    elif sys.platform.startswith('linux'):
        # 检查是否是Jetson Nano
        try:
            device_tree = '/proc/device-tree/model'
            if os.path.exists(device_tree):
                with open(device_tree, 'r') as f:
                    model = f.read().strip()
                    if 'NVIDIA Jetson' in model:
                        return 2  # Jetson Nano
        except:
            pass
        
        # 检查其他Jetson平台特征
        try:
            if os.path.exists('/etc/nv_tegra_release'):
                return 2  # Jetson Nano
        except:
            pass
        
        return 1  # 普通Linux
    
    else:
        return 0  # 默认Windows


def get_platform_name():
    """获取平台名称"""
    platform_num = detect_platform()
    names = {0: 'Windows', 1: 'Linux', 2: 'Jetson Nano'}
    return names.get(platform_num, 'Unknown')


def get_serial_port():
    """获取串口端口"""
    platform = detect_platform()
    
    if platform == 0:  # Windows
        return 'COM1'
    elif platform == 1:  # Linux
        return '/dev/ttyUSB0'
    elif platform == 2:  # Jetson Nano
        return '/dev/ttyTHS1'  # Jetson Nano 用户可用UART (引脚8/10), THS0为调试串口
    else:
        return '/dev/ttyUSB0'


def get_bluetooth_port():
    """获取蓝牙端口"""
    platform = detect_platform()
    
    if platform == 0:  # Windows
        return 'COM3'
    elif platform == 1:  # Linux
        return '/dev/rfcomm0'
    elif platform == 2:  # Jetson Nano
        return '/dev/rfcomm0'
    else:
        return '/dev/rfcomm0'


if __name__ == '__main__':
    platform = detect_platform()
    print(f"检测到平台: {get_platform_name()} (代码: {platform})")
    print(f"串口端口: {get_serial_port()}")
    print(f"蓝牙端口: {get_bluetooth_port()}")