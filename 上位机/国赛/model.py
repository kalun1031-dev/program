import os
import time
import threading
import logging
from logging.handlers import RotatingFileHandler
from PySide6.QtCore import QObject, Signal

try:
    import sys as _sys
    _parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _parent_dir not in _sys.path:
        _sys.path.insert(0, _parent_dir)
    from detect_platform import detect_platform
    _platform_detected = detect_platform()
except (ImportError, Exception):
    _platform_detected = 0


class FloatVar(QObject):
    """自定义浮点数变量类"""
    value_changed = Signal(float)

    def __init__(self, value=0.0):
        super().__init__()
        self._value = float(value)

    def get(self):
        return self._value

    def set(self, value):
        if self._value != value:
            self._value = float(value)
            self.value_changed.emit(self._value)


class IntVar(QObject):
    """自定义整数变量类"""
    value_changed = Signal(int)

    def __init__(self, value=0):
        super().__init__()
        self._value = int(value)

    def get(self):
        return self._value

    def set(self, value):
        if self._value != value:
            self._value = int(value)
            self.value_changed.emit(self._value)


class StringVar(QObject):
    """自定义字符串变量类"""
    value_changed = Signal(str)

    def __init__(self, value=""):
        super().__init__()
        self._value = str(value)

    def get(self):
        return self._value

    def set(self, value):
        if self._value != value:
            self._value = str(value)
            self.value_changed.emit(self._value)


class Logger:
    """统一日志系统"""
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if Logger._initialized:
            return

        self.log_dir = os.path.dirname(os.path.abspath(__file__))
        self.log_file = os.path.join(self.log_dir, "app.log")
        self.max_bytes = 10 * 1024 * 1024
        self.backup_count = 3

        self._logger = logging.getLogger("AGVLogger")
        self._logger.setLevel(logging.DEBUG)
        self._logger.handlers.clear()

        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - [%(threadName)s] - %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        file_handler = RotatingFileHandler(
            self.log_file,
            maxBytes=self.max_bytes,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)

        self._logger.addHandler(file_handler)
        self._logger.addHandler(console_handler)

        Logger._initialized = True

    def debug(self, message):
        self._logger.debug(message)

    def info(self, message):
        self._logger.info(message)

    def warning(self, message):
        self._logger.warning(message)

    def error(self, message):
        self._logger.error(message)

    def critical(self, message):
        self._logger.critical(message)

    def exception(self, message):
        self._logger.exception(message)


LOGGER = Logger()


class SystemMonitor:
    """系统运行状态监控"""
    def __init__(self):
        self.start_time = time.time()
        self.thread_count = 0
        self.memory_usage = 0
        self.cpu_usage = 0.0
        self.error_count = 0
        self.warning_count = 0
        self.last_error_time = None
        self.last_warning_time = None
        self.components_status = {
            "bluetooth": "未连接",
            "stm32": "未连接",
            "arm": "未连接",
            "vision": "未初始化",
            "model": "未加载"
        }
        self._lock = threading.Lock()

    def update_thread_count(self):
        with self._lock:
            self.thread_count = threading.active_count()

    def update_component_status(self, component, status):
        with self._lock:
            if component in self.components_status:
                old_status = self.components_status[component]
                self.components_status[component] = status
                if old_status != status:
                    LOGGER.info(f"组件状态变更: {component} {old_status} -> {status}")

    def increment_error(self):
        with self._lock:
            self.error_count += 1
            self.last_error_time = time.time()

    def increment_warning(self):
        with self._lock:
            self.warning_count += 1
            self.last_warning_time = time.time()

    def get_uptime(self):
        return time.time() - self.start_time

    def get_status_summary(self):
        with self._lock:
            return {
                "运行时间": self._format_uptime(self.get_uptime()),
                "线程数": self.thread_count,
                "错误数": self.error_count,
                "警告数": self.warning_count,
                "组件状态": self.components_status.copy()
            }

    def _format_uptime(self, seconds):
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"


SYSTEM_MONITOR = SystemMonitor()


class RobotModel:
    def __init__(self):
        self.platform = _platform_detected

        self.lock = threading.Lock()

        self.connection_status = "未连接"
        self.system_status = "离线"

        self.start_time = time.time()
        self.operation_count = 0

        self.servo1_state = False
        self.servo2_state = False
        self.servo3_state = 0
        self.servo4_state = 1

        self.mainTaskIsRunning = False
        self.subTaskNum = 0
        self.colourOrder = [1, 2, 3]
        self.currentBatch = 0
        self.taskLock = False
        self.catchHeight = 113

        self.trackingEnabled = False
        self.speedmodeEnabled = False

        self.xPos = FloatVar(0.0)
        self.yPos = FloatVar(175.0)
        self.zPos = FloatVar(199.0)
        self.speedX = FloatVar(0.0)
        self.speedY = FloatVar(0.0)
        self.alpha0 = FloatVar(0.0)
        self.armDirection = IntVar(1)
        self.QRdata = StringVar("初始化中")
        self.isCarReached = IntVar(0)
        self.isRotateReached = IntVar(0)

        self.hMin = IntVar(0)
        self.hMax = IntVar(179)
        self.sMin = IntVar(0)
        self.sMax = IntVar(255)
        self.vMin = IntVar(0)
        self.vMax = IntVar(255)

    def increment_operation_count(self):
        self.operation_count += 1

    def get_uptime(self):
        return time.time() - self.start_time


GLOBAL_MODEL = RobotModel()
