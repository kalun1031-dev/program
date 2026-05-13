import time
import serial
import struct
import threading
import traceback
from typing import Optional

from config.communication_config import CommunicationConfig


ser_lock = threading.Lock()
flag_lock = threading.Lock()

se: Optional[serial.Serial] = None
_initialized = False
_connection_status = "未连接"
_last_receive_time = 0
_reconnect_thread: Optional[threading.Thread] = None
_exit_flag = False

Motor_CLK = [0, 0, 0, 0]
Reached_Flag = False
_receive_buffer = bytearray()


def init_serial(retry=3):
    """初始化ZDT电机串口"""
    global se, _initialized, _connection_status, _reconnect_thread, _exit_flag

    if _initialized and se is not None and se.is_open:
        return True

    _exit_flag = False
    port = CommunicationConfig.get_zdt_port()
    config = CommunicationConfig.get_zdt_params()

    for attempt in range(retry):
        try:
            if se is not None:
                try:
                    se.close()
                except:
                    pass

            se = serial.Serial(
                port=port,
                baudrate=config['baudrate'],
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=config['timeout'],
                rtscts=config['rtscts'],
                xonxoff=config['xonxoff'],
            )
            _initialized = True
            _connection_status = "已连接"
            _last_receive_time = time.time()
            print(f"ZDT 串口已打开: {port} @ {config['baudrate']}")
            _start_reconnect_thread()
            return True
        except serial.SerialException as e:
            print(f"ZDT 串口打开失败 (尝试 {attempt + 1}/{retry}): {e}")
            time.sleep(1)

    _connection_status = "连接失败"
    print(f"警告: ZDT 串口初始化失败，机械臂控制将不可用")
    return False


def _start_reconnect_thread():
    """启动重连线程"""
    global _reconnect_thread, _exit_flag
    if _reconnect_thread is None or not _reconnect_thread.is_alive():
        _reconnect_thread = threading.Thread(
            target=_reconnect_loop,
            daemon=True
        )
        _reconnect_thread.start()


def _reconnect_loop():
    """重连循环"""
    global _exit_flag, _connection_status
    config = CommunicationConfig.get_zdt_params()
    
    while not _exit_flag:
        # 检查连接状态
        if se is None or not se.is_open:
            print("ZDT连接丢失，尝试重连...")
            if init_serial(retry=1):
                print("ZDT重连成功")
            else:
                time.sleep(config['reconnect_interval'])
        else:
            time.sleep(1)


def close_serial():
    """关闭串口"""
    global se, _initialized, _connection_status, _exit_flag
    
    _exit_flag = True
    
    if se is not None:
        try:
            se.close()
        except:
            pass
        se = None
    
    _initialized = False
    _connection_status = "已关闭"
    print("ZDT串口已关闭")


def is_connected():
    """检查连接状态"""
    global se
    if se is None:
        return False
    try:
        return se.is_open
    except:
        return False


def get_status():
    """获取连接状态"""
    return _connection_status


def Emm_V5_Pos_Control(AxisNo, Dir, Speed, Acc, Pos, HoldEn, HoldCur):
    """位置控制指令"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x07, 0x01, AxisNo, Dir])
            buf.extend(struct.pack('<I', Speed))
            buf.extend(struct.pack('<I', Acc))
            buf.extend(struct.pack('<I', Pos))
            buf.append(HoldEn)
            buf.extend(struct.pack('<H', HoldCur))
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT位置控制错误: {e}")
        return False


def Emm_V5_Synchronous_motion(mode):
    """同步运动指令"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x02, 0x08, mode])
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT同步运动错误: {e}")
        return False


def Emm_V5_Reached_En(AxisNo, En):
    """到位检测使能"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x03, 0x06, AxisNo, En])
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT到位检测使能错误: {e}")
        return False


def Emm_V5_Stop(AxisNo, StopMode):
    """停止运动指令"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x03, 0x02, AxisNo, StopMode])
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT停止错误: {e}")
        return False


def Emm_V5_Clear_Err(AxisNo):
    """清除错误指令"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x02, 0x03, AxisNo])
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT清除错误: {e}")
        return False


def Emm_V5_Set_Home(AxisNo):
    """设置原点指令"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x02, 0x04, AxisNo])
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT设置原点错误: {e}")
        return False


