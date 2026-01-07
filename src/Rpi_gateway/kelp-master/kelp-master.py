from __future__ import print_function
import sys
import os
import json
import requests
import threading
import time
import string
import socket
from datetime import datetime,timezone
from socketserver import StreamRequestHandler, TCPServer
from typing import Dict, Any

# add DFROBOT directory to path to find DFRobot432t library
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
configPath=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))+'/kelp-app/kelpConfig.json'

import modbus_tk.defines as cst
from modbus_tk import modbus_rtu
from DFRobot_CH432T import *   # Import DFRobot_CH432T replace importing serial library 

################# MQTT/AWS DEPENDANCIES
from awscrt import io, mqtt, auth, http
from awsiot import mqtt_connection_builder

ENDPOINT = "a382pulh0x01yu-ats.iot.us-east-2.amazonaws.com"
CLIENT_ID = "kelpMaster1"
PATH_TO_CERTIFICATE = "kelpMaster1.cert.pem"
PATH_TO_PRIVATE_KEY = "kelpMaster1.private.key"
PATH_TO_AMAZON_ROOT_CA_1 = "root-CA.crt"
TOPIC = "kelpnet/client"
#######################################


#######################################

class DumpHandler(StreamRequestHandler):
    def handle(self) -> None:        
        """receive json packets from client"""
        print('Kelp-Gateway: connection from {}:{}'.format(*self.client_address))
        try:
            while True:
                data = self.rfile.readline()
                if not data:                    
                    break
                print('Kelp-Gateway: received', data.decode().rstrip())
                publishMqtt(json.loads(data))    
        finally:
            print('Kelp-Gateway: disconnected from {}:{}'.format(*self.client_address))
            print("\n")

class PassThruSocket:
    running = False
    def passThruTask (self):
        print("Kelp-Gateway-PassThru: PassThru Task assigned to thread: {}".format(threading.current_thread().name))
        print("Kelp-Gateway-PassThru: ID of process running task: {}".format(os.getpid()))          
        try:
            server_address = ('0.0.0.0', 5000)
            print('Kelp-Gateway-PassThruTask: starting up on {}:{}'.format(*server_address))
            with TCPServer(server_address, DumpHandler) as server:
                print('Kelp-Gateway-PassThruTask: waiting for a connection')
                print("\n")
                server.serve_forever()                                    
        except Exception as err:
            print("Kelp-Gateway-PassThruTask: " + str(err))
            print("\n")

    def start(self):
        if self.running:
            return
        t1 = threading.Thread(target=self.passThruTask, name='PassThru Task')
        try:
            t1.start()
            self.running = True
        except Exception as err:
            print("Kelp-Gateway-PassThruTask: " + str(err))
            print("\n")

class ModbusCommands:

    modbusCommands = []
    lastRequest = 0

    def requestTask (self):
        print("Kelp-Gateway-RequestTask: Request Task assigned to thread: {}".format(threading.current_thread().name))
        print("Kelp-Gateway-RequestTask: ID of process running task: {}".format(os.getpid()))
        
        while True:            
            try:
                if ( len(self.modbusCommands) > 0):                                    
                    nowUtc = datetime.now(timezone.utc)         
                    nowSeconds = int(nowUtc.timestamp())                
                    if (nowSeconds == self.lastRequest):
                        continue
                    self.lastRequest = nowSeconds             
                    for cmd in self.modbusCommands:
                        cmd.checkRequest(int(nowSeconds))                                        
            except Exception as err:
                print("Kelp-Gateway-RequestTask: " + str(err))
                print("\n")

    def start(self):
        t1 = threading.Thread(target=self.requestTask, name='Request Task')
        t1.start()

    def clearCmds(self):
        self.modbusCommands.clear()

