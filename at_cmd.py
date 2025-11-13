#!/usr/bin/env python3
"""
AT Command Line Tool

A simple command-line tool for sending individual AT commands
to the ESP32 LoRa device without maintaining a persistent connection.

Usage: ./at_cmd.py <command> [port] [baud]

Examples:
    ./at_cmd.py "AT"
    ./at_cmd.py "AT+FREQ=868.3" /dev/ttyUSB0
    ./at_cmd.py "AT+SEND=Hello" /dev/ttyUSB0 115200
"""

import serial
import time
import sys
import argparse

def send_command(port, baud_rate, command, timeout=3):
    """Send single AT command and return response"""
    try:
        # Open serial port
        ser = serial.Serial(port, baud_rate, timeout=timeout, write_timeout=timeout)
        time.sleep(1)  # Wait for ESP32 to be ready

        # Clear input buffer
        ser.reset_input_buffer()
        time.sleep(0.1)

        # Send command
        full_command = f"{command}\r\n"
        ser.write(full_command.encode())
        ser.flush()

        # Read response
        time.sleep(0.5)
        response = ""
        start_time = time.time()
        ser.timeout = 0.1

        while time.time() - start_time < timeout:
            if ser.in_waiting > 0:
                line = ser.readline().decode('ascii', errors='ignore').strip()
                if line:
                    response += line + "\n"
                    if "OK" in line or line.startswith("+ERROR"):
                        break
            else:
                time.sleep(0.05)

        # Close connection
        ser.close()

        return response.strip()

    except Exception as e:
        return f"ERROR: {e}"

def main():
    parser = argparse.ArgumentParser(
        description='Send AT command to ESP32 LoRa device',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('command', help='AT command to send (e.g., "AT", "AT+FREQ=868.3")')
    parser.add_argument('port', nargs='?', default='/dev/ttyUSB0', help='Serial port (default: /dev/ttyUSB0)')
    parser.add_argument('--baud', type=int, default=115200, help='Baud rate (default: 115200)')
    parser.add_argument('--timeout', type=int, default=3, help='Timeout in seconds (default: 3)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    if args.verbose:
        print(f"Port: {args.port}")
        print(f"Baud: {args.baud}")
        print(f"Command: {args.command}")
        print(f"Timeout: {args.timeout}s")
        print()

    # Send command
    response = send_command(args.port, args.baud, args.command, args.timeout)

    # Display response
    if response:
        if not response.startswith("ERROR"):
            for line in response.split('\n'):
                print(line)
        else:
            print(response, file=sys.stderr)
            sys.exit(1)
    else:
        print("No response received", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()