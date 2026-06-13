import random
import time
import math

class EnergySimulator:
    def __init__(self):
        # Nominal line voltage
        self.nominal_voltage = 230.0
        self.base_tariff_rate = 7.50 # Rupees/kWh
        
        # Microgrid parameters
        self.solar_active = False
        self.battery_active = False
        self.battery_soc = 65.0      # State of Charge (65% default)
        self.battery_capacity = 5000.0 # 5 kWh capacity
        self.simulated_hour = 12     # Default simulated time: Noon (12:00)
        self.solar_power = 0.0
        self.battery_power = 0.0     # + discharging, - charging
        self.net_power = 0.0
        
        self.overload_current_threshold = 15.0 # Amps
        
        # Appliance profiles
        self.appliances = {
            "refrigerator": {
                "name": "Smart Refrigerator",
                "base_power": 150.0,
                "pf": 0.82,
                "state": True,
                "type": "inductive",
                "cycle_time": 30,
                "cycle_counter": 0
            },
            "air_conditioner": {
                "name": "Inverter AC",
                "base_power": 1200.0,
                "pf": 0.88,
                "state": False,
                "type": "inductive"
            },
            "led_lighting": {
                "name": "Home LED Lights",
                "base_power": 80.0,
                "pf": 0.95,
                "state": True,
                "type": "resistive"
            },
            "water_heater": {
                "name": "Geyser/Water Heater",
                "base_power": 2000.0,
                "pf": 0.99,
                "state": False,
                "type": "resistive"
            }
        }
        
        # State variables
        self.voltage = self.nominal_voltage
        self.active_power = 0.0
        self.apparent_power = 0.0
        self.current = 0.0
        self.power_factor = 1.0
        self.wh_total = 0.0
        self.cost_total = 0.0
        self.relay_tripped = False
        self.grid_sag = False
        self.phase_imbalance = False
        self.alert_message = "System Healthy"
        self.alert_level = "normal"
        self.last_update_time = time.time()
        
    def toggle_appliance(self, name):
        if name in self.appliances:
            self.appliances[name]["state"] = not self.appliances[name]["state"]
            return True, self.appliances[name]["state"]
        return False, False

    def toggle_fault(self, name):
        if name == "grid_sag":
            self.grid_sag = not self.grid_sag
            return True, self.grid_sag
        elif name == "phase_imbalance":
            self.phase_imbalance = not self.phase_imbalance
            return True, self.phase_imbalance
        return False, False

    def toggle_solar(self):
        self.solar_active = not self.solar_active
        return self.solar_active

    def toggle_battery(self):
        self.battery_active = not self.battery_active
        return self.battery_active

    def set_simulated_hour(self, hour):
        self.simulated_hour = int(hour) % 24
        return self.simulated_hour

    def reset_relay(self):
        self.relay_tripped = False
        self.alert_message = "Relay reset. Power restored."
        self.alert_level = "normal"

    def get_tariff_rate(self):
        """Dynamic peak-pricing model based on time of day."""
        h = self.simulated_hour
        # Peak rate (6 PM to 10 PM)
        if 18 <= h <= 22:
            return self.base_tariff_rate * 1.6 # 12.0 INR/kWh
        # Off-peak rate (11 PM to 6 AM)
        elif h >= 23 or h <= 6:
            return self.base_tariff_rate * 0.6 # 4.50 INR/kWh
        # Standard rate
        else:
            return self.base_tariff_rate # 7.50 INR/kWh

    def update(self):
        current_time = time.time()
        dt = current_time - self.last_update_time
        self.last_update_time = current_time
        
        # Handle refrigerator cycling simulation
        ref = self.appliances["refrigerator"]
        ref["cycle_counter"] += 1
        if ref["cycle_counter"] >= ref["cycle_time"]:
            ref["cycle_counter"] = 0
            if random.random() > 0.4:
                ref["state"] = not ref["state"]

        # 1. Voltage Simulation
        if not self.relay_tripped:
            if self.grid_sag:
                self.voltage = 165.0 + random.uniform(-1.0, 1.0)
            else:
                self.voltage = self.nominal_voltage + random.gauss(0, 1.5)
                self.voltage += 2.0 * math.sin(current_time / 60.0)
        else:
            self.voltage = 0.0

        # 2. Power Calculations
        total_active_power = 0.0
        total_apparent_power = 0.0
        
        if not self.relay_tripped:
            # Standby/baseload of the house
            total_active_power = 15.0 + random.uniform(0.5, 3.0) 
            base_pf = 0.90 if not self.phase_imbalance else 0.55
            total_apparent_power = total_active_power / base_pf
            
            for app_key, app in self.appliances.items():
                if app["state"]:
                    variation = random.uniform(-0.02 * app["base_power"], 0.02 * app["base_power"])
                    p_active = app["base_power"] + variation
                    pf = app["pf"] if not self.phase_imbalance else max(0.50, app["pf"] - 0.25)
                    p_apparent = p_active / pf
                    
                    total_active_power += p_active
                    total_apparent_power += p_apparent
                    
            self.active_power = total_active_power
            self.apparent_power = total_apparent_power
            self.power_factor = self.active_power / self.apparent_power if self.apparent_power > 0 else 1.0
            
            # 3. Solar Generation (Bell curve peaking at Noon)
            if self.solar_active:
                h = self.simulated_hour
                # Solar generation curve (peaking at hour 12)
                if 6 <= h <= 18:
                    # Normalized curve: generation peaks at noon (12:00)
                    rad = (h - 6) * math.PI / 12.0
                    self.solar_power = 1500.0 * math.sin(rad) + random.uniform(-20, 20)
                    self.solar_power = max(0.0, self.solar_power)
                else:
                    self.solar_power = 0.0
            else:
                self.solar_power = 0.0

            # 4. Battery Storage dynamics
            # Battery acts to balance load:
            # If Solar power > Active power, charge battery with excess
            # If Active power > Solar power and Battery is active, discharge battery to cover load
            self.battery_power = 0.0
            excess_solar = self.solar_power - self.active_power
            
            if self.battery_active:
                if excess_solar > 0:
                    # Solar excess: charge battery
                    if self.battery_soc < 100.0:
                        charge_rate = min(excess_solar, 1000.0) # max 1 kW charge speed
                        # Wh delta added to battery
                        self.battery_soc += (charge_rate * (dt / 3600.0) / self.battery_capacity) * 100.0
                        self.battery_soc = min(100.0, self.battery_soc)
                        self.battery_power = -charge_rate # charging is negative flow
                else:
                    # Load excess: discharge battery to help home
                    if self.battery_soc > 5.0:
                        deficit = -excess_solar
                        discharge_rate = min(deficit, 1500.0) # max 1.5 kW discharge speed
                        # Wh delta removed from battery
                        self.battery_soc -= (discharge_rate * (dt / 3600.0) / self.battery_capacity) * 100.0
                        self.battery_soc = max(0.0, self.battery_soc)
                        self.battery_power = discharge_rate # discharging is positive flow
            
            # 5. Net Grid Power Calculation
            # Net Power = Active Power - Solar - Battery power
            # If positive, we import from grid. If negative, we export to grid.
            self.net_power = self.active_power - self.solar_power - self.battery_power
            
            # Current = Apparent Power / Voltage
            self.current = self.apparent_power / self.voltage if self.voltage > 0 else 0.0
            
            # 6. Cumulative Billing Calculations using Net Grid Power & Tariff
            tariff_rate = self.get_tariff_rate()
            # If net power is negative (exporting), we subtract cost (earning credits)
            net_energy_wh = self.net_power * (dt / 3600.0)
            self.wh_total += net_energy_wh
            
            self.cost_total = (self.wh_total / 1000.0) * tariff_rate
            
            # 7. Overload and Alert Logic
            if self.current > self.overload_current_threshold:
                self.relay_tripped = True
                self.active_power = 0.0
                self.apparent_power = 0.0
                self.current = 0.0
                self.power_factor = 1.0
                self.voltage = 0.0
                self.net_power = 0.0
                self.solar_power = 0.0
                self.battery_power = 0.0
                self.alert_message = f"CRITICAL: Overload Current detected ({self.current:.2f}A > {self.overload_current_threshold}A). Safety relay tripped!"
                self.alert_level = "danger"
            elif self.current > self.overload_current_threshold * 0.8:
                self.alert_message = f"WARNING: High load warning! Current drawing {self.current:.2f}A."
                self.alert_level = "warning"
            else:
                self.alert_message = "System Operating Normally"
                self.alert_level = "normal"
        else:
            # If relay is tripped
            self.active_power = 0.0
            self.apparent_power = 0.0
            self.current = 0.0
            self.power_factor = 1.0
            self.voltage = 0.0
            self.net_power = 0.0
            self.solar_power = 0.0
            self.battery_power = 0.0
            
        return self.get_status()

    def get_status(self):
        return {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "simulated_time": f"{self.simulated_hour:02d}:00",
            "simulated_hour": self.simulated_hour,
            "tariff_rate": round(self.get_tariff_rate(), 2),
            "voltage": round(self.voltage, 2),
            "current": round(self.current, 3),
            "active_power": round(self.active_power, 1),
            "apparent_power": round(self.apparent_power, 1),
            "power_factor": round(self.power_factor, 2),
            "solar_active": self.solar_active,
            "solar_power": round(self.solar_power, 1),
            "battery_active": self.battery_active,
            "battery_power": round(self.battery_power, 1),
            "battery_soc": round(self.battery_soc, 1),
            "net_power": round(self.net_power, 1),
            "wh_total": round(self.wh_total, 3),
            "kwh_total": round(self.wh_total / 1000.0, 4),
            "cost_total": round(self.cost_total, 2),
            "relay_tripped": self.relay_tripped,
            "grid_sag": self.grid_sag,
            "phase_imbalance": self.phase_imbalance,
            "alert_message": self.alert_message,
            "alert_level": self.alert_level,
            "appliances": {
                k: {
                    "name": v["name"],
                    "state": v["state"],
                    "power": round(v["base_power"] if v["state"] else 0.0, 1)
                } for k, v in self.appliances.items()
            }
        }
