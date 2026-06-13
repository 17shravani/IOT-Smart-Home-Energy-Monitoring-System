import os
import time
from python_simulation.simulation_engine import EnergySimulator
from python_simulation.report_generator import log_to_csv, generate_pdf_report

def run_verification():
    print("==================================================")
    print("STARTING ENERGY MONITORING SYSTEM VERIFICATION")
    print("==================================================")
    
    # Paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    test_csv = os.path.join(base_dir, "data", "test_energy_logs.csv")
    test_pdf = os.path.join(base_dir, "outputs", "test_energy_report.pdf")
    
    # Ensure folders exist
    os.makedirs(os.path.dirname(test_csv), exist_ok=True)
    os.makedirs(os.path.dirname(test_pdf), exist_ok=True)
    
    # Clear old test files if they exist
    if os.path.exists(test_csv):
        os.remove(test_csv)
    if os.path.exists(test_pdf):
        os.remove(test_pdf)
        
    print("[1/3] Initializing Energy Simulator...")
    sim = EnergySimulator()
    
    # Turn on a few appliances to generate load
    sim.toggle_appliance("air_conditioner")
    sim.toggle_appliance("water_heater")
    
    print("[2/3] Simulating 10 seconds of active electrical loads and logging to CSV...")
    for i in range(1, 11):
        status = sim.update()
        log_to_csv(status, test_csv)
        print(f"  Sample #{i:02d}: {status['voltage']}V | {status['current']}A | {status['active_power']}W | Cum: {status['kwh_total']:.6f} kWh | {status['alert_level'].upper()}")
        time.sleep(0.1) # Accelerated simulation ticks
        
    print("[3/3] Compiling PDF report from logged CSV telemetry...")
    try:
        generate_pdf_report(test_csv, test_pdf)
        print("  PDF Report compiled successfully.")
    except Exception as e:
        print(f"  ERROR compiling PDF report: {e}")
        return False
        
    # Check output existence and size
    csv_ok = os.path.exists(test_csv) and os.path.getsize(test_csv) > 0
    pdf_ok = os.path.exists(test_pdf) and os.path.getsize(test_pdf) > 0
    
    if csv_ok and pdf_ok:
        print("\n==================================================")
        print("VERIFICATION COMPLETED: ALL SYSTEMS FUNCTIONAL!")
        print(f"  Test CSV Log: {test_csv}")
        print(f"  Test PDF Report: {test_pdf}")
        print("==================================================")
        return True
    else:
        print("\n==================================================")
        print("VERIFICATION FAILED: Missing or empty output files.")
        print("==================================================")
        return False

if __name__ == "__main__":
    run_verification()
