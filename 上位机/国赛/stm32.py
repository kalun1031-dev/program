import time
import serial  # type: ignore[import]
from model import GLOBAL_MODEL as gMODEL
import threading
import traceback

from config.communication_config import CommunicationConfig
from comm_protocol import (
    pack_servo, pack_move_rel, pack_move_abs, pack_circle_center,
    pack_pos_cali, pack_clear_gyro, pack_rotate, pack_led,
    is_car_reached, is_rotate_reached, CAR_REACHED, ROTATE_REACHED
)


class STM32Controller:
    def __init__(self, use_bluetooth=True, serial_port=None, baudrate=None, timeout=1):
        # 使用配置管理器获取参数
        bt_config = CommunicationConfig.get_bluetooth_params()
        zdt_config = CommunicationConfig.get_zdt_params()
        
        self.use_bluetooth = use_bluetooth
        self.serial_port = serial_port
        self.baudrate = baudrate if baudrate else zdt_config['baudrate']
        self.bt_baudrate = bt_config['baudrate']
        self.timeout = timeout
        self.buffer = bytearray()
        self.lock = threading.Lock()
        self.stm32 = None
        self.bluetooth_client = None
        self.receive_thread = None
        self.exit_flag = False
        self.connection_status = "未连接"
        self.last_receive_time = 0
        self.receive_callback = None

        self._init_connection()

    def _init_connection(self):
        if self.use_bluetooth:
            self._init_bluetooth()
        else:
            self._init_serial()

    def _init_bluetooth(self):
        try:
            from bluetooth_client import BluetoothManager
            
            manager = BluetoothManager()
            self.bluetooth_client = manager.initialize()

            def on_connect():
                self.connection_status = "已连接"
                print(f"STM32 Bluetooth connected @ {self.bt_baudrate}")

            def on_disconnect():
                self.connection_status = "连接断开"
                print("STM32 Bluetooth disconnected")

            def on_receive(data):
                if self.receive_callback:
                    self.receive_callback(data)

            # 设置回调函数
            self.bluetooth_client.on_connect = on_connect
            self.bluetooth_client.on_disconnect = on_disconnect
            self.bluetooth_client.on_receive = on_receive

            # 连接蓝牙
            if self.bluetooth_client.connect():
                self.connection_status = "已连接"
                print(f"STM32 蓝牙已连接 @ {self.bt_baudrate}")
                self._start_receive_thread()
            else:
                self.connection_status = "连接失败"
                print(f"STM32 蓝牙连接失败")
                # 回退到串口模式
                self.use_bluetooth = False
                self._init_serial()
                
        except ImportError as e:
            print(f"蓝牙模块导入失败: {e}")
            self.connection_status = "蓝牙模块缺失"
            print("回退到串口模式...")
            self.use_bluetooth = False
            self._init_serial()
        except Exception as e:
            print(f"蓝牙初始化异常: {e}")
            traceback.print_exc()
            self.connection_status = "连接异常"
            self.use_bluetooth = False
            self._init_serial()

    def _init_serial(self):
        if self.serial_port is None:
            self.serial_port = CommunicationConfig.get_zdt_port()

        try:
            self.stm32 = serial.Serial(
                port=self.serial_port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout,
                rtscts=False,
                xonxoff=False,
            )
            self.connection_status = "已连接"
            print(f"STM32 串口已打开: {self.serial_port} @ {self.baudrate}")
            self._start_receive_thread()
        except serial.SerialException as e:
            print(f"串口打开失败: {self.serial_port}, 错误: {e}")
            self.stm32 = None
            self.connection_status = "串口打开失败"

    def _start_receive_thread(self):
        if self.receive_thread is not None and self.receive_thread.is_alive():
            return
        self.exit_flag = False
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()

    def _receive_loop(self):
        while not self.exit_flag:
            try:
                self.Data_Receive()
                time.sleep(0.001)
            except Exception as e:
                print(f"Receive loop error: {e}")
                traceback.print_exc()
                time.sleep(0.1)

    def shutdown(self):
        self.exit_flag = True
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=1.0)

        if self.use_bluetooth and self.bluetooth_client:
            self.bluetooth_client.disconnect()
        elif self.stm32:
            try:
                if self.stm32.is_open:
                    self.stm32.close()
            except:
                pass

    def is_connected(self):
        if self.use_bluetooth:
            return self.bluetooth_client is not None and self.bluetooth_client.is_connected()
        return self.stm32 is not None and self.stm32.is_open

    def _write(self, data: bytearray):
        if not self.is_connected():
            print("设备未连接，无法发送数据")
            return False
        try:
            with self.lock:
                if self.use_bluetooth:
                    if self.bluetooth_client:
                        return self.bluetooth_client.write(data)
                    return False
                else:
                    if self.stm32:
                        self.stm32.write(data)
                        return True
                    return False
        except Exception as e:
            print(f"发送数据异常: {e}")
            traceback.print_exc()
            return False

    def Data_Receive(self):
        if not self.is_connected():
            return

        try:
            data = None
            if self.use_bluetooth:
                if self.bluetooth_client:
                    data = self.bluetooth_client.read_all()
            else:
                if self.stm32:
                    with self.lock:
                        available = self.stm32.in_waiting
                        if available:
                            data = self.stm32.read(available)

            if data:
                self.last_receive_time = time.time()
                self.buffer += data

            self._process_buffer()

        except (serial.SerialException, OSError) as e:
            print(f"串口通信错误, 尝试重连: {e}")
            self.connection_status = "连接断开"
            if not self.use_bluetooth:
                self._init_serial()
        except Exception as e:
            print(f"Data receive error: {e}")
            traceback.print_exc()

    def _process_buffer(self):
        while len(self.buffer) >= 4:
            # 快速路径：检查缓冲区开头是否匹配
            if is_car_reached(self.buffer[:4]):
                gMODEL.isCarReached.set(1)
                del self.buffer[:4]
                continue

            if is_rotate_reached(self.buffer[:4]):
                gMODEL.isRotateReached.set(1)
                del self.buffer[:4]
                continue

            # 未匹配，丢弃一个字节后继续
            del self.buffer[0]

    def Servo_Move(self, addr, angle):
        cmd = pack_servo(addr, angle)
        self._write(cmd)

    def Gripper_En(self, sta):
        if sta == 1:
            self.Servo_Move(1, 263.0)
        elif sta == 0:
            self.Servo_Move(1, 215.0)
        elif sta == 2:
            self.Servo_Move(1, 255.0)

    def Servo2_Ctrl(self, sta):
        if sta:
            self.Servo_Move(2, 180.6)
        else:
            self.Servo_Move(2, 150.6)

    def Servo3_Ctrl(self, sta):
        if sta == 0:
            self.Servo_Move(3, 268)
        elif sta == 1:
            self.Servo_Move(3, 178)
        elif sta == 2:
            self.Servo_Move(3, 88)
        elif sta == 3:
            self.Servo_Move(3, 25)
        elif sta == 4:
            self.Servo_Move(3, 149)

    def Servo4_Ctrl(self, sta):
        if sta == 0:
            self.Servo_Move(4, 209.0)
        elif sta == 1:
            self.Servo_Move(4, 124.0)
        elif sta == 2:
            self.Servo_Move(4, 42.0)
        elif sta == 3:
            self.Servo_Move(4, 233.0)
        elif sta == 4:
            self.Servo_Move(4, 20.0)

    def CarMove_Rel(self, XYt):
        if XYt[2] <= 0:
            print("无效时间！")
            return
        gMODEL.isCarReached.set(0)
        cmd = pack_move_rel(XYt[0], XYt[1], XYt[2])
        self._write(cmd)

    def CarMove_Abs(self, XYt):
        if XYt[0] < 0 or XYt[1] < 0 or XYt[2] < 0:
            print("无效移动参数！")
            return
        gMODEL.isCarReached.set(0)
        cmd = pack_move_abs(XYt[0], XYt[1], XYt[2])
        self._write(cmd)

    def Circle_Centre_Send(self, circle_x, circle_y):
        cmd = pack_circle_center(circle_x, circle_y)
        self._write(cmd)

    def Start_or_Stop_PosCali(self, en, dir):
        cmd = pack_pos_cali(en, dir)
        self._write(cmd)

    def Clear_GyroErr(self, state):
        time.sleep(0.01)
        cmd = pack_clear_gyro(state)
        self._write(cmd)
        time.sleep(0.21)

    def Car_Rotate(self, angle, speed):
        if speed <= 0:
            print("无效速度！")
            return
        gMODEL.isRotateReached.set(0)
        cmd = pack_rotate(angle, speed)
        self._write(cmd)

    def LED_En(self, state):
        cmd = pack_led(state)
        self._write(cmd)

    def reconnect(self):
        """手动重连"""
        self.connection_status = "重连中..."
        print("手动触发重连...")
        if self.use_bluetooth and self.bluetooth_client:
            self.bluetooth_client.disconnect()
            time.sleep(1)
            self._init_bluetooth()
        else:
            if self.stm32:
                try:
                    self.stm32.close()
                except:
                    pass
            self._init_serial()

    def check_health(self, timeout_threshold: float = 5.0):
        """检查通信健康状态，超时自动重连"""
        if not self.is_connected():
            return
        if time.time() - self.last_receive_time > timeout_threshold:
            print(f"STM32 通信超时 ({timeout_threshold}s)，尝试重连...")
            self.connection_status = "通信超时"
            self.reconnect()

    def hardware_reset_stm32(self, gpio_pin: int = 18, reset_duration: float = 0.1):
        """通过 Jetson Nano GPIO 硬件复位 STM32"""
        try:
            import RPi.GPIO as GPIO
        except ImportError:
            try:
                import Jetson.GPIO as GPIO
            except ImportError:
                print("GPIO 库不可用，无法硬件复位 STM32")
                return False

        try:
            GPIO.setmode(GPIO.BOARD)
            GPIO.setup(gpio_pin, GPIO.OUT, initial=GPIO.HIGH)
            GPIO.output(gpio_pin, GPIO.LOW)
            time.sleep(reset_duration)
            GPIO.output(gpio_pin, GPIO.HIGH)
            print(f"STM32 已通过 GPIO{gpio_pin} 硬件复位")
            self.connection_status = "STM32 已复位"
            time.sleep(0.5)
            self._init_serial()
            return True
        except Exception as e:
            print(f"GPIO 操作失败: {e}")
            return False


if __name__ == "__main__":
    # 打印配置信息
    CommunicationConfig.log_config()
    
    controller = STM32Controller(use_bluetooth=True)
    time.sleep(2)
    if controller.is_connected():
        print("Connection test: SUCCESS")
        controller.Servo_Move(1, 100)
    else:
        print("Connection test: FAILED")