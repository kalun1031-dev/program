import time
import threading
import subprocess
import os
import sys
import serial  # type: ignore[import]

from config.communication_config import CommunicationConfig


class BluetoothSerial:
    """JDY-23蓝牙模块串口通信类 - 支持自动重连和心跳机制"""
    
    def __init__(self, device_address=None, baudrate=None, timeout=None, 
                 reconnect_interval=None, max_retries=None):
        # 使用配置管理器获取参数
        config = CommunicationConfig.get_bluetooth_params()
        
        self.device_address = device_address or config['device_address']
        self.baudrate = baudrate or config['baudrate']
        self.timeout = timeout or config['timeout']
        self.reconnect_interval = reconnect_interval or config['reconnect_interval']
        self.max_retries = max_retries or config['max_retries']
        self.heartbeat_interval = config['heartbeat_interval']
        self.heartbeat_msg = config['heartbeat_msg']
        
        # 串口状态
        self.serial_port = None
        self.lock = threading.Lock()
        self.connected = False
        self.reconnect_thread = None
        self.heartbeat_thread = None
        self.exit_flag = False
        self.retry_count = 0
        self.last_heartbeat_time = 0
        self.last_receive_time = 0
        
        # 数据缓冲区
        self.receive_buffer = bytearray()
        self.buffer_lock = threading.Lock()
        
        # 回调函数
        self.on_connect = None
        self.on_disconnect = None
        self.on_receive = None
    
    def _get_rfcomm_device(self):
        """获取蓝牙串口设备路径"""
        return CommunicationConfig.get_bluetooth_port()
    
    def _bind_rfcomm(self):
        """在Linux系统上绑定rfcomm设备"""
        if sys.platform.startswith('linux'):
            try:
                subprocess.run(
                    ['rfcomm', 'bind', '0', self.device_address],
                    check=True,
                    capture_output=True
                )
                time.sleep(1)
                print(f"蓝牙设备绑定成功: {self.device_address} -> /dev/rfcomm0")
                return True
            except subprocess.CalledProcessError as e:
                # 如果已经绑定，忽略错误
                if 'Address already in use' in str(e.stderr):
                    print("蓝牙设备已绑定")
                    return True
                print(f"蓝牙设备绑定失败: {e}")
                return False
        return True
    
    def connect(self):
        """建立蓝牙连接"""
        if sys.platform.startswith('linux'):
            return self._connect_linux()
        elif sys.platform == 'win32':
            return self._connect_windows()
    
    def _connect_linux(self):
        """Linux平台连接逻辑"""
        # 先尝试绑定rfcomm
        self._bind_rfcomm()
        
        port = self._get_rfcomm_device()
        return self._open_serial(port)
    
    def _connect_windows(self):
        """Windows平台连接逻辑"""
        port = self._get_rfcomm_device()
        return self._open_serial(port)
    
    def _open_serial(self, port):
        """打开串口连接"""
        try:
            with self.lock:
                if self.serial_port is not None:
                    try:
                        self.serial_port.close()
                    except:
                        pass
                
                self.serial_port = serial.Serial(
                    port=port,
                    baudrate=self.baudrate,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE,
                    timeout=self.timeout,
                    rtscts=False,
                    xonxoff=False,
                )
                
                self.connected = True
                self.retry_count = 0
                self.last_receive_time = time.time()
                print(f"蓝牙串口已打开: {port} @ {self.baudrate}")
                
                # 启动心跳线程
                self._start_heartbeat_thread()
                
                # 触发连接回调
                if self.on_connect:
                    self.on_connect()
                
                return True
                
        except serial.SerialException as e:
            print(f"蓝牙串口打开失败: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """断开连接"""
        self.exit_flag = True
        
        # 停止心跳线程
        if self.heartbeat_thread:
            self.heartbeat_thread.join(timeout=2)
        
        with self.lock:
            if self.serial_port is not None:
                try:
                    self.serial_port.close()
                except:
                    pass
                self.serial_port = None
            
            self.connected = False
            
            # 触发断开回调
            if self.on_disconnect:
                self.on_disconnect()
            
            print("蓝牙串口已关闭")
    
    def is_connected(self):
        """检查连接状态"""
        if not self.connected or self.serial_port is None:
            return False
        
        # 检查串口是否仍打开
        try:
            return self.serial_port.is_open
        except:
            return False
    
    def write(self, data):
        """发送数据"""
        if not self.is_connected():
            return False
        try:
            with self.lock:
                self.serial_port.write(data)  # type: ignore
            return True
        except Exception as e:
            print(f"蓝牙发送错误: {e}")
            self._handle_connection_error()
            return False
    
    def read(self, size=1):
        """读取指定字节数"""
        if not self.is_connected():
            return None
        try:
            with self.lock:
                if self.serial_port.in_waiting > 0:  # type: ignore
                    data = self.serial_port.read(min(size, self.serial_port.in_waiting))  # type: ignore
                    if data:
                        self.last_receive_time = time.time()
                        self._update_buffer(data)
                    return data
                return None
        except Exception as e:
            print(f"蓝牙读取错误: {e}")
            self._handle_connection_error()
            return None
    
    def read_all(self):
        """读取所有可用数据"""
        if not self.is_connected():
            return None
        try:
            with self.lock:
                available = self.serial_port.in_waiting  # type: ignore
                if available > 0:
                    data = self.serial_port.read(available)  # type: ignore
                    if data:
                        self.last_receive_time = time.time()
                        self._update_buffer(data)
                    return data
                return None
        except Exception as e:
            print(f"蓝牙读取错误: {e}")
            self._handle_connection_error()
            return None
    
    def in_waiting(self):
        """获取待读取字节数"""
        if not self.is_connected():
            return 0
        try:
            with self.lock:
                return self.serial_port.in_waiting  # type: ignore
        except:
            return 0
    
    def _update_buffer(self, data):
        """更新接收缓冲区并触发回调"""
        with self.buffer_lock:
            self.receive_buffer.extend(data)
        
        # 触发接收回调
        if self.on_receive:
            self.on_receive(data)
    
    def get_buffer_data(self, max_length=None):
        """获取缓冲区数据"""
        with self.buffer_lock:
            if max_length is None:
                data = bytes(self.receive_buffer)
                self.receive_buffer.clear()
            else:
                data = bytes(self.receive_buffer[:max_length])
                del self.receive_buffer[:max_length]
        return data
    
    def _handle_connection_error(self):
        """处理连接错误"""
        self.connected = False
        
        # 触发断开回调
        if self.on_disconnect:
            self.on_disconnect()
        
        # 如果允许重试，启动重连线程
        if self.max_retries == 0 or self.retry_count < self.max_retries:
            self._start_reconnect_thread()
    
    def _start_reconnect_thread(self):
        """启动重连线程"""
        if self.reconnect_thread is None or not self.reconnect_thread.is_alive():
            self.reconnect_thread = threading.Thread(
                target=self._reconnect_loop,
                daemon=True
            )
            self.reconnect_thread.start()
    
    def _reconnect_loop(self):
        """重连循环"""
        while not self.exit_flag:
            self.retry_count += 1
            print(f"尝试重新连接蓝牙 ({self.retry_count})...")
            
            if self.connect():
                print("蓝牙重连成功")
                break
            
            if self.max_retries > 0 and self.retry_count >= self.max_retries:
                print("达到最大重试次数，停止重连")
                break
            
            time.sleep(self.reconnect_interval)
    
    def _start_heartbeat_thread(self):
        """启动心跳线程"""
        if self.heartbeat_thread is None or not self.heartbeat_thread.is_alive():
            self.heartbeat_thread = threading.Thread(
                target=self._heartbeat_loop,
                daemon=True
            )
            self.heartbeat_thread.start()
    
    def _heartbeat_loop(self):
        """心跳循环"""
        while not self.exit_flag and self.connected:
            current_time = time.time()
            
            # 发送心跳
            if current_time - self.last_heartbeat_time >= self.heartbeat_interval:
                self.write(self.heartbeat_msg)
                self.last_heartbeat_time = current_time
            
            # 检查连接超时
            if current_time - self.last_receive_time > self.heartbeat_interval * 3:
                print("蓝牙连接超时，尝试重连")
                self._handle_connection_error()
                break
            
            time.sleep(1)


class BluetoothManager:
    """蓝牙管理器 - 单例模式"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def initialize(self):
        """初始化蓝牙管理器"""
        if not self._initialized:
            self.bluetooth_serial = BluetoothSerial()
            self._initialized = True
            print("蓝牙管理器已初始化")
        return self.bluetooth_serial
    
    def get_client(self):
        """获取蓝牙客户端实例"""
        if not self._initialized:
            self.initialize()
        return self.bluetooth_serial