/*

kelpnetSensor

Based on ModbustRTUSlaveExample by   By: C. M. Bulliner

*/

#include <SoftwareSerial.h>
#include <ModbusRTUSlave.h>
#include "DFRobot_PH.h"
#include <OneWire.h>
#include <DallasTemperature.h>

#define TEMP_PIN 2
#define TURB_PIN A0
#define PH_PIN A1
#define REG_NUM 3

const uint8_t rxPin = 10;
const uint8_t txPin = 11;
const uint8_t dePin = 13;

SoftwareSerial mySerial(rxPin, txPin);
ModbusRTUSlave modbus(mySerial, dePin); // serial port, driver enable pin for rs-485 (optional)

// Setup a oneWire instance for temp sensor
OneWire oneWire(TEMP_PIN);
DallasTemperature sensors(&oneWire);

// pH stuff variables
float phVolt,phVal = 25;
DFRobot_PH ph;

bool coils[REG_NUM];
bool discreteInputs[REG_NUM];
uint16_t holdingRegisters[REG_NUM];
uint16_t inputRegisters[REG_NUM];

void setup() {
  modbus.configureCoils(coils, REG_NUM);                       // bool array of coil values, number of coils
  modbus.configureDiscreteInputs(discreteInputs, REG_NUM);     // bool array of discrete input values, number of discrete inputs
  modbus.configureHoldingRegisters(holdingRegisters, REG_NUM); // unsigned 16 bit integer array of holding register values, number of holding registers
  modbus.configureInputRegisters(inputRegisters, REG_NUM);     // unsigned 16 bit integer array of input register values, number of input registers
  modbus.begin(1, 9600);                                // slave id, baud rate, config (optional)
  
  // One wire temp sensor
  sensors.begin();
  ph.begin();
  Serial.begin(9600);
}

void loop() {

  // Get temp, put in holding reg
  sensors.requestTemperatures(); // Send the command to get temperatures
  float tempC = sensors.getTempCByIndex(0);
  unsigned int tempSend = (unsigned int)(tempC*100);
  holdingRegisters[0] = tempSend;

  // Get ph value
  phVolt = analogRead(PH_PIN)/1024.0*5000;  // read the voltage
  phVal = ph.readPH(phVolt,tempC);  // convert voltage to pH with temperature compensation
  holdingRegisters[1] = (unsigned int)(phVal*100);

  // Get Turbidity value
  int turbVal = analogRead(TURB_PIN);
  float turbVolt = turbVal * (5.0 / 1024.0); // Convert the analog reading (which goes from 0 - 1023) to a voltage (0 - 5V):
  float turbidity = -1120.4*turbVolt*turbVolt+5742.3*turbVolt-4352.9;   // Converstion to turbidity using manufactur's turb vs. voltage eqn
  holdingRegisters[2] = (unsigned int)(turbidity);

  // Print to console
  Serial.print("Temperature: ");
  Serial.print(tempC,2);
  Serial.print("^C  ");
  Serial.print("pH: ");
  Serial.print(phVal); 
  Serial.print("  Turbidity: ");
  Serial.print(turbidity); 
  Serial.print('\n');
  modbus.poll();

}