def Emm_V5_Go_Home(AxisNo, Speed, Acc):
    """回原点指令"""
    if not is_connected():
        return False
    
    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x05, 0x05, AxisNo])
            buf.extend(struct.pack('<I', Speed))
            buf.extend(struct.pack('<I', Acc))
            
            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)
            
            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT回原点错误: {e}")
        return False


def _read_safe(size=1):
    """安全读取数据"""
    global se
    if not is_connected():
        return None
    try:
        with ser_lock:
            if se.in_waiting > 0:  # type: ignore
                return se.read(min(size, se.in_waiting))  # type: ignore
            return None
    except Exception as e:
        print(f"ZDT读取异常: {e}")
        return None


def read_response(timeout=0.1):
    """读取响应数据"""
    if not is_connected():
        return None
    
    start_time = time.time()
    response = bytearray()
    
    try:
        while time.time() - start_time < timeout:
            with ser_lock:
                if se.in_waiting > 0:  # type: ignore
                    response.extend(se.read(se.in_waiting))  # type: ignore
                    break
            time.sleep(0.001)
        
        if response:
            global _last_receive_time
            _last_receive_time = time.time()
        
        return bytes(response) if response else None
    except Exception as e:
        print(f"ZDT读取响应错误: {e}")
        return None


def Emm_V5_En_Control(AxisNo, State, Sync):
    """电机使能控制"""
    if not is_connected():
        return False

    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x03, 0x01, AxisNo, State])

            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)

            se.write(buf)  # type: ignore
            if Sync:
                time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT使能控制错误: {e}")
        return False


def Emm_V5_Read_Sys_Params(AxisNo, Param):
    """读取系统参数"""
    if not is_connected():
        return False

    param_map = {
        'S_CLK': 0x01,
        'S_STA': 0x02,
        'S_ERR': 0x03,
    }
    param_code = param_map.get(Param, 0x01)

    try:
        with ser_lock:
            buf = bytearray([0xAA, 0x55, 0x03, 0x07, AxisNo, param_code])

            crc = 0
            for b in buf:
                crc += b
            buf.append(crc & 0xFF)

            se.write(buf)  # type: ignore
            time.sleep(0.003)
            return True
    except Exception as e:
        print(f"ZDT读取参数错误: {e}")
        return False


def set_reached_flag(value: int):
    """设置到位标志"""
    global Reached_Flag
    with flag_lock:
        Reached_Flag = bool(value)


def Receive():
    """接收并处理ZDT电机返回数据"""
    global _receive_buffer, Motor_CLK, Reached_Flag

    if not is_connected():
        return

    try:
        with ser_lock:
            if se.in_waiting > 0:  # type: ignore
                data = se.read(se.in_waiting)  # type: ignore
                if data:
                    _last_receive_time = time.time()
                    _receive_buffer.extend(data)

        # 解析缓冲区中的数据包
        while len(_receive_buffer) >= 1:
            # 查找帧头 0xAA 0x55
            if len(_receive_buffer) < 2:
                break
            if _receive_buffer[0] != 0xAA or _receive_buffer[1] != 0x55:
                _receive_buffer.pop(0)
                continue

            if len(_receive_buffer) < 3:
                break
            data_len = _receive_buffer[2]
            total_len = 3 + data_len + 1  # header(2) + len(1) + data + crc(1)

            if len(_receive_buffer) < total_len:
                break

            packet = _receive_buffer[:total_len]
            _receive_buffer = _receive_buffer[total_len:]

            # 校验CRC
            crc = 0
            for b in packet[:-1]:
                crc += b
            if (crc & 0xFF) != packet[-1]:
                continue  # CRC错误，丢弃

            cmd = packet[3]

            # 处理读取系统参数响应 (0x07)
            if cmd == 0x07 and data_len >= 5:
                axis = packet[4]
                param = packet[5]
                if param == 0x01 and data_len >= 9:  # S_CLK
                    clk = packet[6] | (packet[7] << 8) | (packet[8] << 16) | (packet[9] << 24)
                    if 0 <= axis - 1 < 4:
                        Motor_CLK[axis - 1] = clk

            # 处理到位通知
            if cmd == 0x06 and data_len >= 4:
                Reached_Flag = True

    except Exception as e:
        print(f"ZDT接收错误: {e}")


def send_command(cmd_bytes):
    """发送命令并等待响应"""
    if not is_connected():
        return None

    try:
        with ser_lock:
            se.write(cmd_bytes)  # type: ignore

        time.sleep(0.05)
        return read_response()
    except Exception as e:
        print(f"ZDT发送命令错误: {e}")
        return None