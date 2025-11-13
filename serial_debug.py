#!/usr/bin/env python3
"""
Serial Debug Script for ESP32 LoRa AT Command Bridge

This script helps debug serial communication issues step by step.
"""

import serial
import time
import sys

class SerialDebugger:
    def __init__(self, port='/dev/ttyUSB0', baud_rate=115200):
        self.port = port
        self.baud_rate = baud_rate
        self.serial = None

    def connect(self):
        """Connect to serial port with detailed logging"""
        print(f"Attempting to connect to {self.port} at {self.baud_rate} baud...")

        try:
            # Try different serial port configurations
            configs = [
                {'baudrate': self.baud_rate, 'timeout': 2, 'write_timeout': 2},
                {'baudrate': self.baud_rate, 'timeout': 3, 'write_timeout': 3, 'dsrdtr': False},
                {'baudrate': self.baud_rate, 'timeout': 1, 'write_timeout': 1, 'rtscts': False},
            ]

            for i, config in enumerate(configs):
                try:
                    print(f"  Trying configuration {i+1}: {config}")
                    self.serial = serial.Serial(self.port, **config)
                    time.sleep(2)  # Wait for connection to stabilize
                    print(f"✓ Connected successfully with config {i+1}")
                    return True
                except Exception as e:
                    print(f"  ✗ Config {i+1} failed: {e}")
                    if self.serial:
                        self.serial.close()
                        self.serial = None
                    continue

            return False

        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False

    def test_raw_communication(self):
        """Test raw serial communication"""
        print("\n" + "="*50)
        print("TESTING RAW SERIAL COMMUNICATION")
        print("="*50)

        if not self.serial:
            print("✗ Not connected to serial port")
            return False

        try:
            # Clear buffers
            print("Clearing input/output buffers...")
            self.serial.reset_input_buffer()
            self.serial.reset_output_buffer()
            time.sleep(0.5)

            # Send simple test
            print("Sending 'AT' command...")
            test_command = b"AT\r\n"
            bytes_written = self.serial.write(test_command)
            self.serial.flush()
            print(f"Sent {bytes_written} bytes: {test_command}")

            # Wait and read response
            print("Waiting for response...")
            time.sleep(1)

            if self.serial.in_waiting > 0:
                raw_response = self.serial.read(self.serial.in_waiting)
                print(f"Received {len(raw_response)} bytes: {raw_response}")
                print(f"Decoded: {raw_response.decode('ascii', errors='ignore')}")
            else:
                print("No data received")

            return True

        except Exception as e:
            print(f"✗ Communication test failed: {e}")
            return False

    def test_at_commands(self):
        """Test AT commands with different line endings"""
        print("\n" + "="*50)
        print("TESTING DIFFERENT COMMAND FORMATS")
        print("="*50)

        if not self.serial:
            print("✗ Not connected to serial port")
            return False

        # Test different command formats
        test_commands = [
            ("AT\r\n", "Standard CRLF"),
            ("AT\n", "LF only"),
            ("AT\r", "CR only"),
            ("AT", "No line ending"),
        ]

        for command, description in test_commands:
            print(f"\nTesting: {description}")
            print(f"Command: {repr(command)}")

            try:
                # Clear buffers
                self.serial.reset_input_buffer()
                time.sleep(0.1)

                # Send command
                self.serial.write(command.encode())
                self.serial.flush()

                # Wait for response
                time.sleep(1)

                # Read response
                response = b""
                start_time = time.time()
                self.serial.timeout = 0.1

                while time.time() - start_time < 2:
                    if self.serial.in_waiting > 0:
                        response += self.serial.read(self.serial.in_waiting)
                    else:
                        time.sleep(0.05)

                if response:
                    print(f"  ✓ Response: {response.decode('ascii', errors='ignore')}")
                else:
                    print("  ✗ No response")

            except Exception as e:
                print(f"  ✗ Error: {e}")

    def test_baud_rates(self):
        """Test different baud rates"""
        print("\n" + "="*50)
        print("TESTING DIFFERENT BAUD RATES")
        print("="*50)

        baud_rates = [9600, 19200, 38400, 57600, 115200, 230400]

        for baud in baud_rates:
            print(f"\nTesting baud rate: {baud}")

            try:
                # Close current connection
                if self.serial:
                    self.serial.close()

                # Open with new baud rate
                self.serial = serial.Serial(self.port, baud, timeout=2)
                time.sleep(2)

                # Send AT command
                self.serial.write(b"AT\r\n")
                self.serial.flush()
                time.sleep(1)

                # Read response
                if self.serial.in_waiting > 0:
                    response = self.serial.read(self.serial.in_waiting).decode('ascii', errors='ignore')
                    if "OK" in response:
                        print(f"  ✓ Success at {baud} baud")
                        self.baud_rate = baud
                        return True
                    else:
                        print(f"  ✗ Response: {response.strip()}")
                else:
                    print(f"  ✗ No response at {baud} baud")

                self.serial.close()
                self.serial = None

            except Exception as e:
                print(f"  ✗ Error at {baud} baud: {e}")

        return False

    def monitor_port(self, duration=10):
        """Monitor serial port for any incoming data"""
        print(f"\n" + "="*50)
        print(f"MONITORING PORT FOR {duration} SECONDS")
        print("="*50)
        print("Send AT commands from Arduino Serial Monitor to test...")

        start_time = time.time()
        while time.time() - start_time < duration:
            if self.serial and self.serial.in_waiting > 0:
                data = self.serial.read(self.serial.in_waiting)
                timestamp = time.strftime("%H:%M:%S")
                print(f"[{timestamp}] {data.decode('ascii', errors='ignore').strip()}")
            time.sleep(0.1)

        print("Monitoring stopped")

    def interactive_test(self):
        """Interactive command testing"""
        print("\n" + "="*50)
        print("INTERACTIVE COMMAND TESTING")
        print("="*50)
        print("Type commands to send (or 'quit' to exit):")

        while True:
            try:
                cmd = input(f"{self.port}> ").strip()

                if cmd.lower() in ['quit', 'exit']:
                    break

                if not cmd:
                    continue

                # Add line endings if not present
                if not cmd.endswith('\r') and not cmd.endswith('\n'):
                    cmd += '\r\n'

                try:
                    # Clear input buffer
                    self.serial.reset_input_buffer()

                    # Send command
                    self.serial.write(cmd.encode())
                    self.serial.flush()

                    # Read response
                    time.sleep(0.5)
                    response = ""
                    start_time = time.time()
                    self.serial.timeout = 0.1

                    while time.time() - start_time < 3:
                        if self.serial.in_waiting > 0:
                            response += self.serial.read(self.serial.in_waiting).decode('ascii', errors='ignore')
                        else:
                            time.sleep(0.05)
                            if response and "OK" in response:
                                break

                    print(f"Response: {response}")

                except Exception as e:
                    print(f"Error: {e}")

            except KeyboardInterrupt:
                break

    def cleanup(self):
        """Cleanup serial connection"""
        if self.serial:
            self.serial.close()
            print("✓ Serial connection closed")

def main():
    """Main function"""
    port = sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyUSB0'

    debugger = SerialDebugger(port)

    try:
        # Step 1: Connect
        if not debugger.connect():
            print("Failed to connect to serial port")
            return

        # Step 2: Test raw communication
        if not debugger.test_raw_communication():
            print("Raw communication test failed")

        # Step 3: Test different command formats
        debugger.test_at_commands()

        # Step 4: Test different baud rates if needed
        if input("\nTest different baud rates? (y/n): ").lower() == 'y':
            debugger.test_baud_rates()

        # Step 5: Interactive testing
        if input("\nStart interactive testing? (y/n): ").lower() == 'y':
            debugger.interactive_test()

        # Step 6: Monitor port
        if input("\nMonitor port for activity? (y/n): ").lower() == 'y':
            duration = input("Monitoring duration in seconds (default 10): ").strip()
            duration = int(duration) if duration.isdigit() else 10
            debugger.monitor_port(duration)

    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        debugger.cleanup()

if __name__ == "__main__":
    main()