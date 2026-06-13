# Hardware Wiring & Circuit Configuration Guide

This guide details the physical hardware connections, analog conditioning, and pin layouts required to build the **Smart Home Energy Monitoring System**.

---

## 1. Pin Mapping Table

| ESP32 Pin (GPIO) | Component | Component Pin | Connection Type / Description |
| :--- | :--- | :--- | :--- |
| **5V / VCC** | LCD, Relay, Sensors | VCC | System 5V Power Rails (or Vin from USB) |
| **3.3V** | ESP32 ADC bias | VCC | 3.3V reference for bias divider |
| **GND** | All Components | GND | Common Ground Plane |
| **GPIO34 (ADC1_6)** | ACS712 Current Sensor | OUT | Analog input (0 - 3.3V shifted signal) |
| **GPIO35 (ADC1_7)** | ZMPT101B Voltage Sensor | OUT | Analog input (0 - 3.3V shifted sine wave) |
| **GPIO23** | 5V Relay Module | IN / Trigger | Digital Output (Controls mains circuit breaker) |
| **GPIO19** | Piezo Buzzer | Pos (+) | Digital Output (Audible alert on overload) |
| **GPIO2** | Status LED | Pos (+) | Digital Output (Blinks during Wi-Fi setup) |
| **GPIO4** | Overload Warning LED | Pos (+) | Digital Output (Red flashing light on overload) |
| **GPIO18** | Push-Button | Terminal A | Input Pull-Up (Reset safety relay post-overload) |
| **GPIO21 (SDA)** | 16x2 I2C LCD Screen | SDA | I2C Data Line |
| **GPIO22 (SCL)** | 16x2 I2C LCD Screen | SCL | I2C Clock Line |

---

## 2. System Wiring Diagram (ASCII Schematic)

### A. Low-Voltage Logic & Microcontroller Interface
```text
           +---------------------------------------------+
           |                 ESP32 DEVKIT                |
           |                                             |
           |   [5V]  [GND] [G34] [G35] [G21] [G22] [G23]  |
           +----+-----+-----+-----+-----+-----+-----+----+
                |     |     |     |     |     |     |
      +---------+     |     |     |     |     |     +---------+
      |               |     |     |     |     |               |
      v               v     |     |     |     |               v
   +--+---+        +--+--+  |     |     |     |            +--+--+
   | VCC  |        | GND |  |     |     |     |            | IN  |
   |      |        |     |  |     |     |     |            |     |
   | I2C  |        | I2C |  |     |     |     |            | 5V  |
   | LCD  |        | LCD |  |     |     |     |            |Relay|
   | 16x2 |        | 16x2|  |     |     |     |            |     |
   +--+---+        +--+--+  |     |     |     |            +-----+
      ^               ^     |     |     |     |
      |               |     |     |     |     |
      | [SDA Pin]     +-----+-----+-----+     |
      + [SCL Pin]           |           |     |
                            |           |     |
        +-------------------+           |     |
        |                               |     |
        v                               v     |
     +--+---+                        +--+---+ |
     | OUT  |                        | OUT  | |
     |      |                        |      | |
     |ACS712|                        |ZMPT  | |
     |Sensor|                        |101B  | |
     +------+                        +------+ |
                                              |
        +-------------------------------------+
        v
     +--+--+       +-----+       +-----+       +--------+
     | IN  |       | +   |       | +   |       | Term A |
     |     |       |     |       |     |       |        |
     |Relay|       | Buz |       | LED |       | Push   |
     | IN  |       |     |       | Red |       | Button |
     +-----+       +-----+       +-----+       +--------+
```

### B. High-Voltage Mains Interface (SAFETY FIRST!)
```text
                             [230V AC Live Line]
                                     |
                                     v
                          +----------+-----------+
                          |   ACS712 Current     |
                          |   Terminal Block     |
                          +----------+-----------+
                                     |
                                     v
                          +----------+-----------+
                          |   ZMPT101B Line      | (High-impedance voltage
                          |   Input Terminals    |  sensing transformer)
                          +----------+-----------+
                                     |
                                     v
                          +----------+-----------+
                          |   Relay COM Terminal |
                          +----------+-----------+
                                     | (Relay contacts: Normally Closed)
                                     v
                          +----------+-----------+
                          |   Relay NO Terminal  |
                          +----------+-----------+
                                     |
                                     v
                               [Active Load]
                                     |
                                     v
                           [230V AC Neutral Line]
```

---

## 3. Sensor Signal Conditioning & Safety Notes

### ACS712 Current Sensor (Hall-Effect Node)
1. **DC Bias**: The ACS712 is powered with 5V and outputs an analog signal centered around $2.5\text{V}$ (neutral current). Since the ESP32 analog pins can only tolerate up to $3.3\text{V}$, a simple resistive voltage divider ($10\text{k}\Omega$ and $15\text{k}\Omega$) must be used to scale the $0\text{-}5\text{V}$ output down to $0\text{-}3\text{V}$ before routing to `GPIO34`.
2. **Alternative (SCT-013 Clamp)**: If using the non-invasive SCT-013-000 current transformer (current output), you must include a $22\text{ }\Omega$ burden resistor across the secondary output terminals, connected to a $1.65\text{V}$ DC bias voltage divider (two $10\text{k}\Omega$ resistors between $3.3\text{V}$ and GND, bypassed by a $10\mu\text{F}$ capacitor) to keep the AC sine wave within the $0\text{-}3.3\text{V}$ range of the ESP32 ADC.

### ZMPT101B Voltage Sensor
1. **Description**: This is an active voltage transformer with an onboard operational amplifier. It provides primary-to-secondary isolation up to $4\text{kV}$, making it safe for microcontrollers.
2. **Potentiometer Calibration**: The onboard multi-turn trim potentiometer must be adjusted so that the peak-to-peak output voltage matches the $0\text{-}3.3\text{V}$ limit of the ESP32 ADC (at maximum expected line voltage, e.g., $260\text{V}$ AC).

### Mains Isolation & Protection
> [!WARNING]
> High-voltage AC mains wiring ($110\text{V}/230\text{V}$) carries lethal shock hazards.
> * Always disconnect physical power lines before handling exposed terminals.
> * House the relay, sensor circuit, and high-voltage connections in a dedicated, sealed plastic project enclosure.
> * If you are a student without a lab or supervisor, we **strongly recommend** using the **Virtual Python Simulation** mode instead of physical high-voltage wiring.
