# -*- coding: utf_8 -*-
'''!
  @file  ch432t_demo.py
  @brief  The demo shows how to use ch432t Raspberry Pi SPI to modbus expansion board that aims to convert Raspberry Pi's SPI to two modbus interfaces 
  @n  Make few modifications on the original modbus_tk, then your modbus sensors are ready to go.
  @n  The example below shows how to use the relay and temp&humid sensor connected to the board's modbus interface. 
  @copyright  Copyright (c) 2010 DFRobot Co.Ltd (http://www.dfrobot.com)
  @license  The MIT License (MIT)
  @author  [qsjhyy](yihuan.huang@dfrobot.com)
  @version  V1.0
  @date  2022-09-24
  @url  https://github.com/DFRobot/DFRobot_CH432T
'''
from __future__ import print_function
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

import time

import modbus_tk.defines as cst
from modbus_tk import modbus_rtu

from DFRobot_CH432T import *   # Import DFRobot_CH432T replace importing serial library

addr_sensor = 0x50                            
sensor_baudrate = 9600                    

PORT="CH432T_PORT_2"
ser = DFRobot_CH432T(port=PORT, baudrate=115200, bytesize=8, parity='N', stopbits=1)

def main():
  print("This is a demo of how to use a Modbus sensor.")
  print("If you want it to work, make sure you have connected your Modbus device and changed the relevant parameters in the demo to those of your device!\r\n")

  master = modbus_rtu.RtuMaster(ser)
  master.set_timeout(5.0)
  master.set_verbose(True)
  print("ser.name = ", ser.name)

  try:
    while True:
      ser.baudrate = sensor_baudrate   
      data = master.execute(addr_sensor, cst.READ_INPUT_REGISTERS, 1, 1)
      distance = data[0]/10   
      print("distance = ", distance)
      time.sleep(3)

  except Exception as err:
    print(str(err))


if __name__ == "__main__":
  main()
