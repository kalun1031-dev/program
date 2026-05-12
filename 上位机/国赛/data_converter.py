#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import struct

def float_to_bytes(value: float, endianness: str = 'little') -> bytes:
    """将float转换为4字节bytes"""
    return struct.pack('<f' if endianness == 'little' else '>f', value)

def bytes_to_float(data: bytes, endianness: str = 'little') -> float:
    """将4字节bytes转换为float"""
    return struct.unpack('<f' if endianness == 'little' else '>f', data)[0]

def int16_to_bytes(value: int, endianness: str = 'little') -> bytes:
    """将int16转换为2字节bytes"""
    return struct.pack('<h' if endianness == 'little' else '>h', value)

def bytes_to_int16(data: bytes, endianness: str = 'little') -> int:
    """将2字节bytes转换为int16"""
    return struct.unpack('<h' if endianness == 'little' else '>h', data)[0]

def uint16_to_bytes(value: int, endianness: str = 'little') -> bytes:
    """将uint16转换为2字节bytes"""
    return struct.pack('<H' if endianness == 'little' else '>H', value)

def bytes_to_uint16(data: bytes, endianness: str = 'little') -> int:
    """将2字节bytes转换为uint16"""
    return struct.unpack('<H' if endianness == 'little' else '>H', data)[0]

def int32_to_bytes(value: int, endianness: str = 'little') -> bytes:
    """将int32转换为4字节bytes"""
    return struct.pack('<i' if endianness == 'little' else '>i', value)

def bytes_to_int32(data: bytes, endianness: str = 'little') -> int:
    """将4字节bytes转换为int32"""
    return struct.unpack('<i' if endianness == 'little' else '>i', data)[0]

def uint32_to_bytes(value: int, endianness: str = 'little') -> bytes:
    """将uint32转换为4字节bytes"""
    return struct.pack('<I' if endianness == 'little' else '>I', value)

def bytes_to_uint32(data: bytes, endianness: str = 'little') -> int:
    """将4字节bytes转换为uint32"""
    return struct.unpack('<I' if endianness == 'little' else '>I', data)[0]

def hex_to_bytes(hex_str: str) -> bytes:
    """将十六进制字符串转换为bytes"""
    hex_str = hex_str.replace(' ', '').replace('0x', '').replace('0X', '')
    return bytes.fromhex(hex_str)

def bytes_to_hex(data: bytes, delimiter: str = ' ') -> str:
    """将bytes转换为十六进制字符串"""
    return delimiter.join(f'{byte:02X}' for byte in data)

def angle_to_int16_deg10(angle: float) -> int:
    """将角度(度)转换为int16，精度0.1度"""
    return int(round(angle * 10))

def int16_deg10_to_angle(value: int) -> float:
    """将int16转换为角度(度)，精度0.1度"""
    return value / 10.0

def distance_to_int16_mm10(distance: float) -> int:
    """将距离(mm)转换为int16，精度0.1mm"""
    return int(round(distance * 10))

def int16_mm10_to_distance(value: int) -> float:
    """将int16转换为距离(mm)，精度0.1mm"""
    return value / 10.0

def clamp(value: float, min_val: float, max_val: float) -> float:
    """限制值在指定范围内"""
    return max(min_val, min(value, max_val))

def clamp_int(value: int, min_val: int, max_val: int) -> int:
    """限制整数值在指定范围内"""
    return max(min_val, min(value, max_val))

def normalize_angle(angle: float) -> float:
    """将角度归一化到[-180, 180]范围"""
    angle = angle % 360.0
    if angle > 180.0:
        angle -= 360.0
    return angle

def rad_to_deg(rad: float) -> float:
    """弧度转角度"""
    import math
    return math.degrees(rad)

def deg_to_rad(deg: float) -> float:
    """角度转弧度"""
    import math
    return math.radians(deg)

def pack_angle_16bit(angle: float) -> bytes:
    """将角度打包为16位数据，范围[-180, 180]度，精度0.1度"""
    clamped = clamp(angle, -180.0, 180.0)
    value = angle_to_int16_deg10(clamped)
    return int16_to_bytes(value)

def unpack_angle_16bit(data: bytes) -> float:
    """从16位数据解包角度"""
    value = bytes_to_int16(data)
    return int16_deg10_to_angle(value)

def pack_position_16bit(pos: float) -> bytes:
    """将位置打包为16位无符号数据，精度1mm"""
    clamped = clamp(pos, 0.0, 65535.0)
    value = int(round(clamped))
    return uint16_to_bytes(value)

def unpack_position_16bit(data: bytes) -> float:
    """从16位无符号数据解包位置"""
    value = bytes_to_uint16(data)
    return float(value)

def pack_speed_8bit(speed: float, max_speed: float = 100.0) -> bytes:
    """将速度打包为8位数据"""
    clamped = clamp(speed, 0.0, max_speed)
    value = int(round((clamped / max_speed) * 255))
    return bytes([value])

def unpack_speed_8bit(data: bytes, max_speed: float = 100.0) -> float:
    """从8位数据解包速度"""
    value = data[0] if isinstance(data, bytes) else data
    return (value / 255.0) * max_speed