#!/usr/bin/env python3
# -*- coding: utf-8 -*-

PROTOCOL_VERSION = "2.0.0"
PACKET_HEADER = 0x39
PACKET_TAIL = 0xFF
PACKET_LENGTH = 9

class CommandType:
    CMD_SERVO_MOVE = 0x41
    CMD_CIRCLE_CENTER = 0x31
    CMD_POS_CALI = 0x32
    CMD_CLEAR_GYRO = 0x51
    CMD_MOVE_ABS = 0x21
    CMD_MOVE_REL = 0x22
    CMD_ROTATE = 0x61
    CMD_LED = 0x71

class CommStatus:
    STATUS_SUCCESS = 0x00
    STATUS_INVALID_CMD = 0x01
    STATUS_INVALID_PARAM = 0x02
    STATUS_COMM_ERROR = 0x03
    STATUS_BUSY = 0x04

def validate_packet(data: bytes) -> bool:
    if len(data) != PACKET_LENGTH:
        return False
    if data[0] != PACKET_HEADER:
        return False
    if data[-1] != PACKET_TAIL:
        return False
    
    cmd = data[1]
    valid_cmds = [
        CommandType.CMD_SERVO_MOVE,
        CommandType.CMD_CIRCLE_CENTER,
        CommandType.CMD_POS_CALI,
        CommandType.CMD_CLEAR_GYRO,
        CommandType.CMD_MOVE_ABS,
        CommandType.CMD_MOVE_REL,
        CommandType.CMD_ROTATE,
        CommandType.CMD_LED,
    ]
    return cmd in valid_cmds

def pack_servo(addr: int, angle: float) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_SERVO_MOVE
    cmd[2] = addr & 0xFF
    ang10 = int(abs(angle) * 10.0) & 0xFFFF
    cmd[3] = ang10 & 0xFF
    cmd[4] = (ang10 >> 8) & 0xFF
    cmd[5] = 0x00
    cmd[6] = 0x00
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_circle_center(circle_x: float, circle_y: float) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_CIRCLE_CENTER
    circle_x_10 = int(circle_x * 10.0) & 0xFFFF
    circle_y_10 = int(circle_y * 10.0) & 0xFFFF
    cmd[2] = circle_x_10 & 0xFF
    cmd[3] = (circle_x_10 >> 8) & 0xFF
    cmd[4] = circle_y_10 & 0xFF
    cmd[5] = (circle_y_10 >> 8) & 0xFF
    cmd[6] = 0x00
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_pos_cali(en: bool, direction: int) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_POS_CALI
    cmd[2] = 0x01 if en else 0x00
    cmd[3] = direction & 0xFF
    cmd[4] = 0x00
    cmd[5] = 0x00
    cmd[6] = 0x00
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_clear_gyro(state: bool) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_CLEAR_GYRO
    cmd[2] = 0x01 if state else 0x00
    cmd[3] = 0x00
    cmd[4] = 0x00
    cmd[5] = 0x00
    cmd[6] = 0x00
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_move_abs(x: int, y: int, time: int) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_MOVE_ABS
    t_x = int(x) & 0xFFFF
    t_y = int(y) & 0xFFFF
    time_val = int(time) & 0xFF
    cmd[2] = t_x & 0xFF
    cmd[3] = (t_x >> 8) & 0xFF
    cmd[4] = t_y & 0xFF
    cmd[5] = (t_y >> 8) & 0xFF
    cmd[6] = time_val
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_move_rel(x: int, y: int, time: int) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_MOVE_REL
    t_x = int(x) & 0xFFFF
    t_y = int(y) & 0xFFFF
    time_val = int(time) & 0xFF
    cmd[2] = t_x & 0xFF
    cmd[3] = (t_x >> 8) & 0xFF
    cmd[4] = t_y & 0xFF
    cmd[5] = (t_y >> 8) & 0xFF
    cmd[6] = time_val
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_rotate(angle: int, speed: int) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_ROTATE
    Angle = int(angle) & 0xFFFF
    Speed = int(speed) & 0xFF
    cmd[2] = Angle & 0xFF
    cmd[3] = (Angle >> 8) & 0xFF
    cmd[4] = Speed
    cmd[5] = 0x00
    cmd[6] = 0x00
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def pack_led(state: bool) -> bytes:
    cmd = bytearray(PACKET_LENGTH)
    cmd[0] = PACKET_HEADER
    cmd[1] = CommandType.CMD_LED
    cmd[2] = 0x01 if state else 0x00
    cmd[3] = 0x00
    cmd[4] = 0x00
    cmd[5] = 0x00
    cmd[6] = 0x00
    cmd[7] = 0x00
    cmd[8] = PACKET_TAIL
    return bytes(cmd)

def unpack_response(data: bytes) -> tuple:
    if not validate_packet(data):
        return (None, CommStatus.STATUS_INVALID_CMD)
    
    cmd = data[1]
    status = data[2]
    return (cmd, status)

CAR_REACHED = bytes([0x39, 0xFF, 0xFF, 0x39])
ROTATE_REACHED = bytes([0x40, 0xFF, 0xFF, 0x40])

def is_car_reached(data: bytes) -> bool:
    return len(data) >= 4 and data[0:4] == CAR_REACHED

def is_rotate_reached(data: bytes) -> bool:
    return len(data) >= 4 and data[0:4] == ROTATE_REACHED