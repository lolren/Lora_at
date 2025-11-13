#!/usr/bin/env python3
"""
Simple Serial Test for ESP32 LoRa AT Command Bridge
Minimal script to test basic AT communication
"""

import serial
import time
import sys

def test_serial_port(port):
    """Test serial communication with ESP32"""
    print(f"Testing serial port: {port}")
    print("-" * 40)

    try:
        # Try to connect with multiple configurations
        configs = [
            {'baudrate': 115200, 'timeout': 2},
            {'baudrate': 115200, 'timeout': 2, 'dsrdtr': False},
            {'baudrate': 115200, 'timeout': 2, 'rtscts': False},
        ]

        ser = None
        for i, config in enumerate(configs):
            try:
                print(f"Attempt {i+1}: Connecting with {config}")
                ser = serial.Serial(port, **config)
                time.sleep(2)  # Wait for ESP32 to be ready
                print(f"✓ Connected successfully")
                break
            except Exception as e:
                print(f"✗ Failed: {e}")
                if ser:
                    ser.close()
                    ser = None
                continue

        if not ser:
            print("Failed to connect with any configuration")
            return False

        # Clear any pending data
        ser.reset_input_buffer()
        time.sleep(0.5)

        # Test basic AT command
        print("\n1. Testing 'AT' command...")
        ser.write(b'AT\r\n')
        ser.flush()
        time.sleep(1)

        if ser.in_waiting > 0:
            response = ser.read(ser.in_waiting).decode('ascii', errors='ignore')
            print(f"Response: {response}")
            if "OK" in response:
                print("✓ AT command successful!")
            else:
                print("? Unexpected response")
        else:
            print("✗ No response to AT command")

        # Test version command
        print("\n2. Testing 'AT+VERSION' command...")
        ser.reset_input_buffer()
        ser.write(b'AT+VERSION\r\n')
        ser.flush()
        time.sleep(2)

        if ser.in_waiting > 0:
            response = ser.read(ser.in_waiting).decode('ascii', errors='ignore')
            print(f"Response: {response}")
        else:
            print("✗ No response to AT+VERSION command")

        # Test device info
        print("\n3. Testing 'AT+INFO' command...")
        ser.reset_input_buffer()
        ser.write(b'AT+INFO\r\n')
        ser.flush()
        time.sleep(2)

        if ser.in_waiting > 0:
            response = ser.read(ser.in_waiting).decode('ascii', errors='ignore')
            print(f"Response: {response}")
        else:
            print("✗ No response to AT+INFO command")

        ser.close()
        print("\n✓ Serial port test completed")
        return True

    except Exception as e:
        print(f"✗ Error: {e}")
        if ser:
            ser.close()
        return False

def list_serial_ports():
    """List available serial ports"""
    import serial.tools.list_ports

    print("Available serial ports:")
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("No serial ports found")
        return []

    for i, port in enumerate(ports):
        print(f"  {i+1}. {port.device} - {port.description if port.description else 'No description'}")
    return [port.device for port in ports]

def main():
    """Main function"""
    print("Simple ESP32 LoRa AT Command Bridge Test")
    print("=" * 50)

    # List available ports
    available_ports = list_serial_ports()

    if not available_ports:
        print("No serial ports available")
        return

    # Get port selection
    port = None
    if len(sys.argv) > 1:
        port = sys.argv[1]
    else:
        try:
            choice = input(f"\nSelect port (1-{len(available_ports)}) or press Enter for first: ").strip()
            if choice:
                index = int(choice) - 1
                if 0 <= index < len(available_ports):
                    port = available_ports[index]
                else:
                    print("Invalid selection")
                    return
            else:
                port = available_ports[0]
        except (ValueError, KeyboardInterrupt):
            print("Invalid input")
            return

    print(f"\nTesting port: {port}")
    test_serial_port(port)

if __name__ == "__main__":
    main()