import sys
from typing import Dict, Tuple


class CommunicationConfig:
    """通信配置管理器 - 集中管理所有通信参数"""
    
    # 蓝牙配置
    BLUETOOTH_CONFIG = {
        'device_address': 'C6:1D:F6:7E:32:C3',
        'characteristic_uuid': '0000ffe1-0000-1000-8000-00805f9b34fb',
        'baudrate': 9600,
        'bytesize': 8,
        'parity': 'N',
        'stopbits': 1,
        'timeout': 1.0,
        'reconnect_interval': 5.0,
        'max_retries': 0,
        'heartbeat_interval': 30.0,
        'heartbeat_msg': b'\x00',
    }
    
    # ZDT电机配置
    ZDT_CONFIG = {
        'baudrate': 115200,
        'bytesize': 8,
        'parity': 'N',
        'stopbits': 1,
        'timeout': 0.5,
        'rtscts': False,
        'xonxoff': False,
        'reconnect_interval': 3.0,
        'max_retries': 3,
    }
    
    # 平台串口映射
    PLATFORM_PORTS = {
        'windows': {
            'bluetooth': 'COM3',
            'zdt': 'COM1',
        },
        'linux': {
            'bluetooth': '/dev/rfcomm0',
            'zdt': '/dev/ttyUSB0',
        },
        'jetson': {
            'bluetooth': '/dev/rfcomm0',
            'zdt': '/dev/ttyTHS0',
        },
    }
    
    @staticmethod
    def detect_platform() -> str:
        """自动检测当前运行平台"""
        if sys.platform == 'win32':
            return 'windows'
        elif sys.platform.startswith('linux'):
            # 检查是否是Jetson Nano
            try:
                with open('/proc/device-tree/model', 'r') as f:
                    model = f.read().strip()
                    if 'NVIDIA Jetson' in model:
                        return 'jetson'
            except:
                pass
            return 'linux'
        else:
            return 'linux'
    
    @staticmethod
    def get_bluetooth_port() -> str:
        """获取蓝牙串口端口"""
        platform = CommunicationConfig.detect_platform()
        return CommunicationConfig.PLATFORM_PORTS[platform]['bluetooth']
    
    @staticmethod
    def get_zdt_port() -> str:
        """获取ZDT电机串口端口"""
        platform = CommunicationConfig.detect_platform()
        return CommunicationConfig.PLATFORM_PORTS[platform]['zdt']
    
    @staticmethod
    def get_bluetooth_params() -> Dict:
        """获取蓝牙串口参数"""
        return CommunicationConfig.BLUETOOTH_CONFIG.copy()
    
    @staticmethod
    def get_zdt_params() -> Dict:
        """获取ZDT电机串口参数"""
        return CommunicationConfig.ZDT_CONFIG.copy()
    
    @staticmethod
    def log_config():
        """打印当前配置"""
        platform = CommunicationConfig.detect_platform()
        print(f"=== 通信配置 ===")
        print(f"平台: {platform}")
        print(f"蓝牙端口: {CommunicationConfig.get_bluetooth_port()}")
        print(f"蓝牙波特率: {CommunicationConfig.BLUETOOTH_CONFIG['baudrate']}")
        print(f"ZDT端口: {CommunicationConfig.get_zdt_port()}")
        print(f"ZDT波特率: {CommunicationConfig.ZDT_CONFIG['baudrate']}")
        print(f"===============")