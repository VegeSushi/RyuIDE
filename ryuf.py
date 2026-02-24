import serial
import time
import json
import os
import sys
import glob
import platform
import tkinter as tk
from tkinter import simpledialog, messagebox

BAUD = 115200
TIMEOUT = 2
CONFIG_FILE = "python.json"

# --- Load config ---
if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        try:
            config = json.load(f)
        except Exception as e:
            print(f"Error reading {CONFIG_FILE}: {e}")
            config = {}
else:
    config = {}

KEY_ID = config.get("key", 1)
PORT = config.get("port", None)

# --- Detect available serial ports ---
def detect_ports():
    system = platform.system()
    ports = []
    if system == "Windows":
        ports = [f"COM{i}" for i in range(1, 20)]
    else:  # Linux/macOS
        ports = glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")

    valid_ports = []
    for port in ports:
        try:
            with serial.Serial(port, BAUD, timeout=TIMEOUT):
                valid_ports.append(port)
        except:
            continue
    return valid_ports

# --- Popup to ask user which port to use ---
def choose_port_popup():
    ports = detect_ports()
    if not ports:
        messagebox.showerror("Error", "No serial ports detected.")
        sys.exit(1)
    elif len(ports) == 1:
        port = ports[0]
        messagebox.showinfo("Port Selected", f"Using detected port: {port}")
    else:
        root = tk.Tk()
        root.withdraw()  # Hide main window
        port = simpledialog.askstring("Select Port",
                                      "Multiple serial ports detected:\n" +
                                      "\n".join(f"{i+1}: {p}" for i, p in enumerate(ports)) +
                                      "\nEnter the number of the port to use:")
        try:
            port = ports[int(port)-1]
        except:
            messagebox.showerror("Error", "Invalid selection.")
            sys.exit(1)
        root.destroy()

    # Save selected port to config
    config["port"] = port
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    return port

# --- Assign PORT if not set ---
if PORT is None:
    PORT = choose_port_popup()

# --- Write to Pico ---
def write_text_to_pico(file_path, key_id):
    try:
        with serial.Serial(PORT, BAUD, timeout=TIMEOUT) as ser:
            header = b"write" + bytes([key_id]) + b"\n"
            ser.write(header)
            ser.flush()

            start_time = time.time()
            ready_received = False
            while time.time() - start_time < TIMEOUT:
                response = ser.readline().decode(errors="ignore").strip()
                if "READY" in response:
                    ready_received = True
                    break
            if not ready_received:
                print(f"Error: Pico did not send READY (got: {response})")
                return

            with open(file_path, "r", encoding="utf-8") as f:
                data = f.read().encode("utf-8")
                if len(data) > 1024:
                    print(f"Warning: File size {len(data)} exceeds buffer")
                ser.write(data)
                ser.write(b"\0")
                ser.flush()

            status = ser.readline().decode(errors="ignore").strip()
            print(f"Pico Write Status: {status}")

    except Exception as e:
        print(f"Serial Error (Write): {e}")

# --- Run stored script ---
def run_script_on_pico(key_id):
    try:
        with serial.Serial(PORT, BAUD, timeout=TIMEOUT) as ser:
            ser.write(b"run" + bytes([key_id]) + b"\n")
            ser.flush()
            print(f"Executing script at key {key_id}...")
    except Exception as e:
        print(f"Serial Error (Run): {e}")

# --- Main ---
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ryuf Pico TCL Tool")
    parser.add_argument("action", choices=["read", "write", "run"], help="Action to perform")
    parser.add_argument("--file", "-f", help="File path (required for write)")
    args = parser.parse_args()

    if args.action == "write":
        if not args.file:
            print("Error: --file is required for write action")
            sys.exit(1)
        write_text_to_pico(args.file, KEY_ID)
    elif args.action == "read":
        read_text_from_pico(KEY_ID)
    elif args.action == "run":
        run_script_on_pico(KEY_ID)