class MdbusCommand:
    def __init__(self, port, address, baudRate, dataBits, parity, stopBits, pollInterval, timeout, function, startAddr, numReg, tagNames ):
      if port == 'port1':
          self.port = "CH432T_PORT_1"
      elif port == 'port2':
          self.port = "CH432T_PORT_2"
      self.address = address
      self.baudRate = baudRate
      self.dataBits = dataBits
      if parity == 'None':
          self.parity ='N'
      elif parity == 'Even':
          self.parity = 'E'
      elif parity == 'Odd':
          self.parity = 'O'
      self.stopBits = stopBits
      self.pollInterval = pollInterval
      self.timeout = timeout
      if function == "Read Coils":
          self.function = 1
      elif function == "Read Discrete Inputs":
          self.function = 2
      elif function == "Read Holding Registers":
          self.function = 3
      elif function == "Read Input Registers":
          self.function = 4
      elif function == "Write Single Coil":
          self.function = 5
      elif function == "Write Single Holding Register":
          self.function = 6
      elif function == "Write Multiple Coils":
          self.function = 15
      elif function == "Write Multiple Holding Registers":  
          self.function = 16
      self.startAddr = startAddr
      self.numReg = numReg
      self.tagNames = tagNames

    def checkRequest(self, cnt):
        if cnt % self.pollInterval == 0:
            # print(f"Kelp-Gateway: Count = {cnt} Poll-Interval = {self.pollInterval}")
            self.sendRequest()

    def passThru(self, data):
        IP = "192.168.137.79"
        PORT = 5000
        try:
            with socket.socket() as sock:
                sock.connect((IP, PORT))
                message = (json.dumps(data) + '\n').encode()
                sock.sendall(message)
                print(f'Kelp-Gateway PassThru: Data={data}, {len(message)} bytes sent')
                print("\n")

        except Exception as err:
            print("Kelp-Gateway PassThru Error: " + str(err))
            print("\n")           

    def sendRequest(self):
        print(f"Kelp-Gateway: Configuring Port:{self.port}, Baud Rate:{self.baudRate}, Data Bits:{self.dataBits}, Parity:{self.parity}, StopBits:{self.stopBits}")
        ser = DFRobot_CH432T(port=self.port, baudrate=self.baudRate, bytesize=self.dataBits, parity=self.parity, stopbits=self.stopBits)
        master = modbus_rtu.RtuMaster(ser)
        master.set_timeout(self.timeout)
        master.set_verbose(True)
        retries = 3
        while retries >= 0:
            try:
                print(f"Kelp-Gateway: Sending Modbus request to Address:{self.address}, Function:{self.function}, StartAdd:{self.startAddr}, NumReg:{self.numReg}, Tags: {self.tagNames}")
                data = master.execute(self.address, self.function, self.startAddr, self.numReg)    # returns as a tuple
                dataDict = dict(zip(self.tagNames, list(data)))
                dataDict["device_id"] = deviceSettings["device_id"]            
                if (deviceSettings["deviceMode"] == "gateway" ):
                    print ("Kelp-Gateway: DeviceMode = " + str(deviceSettings["deviceMode"]))
                    print("\n")
                    publishMqtt(dataDict)
                    break
                else:
                    self.passThru(dataDict)
                    break
            except Exception as err:
                if str(err) == "Response length is invalid 0":
                    print(f"Kelp-Gateway SendRequest error: retries={retries}, " + str(err))
                    retries -= 1
                    continue           
                print("Kelp-Gateway SendRequest Error: " + str(err))
                print("\n")
                break

####################### FUNCTIONS ############################
def publishMqtt(dataDict):
        dataDict["site_id"] = deviceSettings["site_id"]
        if "Temperature" in dataDict:
            dataDict["Temperature"] = dataDict["Temperature"]/100.0
        if "pH" in dataDict:
            dataDict["pH"] = dataDict["pH"]/100.0
        if "Turbidity" in dataDict:
            dataDict["Turbidity"] = dataDict["Turbidity"]/1.0
        try:
            mqtt_connection.publish(topic=TOPIC, payload=json.dumps(dataDict, separators=(',', ':')), qos=mqtt.QoS.AT_LEAST_ONCE)
            print("Published: to the topic: " + "'kelpnet/client'")
            print ("Kelp-Gateway: DataDict = " + str(dataDict))
            print("\n")
        except Exception as err:
            print("Kelp-Gateway PublishMqtt error: " + str(err))
            print("\n")

