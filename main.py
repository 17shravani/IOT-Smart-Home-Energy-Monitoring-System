import os
import threading
import time
from flask import Flask, jsonify, request, send_file, render_template

from python_simulation.simulation_engine import EnergySimulator
from python_simulation.report_generator import log_to_csv, generate_pdf_report

app = Flask(
    __name__,
    template_folder=os.path.abspath("python_simulation/templates"),
    static_folder=os.path.abspath("python_simulation/static")
)

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "energy_logs.csv")
PDF_PATH = os.path.join(BASE_DIR, "outputs", "energy_report.pdf")

# Create folders if they don't exist
os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "outputs"), exist_ok=True)

# Initialize simulation engine
simulator = EnergySimulator()

# Lock for thread safety
sim_lock = threading.Lock()

def simulation_background_loop():
    """Background worker that updates the simulator and logs data once per second."""
    print("Background energy simulation thread started...")
    while True:
        with sim_lock:
            # Update physical calculations
            status = simulator.update()
            
            # Log active telemetry to CSV
            log_to_csv(status, CSV_PATH)
            
        time.sleep(1.0)

# Start background thread
bg_thread = threading.Thread(target=simulation_background_loop, daemon=True)
bg_thread.start()

@app.route("/")
def dashboard():
    """Renders the main simulation dashboard HTML."""
    return render_template("index.html")

@app.route("/api/status", methods=["GET"])
def get_status():
    """Exposes real-time simulation metrics."""
    with sim_lock:
        return jsonify(simulator.get_status())

@app.route("/api/toggle/<appliance>", methods=["POST"])
def toggle_appliance(appliance):
    """Toggles appliance state via dashboard interface."""
    with sim_lock:
        success, new_state = simulator.toggle_appliance(appliance)
        if success:
            return jsonify({
                "status": "success",
                "appliance": appliance,
                "state": new_state,
                "message": f"{appliance.replace('_', ' ').title()} turned {'ON' if new_state else 'OFF'}"
            })
        return jsonify({"status": "error", "message": "Appliance not found"}), 404

@app.route("/api/toggle_fault/<fault>", methods=["POST"])
def toggle_fault(fault):
    """Toggles simulated electrical fault states."""
    with sim_lock:
        success, new_state = simulator.toggle_fault(fault)
        if success:
            return jsonify({
                "status": "success",
                "fault": fault,
                "state": new_state,
                "message": f"Simulated {fault.replace('_', ' ').title()} {'ACTIVATED' if new_state else 'DEACTIVATED'}"
            })
        return jsonify({"status": "error", "message": "Fault type not found"}), 404

@app.route("/api/toggle_solar", methods=["POST"])
def toggle_solar():
    """Toggles the solar array PV simulation."""
    with sim_lock:
        state = simulator.toggle_solar()
        return jsonify({
            "status": "success",
            "solar_active": state,
            "message": f"Solar PV Generation Panel {'CONNECTED' if state else 'DISCONNECTED'}"
        })

@app.route("/api/toggle_battery", methods=["POST"])
def toggle_battery():
    """Toggles the battery storage simulation."""
    with sim_lock:
        state = simulator.toggle_battery()
        return jsonify({
            "status": "success",
            "battery_active": state,
            "message": f"Home Battery Energy Storage System {'CONNECTED' if state else 'DISCONNECTED'}"
        })

@app.route("/api/set_time", methods=["POST"])
def set_time():
    """Sets the simulated hour of day."""
    data = request.json or {}
    hour = data.get("hour", 12)
    with sim_lock:
        new_hour = simulator.set_simulated_hour(hour)
        tariff = simulator.get_tariff_rate()
        return jsonify({
            "status": "success",
            "simulated_hour": new_hour,
            "tariff_rate": tariff,
            "message": f"Simulated clock advanced to {new_hour:02d}:00. Active Tariff: Rs {tariff:.2f}/kWh"
        })

