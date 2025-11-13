#!/usr/bin/env python3
"""
Interactive AT Command Test Script

This script maintains an open serial connection and allows
continuous command input/output in real-time.
"""

import serial
import serial.tools.list_ports
import time
import threading
import sys
from datetime import datetime

class InteractiveLoRaTester:
    def __init__(self, port=None, baud_rate=115200):
        self.port = port
        self.baud_rate = baud_rate
        self.serial = None
        self.running = False
        self.response_buffer = []
        self.lock = threading.Lock()

    def list_ports(self):
        """List available serial ports"""
        ports = serial.tools.list_ports.comports()
        if not ports:
            print("No serial ports found")
            return []

        print("Available serial ports:")
        for i, port in enumerate(ports):
            print(f"  {i+1}. {port.device} - {port.description if port.description else 'No description'}")

        return [port.device for port in ports]

    def connect(self):
        """Connect to serial port with multiple attempts"""
        if not self.port:
            ports = self.list_ports()
            if not ports:
                return False

            try:
                choice = input(f"Select port (1-{len(ports)}) or press Enter for first: ").strip()
                if choice:
                    index = int(choice) - 1
                    if 0 <= index < len(ports):
                        self.port = ports[index]
                    else:
                        print("Invalid selection")
                        return False
                else:
                    self.port = ports[0]
            except (ValueError, KeyboardInterrupt):
                print("Invalid input")
                return False

        print(f"Connecting to {self.port} at {self.baud_rate} baud...")

        # Try different configurations
        configs = [
            {'baudrate': self.baud_rate, 'timeout': 2, 'write_timeout': 2},
            {'baudrate': self.baud_rate, 'timeout': 3, 'dsrdtr': False},
            {'baudrate': self.baud_rate, 'timeout': 1, 'rtscts': False},
        ]

        for i, config in enumerate(configs):
            try:
                print(f"  Attempt {i+1}: {config}")
                self.serial = serial.Serial(self.port, **config)
                time.sleep(2)  # Wait for ESP32

                # Test connection
                if self.test_connection():
                    print(f"✓ Connected successfully")
                    return True

            except Exception as e:
                print(f"  ✗ Failed: {e}")
                if self.serial:
                    self.serial.close()
                    self.serial = None
                continue

        print("✗ Failed to connect with any configuration")
        return False

    def test_connection(self):
        """Test basic AT connection"""
        try:
            # Clear buffers
            self.serial.reset_input_buffer()
            time.sleep(0.1)

            # Send AT command
            self.serial.write(b'AT\r\n')
            self.serial.flush()

            # Wait for response
            time.sleep(1)

            if self.serial.in_waiting > 0:
                response = self.serial.read(self.serial.in_waiting).decode('ascii', errors='ignore')
                return "OK" in response

        except Exception:
            pass

        return False

    def send_command(self, command):
        """Send AT command and return response"""
        if not self.serial or not self.serial.is_open:
            return "ERROR: Not connected"

        try:
            # Clear input buffer first
            self.serial.reset_input_buffer()
            time.sleep(0.1)

            # Send command with CRLF
            full_command = f"{command}\r\n"
            self.serial.write(full_command.encode())
            self.serial.flush()

            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] ← Sending: {command}")

            # Read response with timeout
            response = ""
            start_time = time.time()
            self.serial.timeout = 0.1

            while time.time() - start_time < 3:
                if self.serial.in_waiting > 0:
                    line = self.serial.readline().decode('ascii', errors='ignore').strip()
                    if line:
                        response += line + "\n"
                        with self.lock:
                            self.response_buffer.append(f"[{timestamp}] → {line}")

                        # Stop reading if we got "OK" or "ERROR"
                        if line == "OK" or line.startswith("+ERROR"):
                            break
                else:
                    time.sleep(0.05)

            return response.strip()

        except Exception as e:
            timestamp = datetime.now().strftime("%H:%M:%S")
            error_msg = f"[{timestamp}] ✗ Error: {e}"
            with self.lock:
                self.response_buffer.append(error_msg)
            return f"ERROR: {e}"

    def monitor_input(self):
        """Monitor keyboard input for commands"""
        print("Interactive LoRa AT Command Tester")
        print("=" * 50)
        print("Type AT commands (or 'help', 'quit', 'clear'):")
        print("Use Tab for command completion")
        print("=" * 50)

        command_history = []
        history_index = -1

        while self.running:
            try:
                user_input = input("LoRa> ").strip()

                if not user_input:
                    continue

                if user_input.lower() == 'quit':
                    self.running = False
                    break

                elif user_input.lower() == 'help':
                    self.show_help()

                elif user_input.lower() == 'clear':
                    with self.lock:
                        self.response_buffer.clear()
                    print("Output cleared")

                elif user_input.lower() == 'status':
                    self.show_status()

                elif user_input.lower() == 'test':
                    self.run_quick_test()

                elif user_input.lower() == 'monitor':
                    self.start_monitor_mode()

                elif user_input.upper().startswith('AT'):
                    # Send AT command
                    response = self.send_command(user_input)
                    if response and not response.startswith("ERROR"):
                        # Response is already in buffer
                        pass

                else:
                    print(f"Unknown command: {user_input}")

            except KeyboardInterrupt:
                print("\nUse 'quit' to exit")
                continue
            except EOFError:
                print("\nEOF received")
                self.running = False
                break

    def show_help(self):
        """Show help information"""
        help_text = """
Available Commands:
  help                 - Show this help
  quit                 - Exit the program
  clear                - Clear output buffer
  status               - Show connection status
  test                 - Run quick connectivity test
  monitor              - Start monitoring mode

  AT Commands:
  AT                   - Basic connectivity test
  AT+VERSION           - Show version information
  AT+INFO               - Show device information
  AT+FREQ=868.3         - Set frequency
  AT+SF=10              - Set spreading factor
  AT+BW=125             - Set bandwidth
  AT+SEND=message       - Send message
  AT+LISTEN             - Start listening mode
  AT+LISTEN=0           - Stop listening mode
  AT+BUFFER_RECEIVE=1   - Enable buffer mode
  AT+READ_BUFFER        - Read buffered messages
  AT+WIFI_SSID=name     - Set WiFi SSID
  AT+WIFI_CONNECT       - Connect to WiFi
  AT+TELNET_START       - Start telnet server

  Example:
    AT+SEND=Hello World  # Send LoRa packet
    AT+LISTEN            # Start listening for packets
"""
        print(help_text)

    def show_status(self):
        """Show current status"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        status = f"[{timestamp}] Status: "

        if self.serial and self.serial.is_open:
            status += f"Connected to {self.port} at {self.baud_rate} baud"
        else:
            status += "Disconnected"

        print(status)
        with self.lock:
            if self.response_buffer:
                print(f"Buffer has {len(self.response_buffer)} messages")

    def run_quick_test(self):
        """Run a quick connectivity test"""
        print("\n" + "=" * 40)
        print("QUICK CONNECTIVITY TEST")
        print("=" * 40)

        tests = [
            ("AT", "Basic connectivity"),
            ("AT+VERSION", "Version information"),
            ("AT+INFO", "Device information"),
            ("AT+FREQ=868.3", "Set frequency"),
            ("AT+SEND=QuickTest", "Send test packet"),
        ]

        for cmd, desc in tests:
            print(f"\nTesting: {desc}")
            response = self.send_command(cmd)
            if "OK" in response:
                print(f"✓ {desc} - SUCCESS")
            else:
                print(f"✗ {desc} - FAILED")
                print(f"  Response: {response}")

        print("\n" + "=" * 40)
        print("Test completed")

    def start_monitor_mode(self):
        """Start monitoring mode"""
        print("\n" + "=" * 40)
        print("MONITOR MODE - Press Ctrl+C to stop")
        print("=" * 40)
        print("Device is listening for incoming packets...")
        print("Any received packets will be displayed below.")
        print("=" * 40)

        # Enable listening mode
        response = self.send_command("AT+LISTEN")
        if "OK" not in response:
            print(f"✗ Failed to start listening: {response}")
            return

        monitor_thread = threading.Thread(target=self.monitor_packets, daemon=True)
        monitor_thread.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nStopping monitor mode...")
            self.send_command("AT+LISTEN=0")
            print("✓ Listening mode stopped")

    def monitor_packets(self):
        """Monitor for incoming packets"""
        while True:
            try:
                # Check for any buffered messages
                response = self.send_command("AT+BUFFER_COUNT?")
                if "+BUFFER_COUNT=" in response:
                    for line in response.split('\n'):
                        if line.startswith('+BUFFER_COUNT='):
                            count = int(line.split('=')[1])
                            if count > 0:
                                timestamp = datetime.now().strftime("%H:%M:%S")
                                print(f"[{timestamp}] 📡 {count} packets in buffer")

                                # Read buffered packets
                                for _ in range(min(count, 5)):  # Limit to 5 at a time
                                    msg_response = self.send_command("AT+READ_BUFFER")
                                    if "+READ_BUFFER=" in msg_response:
                                        for msg_line in msg_response.split('\n'):
                                            if msg_line.startswith('+READ_BUFFER='):
                                                parts = msg_line.split(',')
                                                if len(parts) >= 4:
                                                    content = parts[1]
                                                    rssi = parts[2].split(':')[1]
                                                    timestamp = datetime.now().strftime("%H:%M:%S")
                                                    print(f"[{timestamp}] 📥 {content} (RSSI: {rssi})")
                                break
                time.sleep(2)  # Check every 2 seconds

            except Exception as e:
                print(f"Monitor error: {e}")
                time.sleep(5)

    def display_output(self):
        """Display output from background buffer"""
        with self.lock:
            while self.response_buffer:
                line = self.response_buffer.pop(0)
                print(line)

    def run(self):
        """Main application loop"""
        if not self.connect():
            print("Failed to connect to serial port")
            return

        print("\n✓ Connection established!")
        print("Ready to send AT commands. Type 'help' for available commands.\n")

        # Start output display thread
        output_thread = threading.Thread(target=self.display_output, daemon=True)
        output_thread.start()

        # Start input monitoring
        self.running = True
        self.monitor_input()

        # Cleanup
        if self.serial:
            self.serial.close()
            print("✓ Serial connection closed")

def main():
    """Main function"""
    port = None
    if len(sys.argv) > 1:
        port = sys.argv[1]

    tester = InteractiveLoRaTester(port)
    tester.run()

if __name__ == "__main__":
    main()