def addCommand(cmd):
   # print(cmd)
    newCmd = MdbusCommand(cmd["Port Selection"],
                          cmd["Modbus Address"],
                          portConfig["port1"]["Baud Rate"] if cmd["Port Selection"] == "port1" else portConfig["port2"]["Baud Rate"],                          
                          portConfig["port1"]["Data Bits"] if cmd["Port Selection"] == "port1" else portConfig["port2"]["Data Bits"],                          
                          portConfig["port1"]["Parity"] if cmd["Port Selection"] == "port1" else portConfig["port2"]["Parity"],
                          portConfig["port1"]["Stop Bits"] if cmd["Port Selection"] == "port1" else portConfig["port2"]["Stop Bits"],
                          cmd["Polling Interval"],
                          cmd["Timeout"],
                          cmd["Function"],
                          cmd["Starting Address"],
                          cmd["Number of Registers"],
                          cmd["Tag Names"]
                          )
    myModbusCommands.modbusCommands.append(newCmd)
# expression_if_true if condition else expression_if_false

def loadConfig():    
    global myModbusCommands
    global portConfig
    global deviceSettings
    with open(configPath) as file:
        data = json.load(file)
    #print(data)    
    deviceSettings = data["deviceSettings"]
    portConfig = data["portConfiguration"]
    myModbusCommands.clearCmds()
    for command in data["modbusCommands"]:
       # print(command)
        addCommand(command)    
    print("Kelp-Gateway: Config Loaded")

###########################################LOGAN'S DUMPSTER FIRE
def setupMqtt():
    global mqtt_connection
    event_loop_group = io.EventLoopGroup(1)
    host_resolver = io.DefaultHostResolver(event_loop_group)
    client_bootstrap = io.ClientBootstrap(event_loop_group, host_resolver)
    mqtt_connection = mqtt_connection_builder.mtls_from_path(
	            endpoint=ENDPOINT,
	            cert_filepath=PATH_TO_CERTIFICATE,
	            pri_key_filepath=PATH_TO_PRIVATE_KEY,
	            client_bootstrap=client_bootstrap,
	            ca_filepath=PATH_TO_AMAZON_ROOT_CA_1,
	            client_id=CLIENT_ID,
	            clean_session=False,
	            keep_alive_secs=6
	            )
    print("Kelp-Gateway: Connecting to {} with client ID '{}'...".format(ENDPOINT, CLIENT_ID))
    # Make the connect() call
    connect_future = mqtt_connection.connect()
    print("Kelp-Gateway: connection started")
    # Future.result() waits until a result is available
    connect_future.result()
    print("Kelp-Gateway: Connected")

def testMdbus():
    print("Kelp-Gateway: Testing Modbus Commands")
    for cmd in myModbusCommands.modbusCommands:
        cmd.sendRequest()

###########################################

portConfig = {}
myModbusCommands = ModbusCommands()
deviceSettings = {}

def main():
    global myModbusCommands    
    global portConfig
    global deviceSettings

    myPassThruSocket = PassThruSocket()
    calloutInterval = 1
    countMax = 86400
    save_ack = False
    calloutTimer = calloutInterval
    counter = countMax
    loadConfig()
    if (deviceSettings["deviceMode"] == "gateway" ):
        setupMqtt()
        myPassThruSocket.start()
    # testMdbus()
    myModbusCommands.start()        
    while (True):
        if calloutTimer <= 0:
            calloutTimer = calloutInterval
            try: 
                res = requests.post('http://127.0.0.1:3000/status')
                returned_data = res.json()
                # print(f"Kelp-Gateway: Returned_Data = {returned_data}\n")
            except Exception as err:
                print("Kelp-Gateway: " + str(err))
            if (not save_ack and returned_data['saved']):
                loadConfig()
                if ( deviceSettings["deviceMode"] == "gateway"):
                    setupMqtt()
                    myPassThruSocket.start()         
                save_ack = True
            elif (not returned_data['saved']):
                save_ack = False
        if counter <= 0:
            counter = countMax
        time.sleep(1)
        calloutTimer -= 1
        counter -= 1

if __name__ == "__main__":
  main()