@app.route("/api/copilot", methods=["POST"])
def copilot_query():
    """Context-aware AI Copilot agent that answers queries based on real-time telemetry."""
    data = request.json or {}
    question = data.get("question", "").lower().strip()
    
    with sim_lock:
        status = simulator.get_status()
        voltage = status["voltage"]
        current = status["current"]
        active_power = status["active_power"]
        pf = status["power_factor"]
        relay_tripped = status["relay_tripped"]
        
        solar_active = status["solar_active"]
        solar_power = status["solar_power"]
        battery_active = status["battery_active"]
        battery_soc = status["battery_soc"]
        battery_power = status["battery_power"]
        net_power = status["net_power"]
        tariff_rate = status["tariff_rate"]
        sim_hour = status["simulated_hour"]
        
        # Context-aware logic matching
        if any(w in question for w in ["save", "reduce", "bill", "cost", "saving"]):
            # Advise based on net metering
            if solar_active and solar_power > 0:
                answer = (
                    f"DomoSense Oracle Agent advises: Your solar array is generating <b>{solar_power:.1f}W</b>, "
                    f"offsetting your active home load of <b>{active_power:.1f}W</b>. Net grid power is <b>{net_power:.1f}W</b>. "
                    f"At current rate of Rs. {tariff_rate:.2f}/kWh, you are {'saving money' if net_power < 0 else 'drawing less grid power'}. "
                    f"To maximize ROI, shift laundry or dishwasher activities to the middle of the day (10 AM - 3 PM) to run them purely on solar."
                )
            else:
                answer = (
                    f"DomoSense Oracle Agent advises: Active load is {active_power:.1f}W (Tariff: Rs. {tariff_rate:.2f}/kWh). "
                    f"Consider activating your Solar PV Array to offset daytime load. To reduce billing costs during peak pricing "
                    f"(6 PM - 10 PM, Rs. {simulator.base_tariff_rate*1.6:.2f}/kWh), enable your Battery Storage System to discharge and cover home loads."
                )
                
        elif any(w in question for w in ["solar", "pv", "sun", "generation", "export"]):
            if solar_active:
                answer = (
                    f"DomoSense Oracle Agent reports: Solar PV Array is connected. Currently producing <b>{solar_power:.1f}W</b>. "
                    f"Solar production peaks at 12:00 PM. Net energy flow: "
                    f"{'Exporting surplus to grid' if net_power < 0 else 'Supplementing grid import'}."
                )
            else:
                answer = "DomoSense Oracle Agent reports: Solar panels are DISCONNECTED. Toggle the Solar PV switch in the Switchboard to begin net metering."
                
        elif any(w in question for w in ["battery", "storage", "soc", "charge"]):
            if battery_active:
                flow_state = "Charging" if battery_power < 0 else ("Discharging" if battery_power > 0 else "Idle")
                flow_val = abs(battery_power)
                answer = (
                    f"DomoSense Prophet Agent diagnostics: Home Battery Storage is active. "
                    f"State of Charge (SoC): <b>{battery_soc}%</b>. Current mode: <b>{flow_state}</b> at {flow_val:.1f}W. "
                    f"Battery will charge when solar generation exceeds household loads, and discharge to cover sags."
                )
            else:
                answer = "DomoSense Prophet Agent reports: Home Battery Storage is inactive. Toggle the Battery switch in the Switchboard to enable peak shaving."
                
        elif any(w in question for w in ["tariff", "pricing", "rate", "peak", "schedule"]):
            peak_msg = "PEAK DEMAND RATE (1.6x multiplier)" if 18 <= sim_hour <= 22 else ("OFF-PEAK SAVINGS RATE (0.6x multiplier)" if sim_hour >= 23 or sim_hour <= 6 else "Standard Rate")
            answer = (
                f"DomoSense Oracle Agent reports: Current simulated time is {sim_hour:02d}:00. "
                f"Active Tariff Rate: <b>Rs. {tariff_rate:.2f}/kWh</b> ({peak_msg}). "
                f"Daily billing curves show that scheduling high-power loads outside 6 PM - 10 PM reduces costs by up to 40%."
            )
            
        elif any(w in question for w in ["relay", "trip", "danger", "overload"]):
            if relay_tripped:
                answer = (
                    f"DomoSense Prophet Agent reports: Overload triggered. Total current exceeded the 15A limit. "
                    f"Deactivate heavy appliances (AC / Water Heater) and click **Reset Safety Relay**."
                )
            else:
                answer = f"DomoSense Prophet Agent reports: Line current is safe at {current:.2f}A. Overload safety margins are secure."
                
        elif any(w in question for w in ["pf", "power factor", "efficiency", "reactive"]):
            answer = f"DomoSense Prophet Agent reports: Power Factor is active at {pf:.2f}. Reactive shift is {Math.acos(pf)*(180/Math.PI):.1f}°."
            
        elif any(w in question for w in ["voltage", "sag", "brownout"]):
            answer = f"DomoSense Shield Agent reports: Voltage is {voltage:.1f}V. Grid-sag simulation: {'Active' if simulator.grid_sag else 'Inactive'}."
            
        else:
            answer = (
                "DomoSense Nexus Agent: Welcome! Ask me questions about microgrid operations:<br/>"
                "• <i>'How does solar generation affect my bill?'</i><br/>"
                "• <i>'What is the state of my battery storage?'</i><br/>"
                "• <i>'Explain current grid tariff pricing'</i>"
            )
            
        return jsonify({
            "status": "success",
            "reply": answer,
            "agent": "Nexus Orchestrator"
        })

@app.route("/api/reset_relay", methods=["POST"])
def reset_relay():
    """Resets the safety relay after an overload trip."""
    with sim_lock:
        simulator.reset_relay()
        return jsonify({
            "status": "success",
            "message": "Overload safety relay reset. Electrical circuit closed."
        })

@app.route("/api/export_pdf", methods=["GET"])
def export_pdf():
    """Triggers generation of the PDF report and sends the file to the client."""
    with sim_lock:
        try:
            generate_pdf_report(CSV_PATH, PDF_PATH)
            return send_file(
                PDF_PATH,
                as_attachment=True,
                download_name="smart_home_energy_report.pdf",
                mimetype="application/pdf"
            )
        except Exception as e:
            return jsonify({
                "status": "error",
                "message": f"Failed to generate report: {str(e)}"
            }), 500

@app.route("/api/clear_logs", methods=["POST"])
def clear_logs():
    """Wipes the CSV log file to start a fresh logging session."""
    with sim_lock:
        try:
            if os.path.exists(CSV_PATH):
                os.remove(CSV_PATH)
            
            # Re-initialize simulation cumulative stats
            simulator.wh_total = 0.0
            simulator.cost_total = 0.0
            
            return jsonify({
                "status": "success",
                "message": "Telemetry logs cleared. Cumulative Wh reset to 0."
            })
        except Exception as e:
            return jsonify({
                "status": "error",
                "message": f"Failed to clear logs: {str(e)}"
            }), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
