# Smart Home Energy Monitoring System ⚡
<img width="1922" height="917" alt="Screenshot 2026-06-13 164213" src="https://github.com/user-attachments/assets/c2eda829-f366-4333-aadf-2f4d134fe89d" />

[![Build Status](https://img.shields.io/badge/Build-Passing-10b981?style=for-the-badge)](https://github.com/)
[![Platform](https://img.shields.io/badge/Platform-ESP32%20%7C%20Python%203.10+-0ea5e9?style=for-the-badge)](https://github.com/)
[![License](https://img.shields.io/badge/License-MIT-6366f1?style=for-the-badge)](https://github.com/)
[![Focus](https://img.shields.io/badge/Focus-Smart%20Grid%20%2F%20IoT-f59e0b?style=for-the-badge)](https://github.com/)

An enterprise-grade, portfolio-ready IoT energy monitoring ecosystem featuring a physical **ESP32 edge-node** implementation and a high-fidelity **Python Flask-based Digital Twin web simulation**. 

This system measures line voltage, current draw, active/apparent power, and power factor in real-time, stores data in wear-leveled flash, handles automatic overload trips via a mechanical relay, and compiles dynamic multi-page PDF energy consumption reports.

---

## 📌 Features & Core Capabilities

* **Dual-Mode Implementation**: Ready for physical hardware deployment (ESP32 + ACS712) or standalone virtual simulation (digital twin dashboard).
* **True Power Calculations**: Edge-computing algorithms sample AC waves at 10 kHz to compute True Power, Apparent Power, and Power Factor.
* **Persistent Local Registers**: Accumulated Energy (Wh) is stored in the ESP32's Non-Volatile Storage (NVS) to survive unexpected power outages.
* **Overload Safety Interlock**: Onboard circuit breaker logic cuts power (opens relay) and sounds an alarm when current exceeds a 15A threshold.
* **Dynamic Web Dashboard**: Glassmorphism dark-theme dashboard displays real-time telemetry gauges and updates live load curves using Chart.js.
* **Professional PDF Analytics**: Export automated, formatted PDF reports featuring average power factor analysis, usage summaries, and savings tips.

---

## 🏗️ System Architecture & Workflow

```text
  [AC Mains Load]
         │
         ▼  (Physical Voltage & Current Sensors)
   ┌───────────┐
   │  Sensors  │ (ACS712 Hall-Effect + ZMPT101B Transformer)
   └─────┬─────┘
         │  (Biased AC Waveforms 0 - 3.3V)
         ▼
   ┌───────────┐
   │   ESP32   ├──────────► [Local I2C LCD Display]
   │ Edge Node ├──────────► [Active Relay & Piezo Buzzer]
   └─────┬─────┘
         │  (MQTT Broker Protocol / JSON payload)
         ▼
   ┌───────────┐      HTTP      ┌──────────────────┐
   │   MQTT    ├───────────────►│ Flask Web Server │
   │  Broker   │                │ (Digital Twin)   │
   └───────────┘                └────────┬─────────┘
                                         │
                   ┌─────────────────────┴─────────────────────┐
                   ▼                                           ▼
         ┌───────────────────┐                       ┌───────────────────┐
         │ Chart.js Live UI  │                       │ reportlab PDF/CSV │
         │ Dashboard Panel   │                       │ Analytics Exporter│
         └───────────────────┘                       └───────────────────┘
```

---

## 📂 Project Structure

```text
Smart-Home-Energy-Monitoring-System/
├── arduino_code/
│   └── esp32_energy_monitor/
│       └── esp32_energy_monitor.ino  # ESP32 C++ Arduino Core Firmware
├── python_simulation/
│   ├── templates/
│   │   └── index.html               # Flask Web Dashboard HTML Template
│   ├── simulation_engine.py         # Physics-based energy simulator
│   └── report_generator.py          # PDF & CSV Exporter module
├── circuit_diagram/
│   └── connections.md               # Wiring table & ASCII circuit schematics
├── data/
│   └── energy_logs.csv              # Logged time-series energy dataset (Generated)
├── outputs/
│   └── energy_report.pdf            # Compiled PDF Energy Report (Generated)
├── docs/
│   └── interview_prep.md            # Placement preparation questions
├── requirements.txt                 # Python dependencies
├── main.py                          # Flask application runner
└── README.md                        # Master repository documentation
```

---

## 🔧 Hardware Configuration (Physical Setup)

### Bill of Materials (BoM)
1. **Microcontroller**: ESP32 DevKitC ($1\times$)
2. **Current Sensor**: ACS712 Hall-Effect Current Sensor Module (30A version) or SCT-013-050 Current Clamp
3. **Voltage Sensor**: ZMPT101B Active AC Single-Phase Voltage Transformer Module
4. **Relay**: 5V Single-Channel Relay Module (Optocoupler isolated)
5. **Output Devices**: 16x2 I2C LCD Display, 5V Active Piezo Buzzer, Red Alert LED, Green Status LED
6. **Passive Components**: $2\times 10\text{ k}\Omega$ resistors, $1\times 15\text{ k}\Omega$ resistor, $1\times 10\mu\text{F}$ capacitor (for signal bias, if building custom front-end)

> Refer to [connections.md](file:///c:/Users/Shravani1712/OneDrive/Desktop/IIT%20Course/IOT/IOT-Smart%20Home%20Energy%20Monitoring%20System/circuit_diagram/connections.md) for full physical wiring pins and circuit layouts.

---

## 💻 Software Installation & Execution (Virtual Simulation)

Follow these steps to run the interactive digital twin simulation dashboard locally on your computer:

### Prerequisites
* Python 3.10 or higher installed.

### Setup Steps
1. **Clone the Repository** (or open the project directory):
   ```bash
   cd "Smart-Home-Energy-Monitoring-System"
   ```

2. **Create a Virtual Environment**:
   ```bash
   python -m venv venv
   ```

3. **Activate the Virtual Environment**:
   * **Windows (PowerShell)**:
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   * **macOS / Linux**:
     ```bash
     source venv/bin/activate
     ```

4. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Execute the Server**:
   ```bash
   python main.py
   ```

6. **Access the Dashboard**:
   Open your browser and navigate to `http://localhost:5000` (or the local network IP displayed in your terminal).

---

## 📊 Sample Telemetry Data & Reports

### 1. CSV Log Output (`data/energy_logs.csv`)
```csv
Timestamp,Voltage,Current,Active_Power,Apparent_Power,Power_Factor,kWh_Total,Cost_Total,Alert_Status
2026-06-13 15:42:01,230.12,0.412,94.8,94.8,1.00,0.0001,0.00,System Operating Normally
2026-06-13 15:42:02,229.85,5.652,1292.4,1299.1,0.99,0.0005,0.00,System Operating Normally
2026-06-13 15:42:03,231.42,14.320,3298.5,3313.9,0.99,0.0014,0.01,WARNING: High load warning! Current drawing 14.32A.
```

### 2. PDF Report Features
The compiled PDF report includes:
* **KPI Metrics Block**: Summarizes energy consumed (kWh), total cost, peak current, and average power factor.
* **Sampled Data Grid**: Renders a clean grid displaying the last 15 seconds of raw electrical parameters.
* **Optimization Recommendations**: Diagnostic recommendations based on calculated power factors and standby loads.

---

## 📸 Portfolio Demonstration Checklist

To host this project successfully on GitHub, make sure you add the following assets to the `images/` directory and embed them here:

- [ ] **Project Folder Structure Screen**: Screenshot showing your file layout.
- [ ] **Circuit Diagram Schematic**: Photo of your breadboard circuit or Fritzing schematic.
- [ ] **Microcontroller Console Output**: Text or screenshot of the Arduino Serial Monitor showing RMS calculations.
- [ ] **Web Dashboard**: Screenshot of the browser dashboard running under nominal loads.
- [ ] **Overload Event Banner**: Image of the dashboard showing a red flashing banner during an overload trigger.
- [ ] **Exported PDF Report**: A snapshot of the generated PDF document page layout.
- [ ] **GitHub Commit Log**: Screen showing incremental, clean Git commits.

---

## 🎓 Academic Viva & Interview Preparation
For comprehensive study guidelines, including answers to questions regarding sensor calibration, AC signal conditioning, and system scalability, check [interview_prep.md](file:///c:/Users/Shravani1712/OneDrive/Desktop/IIT%20Course/IOT/IOT-Smart%20Home%20Energy%20Monitoring%20System/docs/interview_prep.md).

---

## 📄 License
This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
