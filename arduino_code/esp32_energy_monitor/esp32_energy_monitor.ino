/**
 * Project: Smart Home Energy Monitoring System
 * File: esp32_energy_monitor.ino
 * Description: ESP32 Edge energy node computing voltage, current, true power,
 *              apparent power, power factor, and cumulative Wh. Saves totals to NVS,
 *              updates an I2C 16x2 LCD, and streams JSON telemetry over MQTT.
 * Author: Portfolio IoT Engineer
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <Preferences.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// ==========================================
// 1. PIN CONFIGURATION & HARDWARE SETTINGS
// ==========================================
#define CURRENT_ADC_PIN     34  // GPIO34 (ADC1_CH6) connected to ACS712 OUT or SCT-013 front-end
#define VOLTAGE_ADC_PIN     35  // GPIO35 (ADC1_CH7) connected to ZMPT101B voltage module
#define RELAY_PIN           23  // GPIO23 controls the load protection relay (active HIGH/LOW)
#define BUZZER_PIN          19  // GPIO19 controls the hazard acoustic buzzer
#define STATUS_LED_PIN      2   // Built-in LED / status indicator
#define OVERLOAD_LED_PIN    4   // GPIO4 controls the red alert indicator LED
#define RESET_BUTTON_PIN    18  // GPIO18 push-button to manually clear relay trips

// ==========================================
// 2. NETWORK & MQTT BROKER CONFIGURATION
// ==========================================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";     // Replace with network SSID
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"; // Replace with network Password
const char* MQTT_SERVER   = "broker.hivemq.com";  // Public test broker or local Mosquitto IP
const int   MQTT_PORT     = 1883;
const char* MQTT_TOPIC    = "home/energy/node1";  // MQTT publication topic

// ==========================================
// 3. CALIBRATION CONSTANTS (Tweak based on sensors)
// ==========================================
// Voltage Calibration: Convert raw ADC reading (0-4095) to line voltage
// ZMPT101B outputs a shifted sine wave. 
// Calibration coefficient represents scaling factor.
float CAL_VOLTAGE_COEFF = 0.185; 

// Current Calibration: Convert raw ADC reading to Current (Amps)
// For ACS712-30A: Sensitivity is 66mV/A. 
// Calibration coefficient handles analog scaling.
float CAL_CURRENT_COEFF = 0.042;

// Safety Limit
const float MAX_CURRENT_LIMIT = 15.0; // Overload trigger current (Amps)
const float TARIFF_RATE       = 7.50; // Electricity rate per kWh

// ==========================================
// 4. INSTANCE INITIALIZATIONS
// ==========================================
WiFiClient espClient;
PubSubClient mqttClient(espClient);
Preferences preferences;
LiquidCrystal_I2C lcd(0x27, 16, 2); // I2C address 0x27, 16 columns, 2 rows

// Global measurement registers
float voltageRMS    = 0.0;
float currentRMS    = 0.0;
float activePower   = 0.0; // True Power (W)
float apparentPower = 0.0; // Apparent Power (VA)
float powerFactor   = 1.0;
double totalWattHours = 0.0;
float estimatedCost = 0.0;

bool isOverloaded      = false;
unsigned long lastMqttPublishTime = 0;
const unsigned long mqttInterval  = 5000; // Publish every 5 seconds
unsigned long lastNvsSaveTime     = 0;
const unsigned long nvsSaveInterval = 60000; // Save Wh to flash every 1 minute

// ==========================================
// 5. CORE MATH & SAMPLING ROUTINES
// ==========================================
void calculateElectricalParameters() {
  const int numSamples = 2000; // Capture ~10 full 50Hz cycles at ~10kHz rate
  
  long voltageSumSq = 0;
  long currentSumSq = 0;
  long instPowerSum = 0;
  
  // Track DC offsets (midpoint 2048 counts for 12-bit ADC at 1.65V or 2.5V bias)
  long voltageOffsetSum = 0;
  long currentOffsetSum = 0;
  
  // First pass: Read average DC offset
  for (int i = 0; i < 200; i++) {
    voltageOffsetSum += analogRead(VOLTAGE_ADC_PIN);
    currentOffsetSum += analogRead(CURRENT_ADC_PIN);
    delayMicroseconds(50);
  }
  float vOffset = voltageOffsetSum / 200.0;
  float iOffset = currentOffsetSum / 200.0;
  
  // Second pass: Calculate RMS
  for (int i = 0; i < numSamples; i++) {
    float vRaw = analogRead(VOLTAGE_ADC_PIN) - vOffset;
    float iRaw = analogRead(CURRENT_ADC_PIN) - iOffset;
    
    // Scale readings
    float vInst = vRaw * CAL_VOLTAGE_COEFF;
    float iInst = iRaw * CAL_CURRENT_COEFF;
    
    voltageSumSq += (vInst * vInst);
    currentSumSq += (iInst * iInst);
    instPowerSum += (vInst * iInst);
    
    delayMicroseconds(100); // 10kHz sampling frequency
  }
  
  // Compute RMS
  voltageRMS = sqrt((float)voltageSumSq / numSamples);
  currentRMS = sqrt((float)currentSumSq / numSamples);
  
  // Filter noise floor (ignore small phantom currents when load is off)
  if (currentRMS < 0.08) {
    currentRMS = 0.0;
    activePower = 0.0;
  } else {
    // True Active Power (average of instantaneous power)
    activePower = abs((float)instPowerSum / numSamples);
  }
  
  // Apparent Power (S = V * I)
  apparentPower = voltageRMS * currentRMS;
  
  // Power Factor (PF = P / S)
  if (apparentPower > 0) {
    powerFactor = activePower / apparentPower;
    if (powerFactor > 1.0) powerFactor = 1.0;
  } else {
    powerFactor = 1.0;
  }
  
  // Approximate cumulative energy (accumulate Wh based on elapsed time)
  // This calculations runs ~once per loop cycle (approx 0.5s execution time)
  static unsigned long lastCalcTime = millis();
  unsigned long timeDelta = millis() - lastCalcTime;
  lastCalcTime = millis();
  
  double energyFraction = (activePower * ((double)timeDelta / 3600000.0)); // Wh delta
  if (!isOverloaded) {
    totalWattHours += energyFraction;
  }
  
  estimatedCost = (totalWattHours / 1000.0) * TARIFF_RATE;
}

// ==========================================
// 6. PERIPHERAL CONTROL FUNCTIONS
// ==========================================
void updateLCD() {
  lcd.clear();
  if (isOverloaded) {
    lcd.setCursor(0, 0);
    lcd.print("!!! OVERLOAD !!!");
    lcd.setCursor(0, 1);
    lcd.print("Press Reset Btn");
  } else {
    // Row 0: Voltage & Current
    lcd.setCursor(0, 0);
    lcd.printf("V:%3.0fV I:%5.2fA", voltageRMS, currentRMS);
    
    // Row 1: Power & Cost
    lcd.setCursor(0, 1);
    lcd.printf("P:%4.0fW C:%5.2f", activePower, estimatedCost);
  }
}

void checkOverloadCondition() {
  if (currentRMS > MAX_CURRENT_LIMIT && !isOverloaded) {
    isOverloaded = true;
    
    // Trigger safety relays & alarms
    digitalWrite(RELAY_PIN, LOW);         // Open Relay (Trip Load)
    digitalWrite(OVERLOAD_LED_PIN, HIGH); // Light up warning LED
    digitalWrite(BUZZER_PIN, HIGH);       // Sound buzzer alarm
    
    Serial.println("[SAFETY ALERT] Overload current draw detected! Relay tripped.");
    updateLCD();
  }
  
  // Check if reset button is pressed
  if (digitalRead(RESET_BUTTON_PIN) == LOW && isOverloaded) {
    delay(50); // Debounce
    if (digitalRead(RESET_BUTTON_PIN) == LOW) {
      isOverloaded = false;
      digitalWrite(RELAY_PIN, HIGH);        // Close Relay (Restore Power)
      digitalWrite(OVERLOAD_LED_PIN, LOW);  // Turn off alert LED
      digitalWrite(BUZZER_PIN, LOW);        // Turn off buzzer
      Serial.println("[SAFETY INFO] Safety relay reset manually. Power restored.");
      updateLCD();
    }
  }
}

// ==========================================
// 7. SYSTEM SETUP & RUN LOOP
// ==========================================
void connectToWiFi() {
  Serial.print("Connecting to Wi-Fi SSID: ");
  Serial.println(WIFI_SSID);
  
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWi-Fi Connected successfully.");
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
    digitalWrite(STATUS_LED_PIN, HIGH);
  } else {
    Serial.println("\nWi-Fi connection failed. Operating in offline logging mode.");
  }
}

void connectToMQTT() {
  if (!WiFi.connected()) return;
  
  mqttClient.setServer(MQTT_SERVER, MQTT_PORT);
  
  int attempts = 0;
  while (!mqttClient.connected() && attempts < 3) {
    Serial.println("Attempting MQTT connection...");
    String clientId = "ESP32EnergyMonitor-" + String(random(0xffff), HEX);
    
    if (mqttClient.connect(clientId.c_str())) {
      Serial.println("Connected to MQTT Broker.");
    } else {
      Serial.print("Failed MQTT connection, state rc=");
      Serial.print(mqttClient.state());
      Serial.println(" Retrying in 2 seconds...");
      delay(2000);
      attempts++;
    }
  }
}

void publishTelemetry() {
  if (!mqttClient.connected()) {
    connectToMQTT();
  }
  
  mqttClient.loop();
  
  if (mqttClient.connected()) {
    // Generate JSON payload
    char jsonPayload[256];
    snprintf(jsonPayload, sizeof(jsonPayload),
      "{\"voltage\":%.2f,\"current\":%.3f,\"active_power\":%.1f,\"apparent_power\":%.1f,\"power_factor\":%.2f,\"kWh\":%.4f,\"cost\":%.2f,\"relay_tripped\":%s}",
      voltageRMS, currentRMS, activePower, apparentPower, powerFactor, (totalWattHours / 1000.0), estimatedCost, isOverloaded ? "true" : "false"
    );
    
    if (mqttClient.publish(MQTT_TOPIC, jsonPayload)) {
      Serial.printf("Telemetry published to %s: %s\n", MQTT_TOPIC, jsonPayload);
    } else {
      Serial.println("MQTT publication failed.");
    }
  }
}

void setup() {
  Serial.begin(115200);
  
  // Pin modes
  pinMode(CURRENT_ADC_PIN, INPUT);
  pinMode(VOLTAGE_ADC_PIN, INPUT);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(STATUS_LED_PIN, OUTPUT);
  pinMode(OVERLOAD_LED_PIN, OUTPUT);
  pinMode(RESET_BUTTON_PIN, INPUT_PULLUP);
  
  // Default outputs
  digitalWrite(RELAY_PIN, HIGH); // Active low/high: normally load is powered
  digitalWrite(BUZZER_PIN, LOW);
  digitalWrite(STATUS_LED_PIN, LOW);
  digitalWrite(OVERLOAD_LED_PIN, LOW);
  
  // ADC Resolution (12-bit, 0-4095)
  analogReadResolution(12);
  
  // LCD setup
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("Energy Monitor");
  lcd.setCursor(0, 1);
  lcd.print("Initializing...");
  
  // Load cumulative Wh from Non-Volatile Storage (Preferences)
  preferences.begin("energy_data", false);
  totalWattHours = preferences.getDouble("wh_total", 0.0);
  Serial.printf("System Initialized. Recovered total energy usage: %.4f Wh\n", totalWattHours);
  
  delay(1000);
  connectToWiFi();
  updateLCD();
}

void loop() {
  // 1. Perform energy sampling & calculations
  calculateElectricalParameters();
  
  // 2. Check safety profiles
  checkOverloadCondition();
  
  // 3. Keep LCD updated
  updateLCD();
  
  // 4. Send telemetry over MQTT (Non-blocking timer)
  if (millis() - lastMqttPublishTime >= mqttInterval) {
    publishTelemetry();
    lastMqttPublishTime = millis();
  }
  
  // 5. Wear-levelled flash save for Wh total (saves every 1 minute)
  if (millis() - lastNvsSaveTime >= nvsSaveInterval) {
    preferences.putDouble("wh_total", totalWattHours);
    lastNvsSaveTime = millis();
    Serial.printf("[SYSTEM] Saved total Wh to NVS: %.4f Wh\n", totalWattHours);
  }
  
  delay(100); // Minor task loop delay
}
