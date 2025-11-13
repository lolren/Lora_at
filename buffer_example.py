#!/usr/bin/env python3
"""
Buffer Mode Example Script for ESP32 LoRa AT Command Bridge

This script demonstrates how to use buffer mode for background packet reception
while the main application is busy with other tasks.
"""

import serial
import time
import threading
from datetime import datetime

class LoRaBufferExample:
    def __init__(self, port='/dev/ttyUSB0', baud_rate=115200):
        self.port = port
        self.baud_rate = baud_rate
        self.serial = None
        self.running = False
        self.buffer_enabled = False

    def connect(self):
        """Connect to LoRa device"""
        try:
            self.serial = serial.Serial(self.port, self.baud_rate, timeout=2)
            time.sleep(2)  # Wait for connection to stabilize
            print(f"✓ Connected to {self.port}")
            return True
        except Exception as e:
            print(f"✗ Failed to connect: {e}")
            return False

    def send_command(self, command, timeout=1):
        """Send AT command and return response"""
        if not self.serial:
            return "ERROR: Not connected"

        try:
            # Clear any pending data
            self.serial.reset_input_buffer()

            # Send command
            full_command = f"{command}\r\n"
            self.serial.write(full_command.encode())
            self.serial.flush()

            # Read response
            time.sleep(0.2)
            response = ""
            start_time = time.time()

            while time.time() - start_time < timeout:
                if self.serial.in_waiting > 0:
                    line = self.serial.readline().decode().strip()
                    if line:
                        response += line + "\n"
                        if "OK" in line or "ERROR" in line:
                            break
                time.sleep(0.05)

            return response.strip()

        except Exception as e:
            return f"ERROR: {e}"

    def setup_buffer_mode(self):
        """Setup LoRa device for buffer mode operation"""
        print("Setting up LoRa device for buffer mode...")

        # Test basic connectivity
        response = self.send_command("AT")
        if "OK" not in response:
            print("✗ Device not responding to AT command")
            return False

        # Configure LoRa parameters (EU868)
        print("Configuring LoRa parameters...")
        self.send_command("AT+FREQ=868.3")
        self.send_command("AT+BW=125")
        self.send_command("AT+SF=10")
        self.send_command("AT+CR=7")

        # Enable buffer mode
        print("Enabling buffer mode...")
        response = self.send_command("AT+BUFFER_RECEIVE=1")
        if "+BUFFER_RECEIVE=Enabled" in response:
            self.buffer_enabled = True
            print("✓ Buffer mode enabled")
        else:
            print(f"✗ Failed to enable buffer mode: {response}")
            return False

        # Enable auto-clear
        self.send_command("AT+BUFFER_AUTOCLEAR=1")

        # Clear any existing buffer
        self.send_command("AT+BUFFER_CLEAR")

        print("✓ Buffer mode setup complete")
        return True

    def check_buffer(self):
        """Check for buffered packets and return them"""
        if not self.buffer_enabled:
            return []

        # Get buffer count
        response = self.send_command("AT+BUFFER_COUNT?")

        if "+BUFFER_COUNT=0" in response:
            return []

        packets = []

        # Extract count from response
        for line in response.split('\n'):
            if '+BUFFER_COUNT=' in line:
                try:
                    count = int(line.split('=')[1])
                    break
                except:
                    count = 0

        # Read all buffered packets
        for _ in range(count):
            response = self.send_command("AT+READ_BUFFER")
            if "+READ_BUFFER=" in response:
                for line in response.split('\n'):
                    if line.startswith('+READ_BUFFER='):
                        # Parse: +READ_BUFFER=len,data,RSSI:xx,SNR:xx,TIME:xx
                        parts = line.split(',')
                        if len(parts) >= 5:
                            packet = {
                                'length': int(parts[0].split('=')[1]),
                                'content': parts[1],
                                'rssi': float(parts[2].split(':')[1]),
                                'snr': float(parts[3].split(':')[1]),
                                'timestamp': datetime.now()
                            }
                            packets.append(packet)
                            print(f"📡 Received: {packet['content']} (RSSI: {packet['rssi']}, SNR: {packet['snr']})")
                        break

        return packets

    def send_test_packet(self, message):
        """Send a test packet"""
        response = self.send_command(f"AT+SEND={message}")
        if "+TX=OK" in response:
            print(f"📤 Sent: {message}")
        else:
            print(f"✗ Send failed: {response}")

    def main_loop(self):
        """Main application loop"""
        print("\n" + "="*50)
        print("BUFFER MODE EXAMPLE - MAIN APPLICATION")
        print("="*50)
        print("The device is now in buffer mode.")
        print("Incoming packets will be buffered automatically.")
        print("Type messages to send, or 'quit' to exit.")
        print("="*50 + "\n")

        self.running = True

        # Start buffer checking thread
        buffer_thread = threading.Thread(target=self.buffer_checker, daemon=True)
        buffer_thread.start()

        # Main interactive loop
        while self.running:
            try:
                user_input = input("Enter message to send (or 'quit'): ").strip()

                if user_input.lower() == 'quit':
                    self.running = False
                elif user_input:
                    self.send_test_packet(user_input)
                else:
                    # Show buffer status
                    response = self.send_command("AT+BUFFER_COUNT?")
                    for line in response.split('\n'):
                        if '+BUFFER_COUNT=' in line:
                            count = line.split('=')[1]
                            print(f"Buffer status: {count} packets waiting")
                            break

            except KeyboardInterrupt:
                self.running = False
                print("\nExiting...")

    def buffer_checker(self):
        """Background thread to check buffer periodically"""
        while self.running:
            try:
                packets = self.check_buffer()
                time.sleep(2)  # Check every 2 seconds
            except Exception as e:
                print(f"Buffer checker error: {e}")

    def run(self):
        """Run the example"""
        print("ESP32 LoRa Buffer Mode Example")
        print("==============================")

        if not self.connect():
            return

        if not self.setup_buffer_mode():
            return

        self.main_loop()

        # Cleanup
        if self.serial:
            self.serial.close()
            print("\n✓ Disconnected")

def main():
    """Main function"""
    import sys

    # Allow command line port specification
    port = sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyUSB0'

    example = LoRaBufferExample(port=port)
    example.run()

if __name__ == "__main__":
    main()