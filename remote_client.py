#!/usr/bin/env python3
"""
Remote LoRa Controller via WiFi/Telnet

This script allows you to control your ESP32 LoRa device over WiFi
using telnet protocol. Perfect for remote management and testing.
"""

import telnetlib
import time
import socket
import sys
import threading
from datetime import datetime

class RemoteLoRaController:
    def __init__(self, host, port=23):
        self.host = host
        self.port = port
        self.tn = None
        self.connected = False
        self.monitoring = False

    def connect(self):
        """Connect to ESP32 via telnet"""
        try:
            print(f"Connecting to {self.host}:{self.port}...")
            self.tn = telnetlib.Telnet(self.host, self.port, timeout=10)

            # Wait for welcome message
            time.sleep(2)

            # Read initial response
            response = self.tn.read_some().decode('ascii', errors='ignore')
            if "LoRa AT Command Bridge" in response:
                self.connected = True
                print(f"✓ Connected to {self.host}")
                return True
            else:
                print("✗ Invalid response from device")
                return False

        except Exception as e:
            print(f"✗ Connection failed: {e}")
            return False

    def disconnect(self):
        """Disconnect from ESP32"""
        if self.tn:
            self.tn.close()
            self.connected = False
            print("✓ Disconnected")

    def send_command(self, command, timeout=3):
        """Send AT command and return response"""
        if not self.connected:
            return "Not connected"

        try:
            # Clear any pending data
            self.tn.read_very_eager()

            # Send command
            self.tn.write(f"{command}\r\n".encode())

            # Read response
            time.sleep(0.5)
            response = ""
            start_time = time.time()

            while time.time() - start_time < timeout:
                if self.tn.sock_avail():
                    chunk = self.tn.read_some().decode('ascii', errors='ignore')
                    response += chunk
                    if "OK" in chunk or "ERROR" in chunk:
                        break
                else:
                    time.sleep(0.1)

            # Read any remaining data
            remaining = self.tn.read_very_eager().decode('ascii', errors='ignore')
            if remaining:
                response += remaining

            return response.strip()

        except Exception as e:
            return f"Error: {e}"

    def quick_test(self):
        """Quick connectivity test"""
        print("Running quick connectivity test...")

        # Test basic AT command
        response = self.send_command("AT")
        if "OK" in response:
            print("✓ Basic AT command working")
        else:
            print(f"✗ AT command failed: {response}")
            return False

        # Test device info
        response = self.send_command("AT+INFO", 5)
        print("Device Info:")
        for line in response.split('\n'):
            if line.startswith('+INFO='):
                print(f"  {line}")

        return True

    def configure_lora(self, freq=868.3, sf=10, bw=125, cr=7):
        """Configure LoRa parameters"""
        print(f"Configuring LoRa: Freq={freq}MHz, SF={sf}, BW={bw}kHz, CR={cr}")

        commands = [
            f"AT+FREQ={freq}",
            f"AT+SF={sf}",
            f"AT+BW={bw}",
            f"AT+CR={cr}"
        ]

        for cmd in commands:
            response = self.send_command(cmd)
            if "OK" not in response:
                print(f"✗ Failed to execute: {cmd}")
                return False

        print("✓ LoRa configuration complete")
        return True

    def start_listening(self):
        """Start listening mode"""
        print("Starting listening mode...")
        response = self.send_command("AT+LISTEN")
        if "OK" in response:
            print("✓ Listening mode started")
            return True
        else:
            print(f"✗ Failed to start listening: {response}")
            return False

    def stop_listening(self):
        """Stop listening mode"""
        print("Stopping listening mode...")
        response = self.send_command("AT+LISTEN=0")
        if "OK" in response:
            print("✓ Listening mode stopped")
            return True
        else:
            print(f"✗ Failed to stop listening: {response}")
            return False

    def send_packet(self, message):
        """Send LoRa packet"""
        if not message:
            print("✗ Empty message")
            return False

        print(f"Sending: {message}")
        response = self.send_command(f"AT+SEND={message}")

        if "+TX=OK" in response:
            print("✓ Packet sent successfully")
            return True
        else:
            print(f"✗ Send failed: {response}")
            return False

    def check_buffer(self):
        """Check message buffer status"""
        response = self.send_command("AT+BUFFER_COUNT?")
        print("Buffer Status:")
        for line in response.split('\n'):
            if line.startswith('+BUFFER_COUNT'):
                print(f"  {line}")

        return response

    def read_buffer(self):
        """Read from message buffer"""
        response = self.send_command("AT+READ_BUFFER")

        if "+READ_BUFFER=" in response:
            print("Buffer Contents:")
            for line in response.split('\n'):
                if line.startswith('+READ_BUFFER'):
                    print(f"  {line}")
        elif "+READ_BUFFER=EMPTY" in response:
            print("✓ Buffer is empty")
        else:
            print(f"Response: {response}")

        return response

    def get_status(self):
        """Get device status"""
        response = self.send_command("AT+STATUS")
        print("Device Status:")
        for line in response.split('\n'):
            if line.startswith('+STATUS='):
                print(f"  {line}")

        return response

    def monitor_packets(self, duration=60):
        """Monitor for incoming packets"""
        print(f"Monitoring for incoming packets for {duration} seconds...")
        print("Press Ctrl+C to stop monitoring early")

        self.monitoring = True
        start_time = time.time()

        def monitor_thread():
            while self.monitoring and (time.time() - start_time) < duration:
                try:
                    # Check buffer periodically
                    response = self.send_command("AT+BUFFER_COUNT?")
                    if "+BUFFER_COUNT=" in response:
                        count_line = [line for line in response.split('\n') if 'BUFFER_COUNT=' in line][0]
                        count = int(count_line.split('=')[1])

                        if count > 0:
                            timestamp = datetime.now().strftime("%H:%M:%S")
                            print(f"[{timestamp}] 📡 {count} packets in buffer")

                            # Read all buffered packets
                            for _ in range(count):
                                msg_response = self.send_command("AT+READ_BUFFER")
                                if "+READ_BUFFER=" in msg_response:
                                    for line in msg_response.split('\n'):
                                        if line.startswith('+READ_BUFFER='):
                                            parts = line.split(',')
                                            if len(parts) >= 4:
                                                content = parts[1]
                                                rssi = parts[2].split(':')[1]
                                                print(f"[{timestamp}] 📥 {content} (RSSI: {rssi})")

                    time.sleep(5)  # Check every 5 seconds

                except Exception as e:
                    print(f"Monitor error: {e}")
                    time.sleep(5)

        # Start monitoring in background thread
        monitor_thread = threading.Thread(target=monitor_thread, daemon=True)
        monitor_thread.start()

        try:
            while monitor_thread.is_alive() and self.monitoring:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nMonitoring stopped by user")

        self.monitoring = False

    def interactive_mode(self):
        """Interactive command mode"""
        print("\n" + "="*50)
        print("INTERACTIVE MODE")
        print("Type AT commands or special commands:")
        print("  'monitor [seconds]' - Monitor for packets")
        print("  'status' - Get device status")
        print("  'buffer' - Check buffer status")
        print("  'read' - Read buffer")
        print("  'quit' - Exit")
        print("="*50)

        while self.connected:
            try:
                user_input = input("LoRa Remote> ").strip()

                if not user_input:
                    continue

                if user_input.lower() == 'quit':
                    break
                elif user_input.lower() == 'status':
                    self.get_status()
                elif user_input.lower() == 'buffer':
                    self.check_buffer()
                elif user_input.lower() == 'read':
                    self.read_buffer()
                elif user_input.lower().startswith('monitor'):
                    parts = user_input.split()
                    duration = int(parts[1]) if len(parts) > 1 else 60
                    self.monitor_packets(duration)
                elif user_input.upper().startswith('AT'):
                    # Send AT command
                    response = self.send_command(user_input)
                    print(response)
                else:
                    print("Unknown command. Type 'quit' to exit.")

            except KeyboardInterrupt:
                break

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python remote_client.py <ESP32_IP> [port]")
        print("Example: python remote_client.py 192.168.1.100")
        print("Example: python remote_client.py 192.168.1.100 23")
        return

    host = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 23

    print("ESP32 LoRa Remote Controller")
    print("=" * 40)
    print(f"Target: {host}:{port}")

    controller = RemoteLoRaController(host, port)

    try:
        if not controller.connect():
            return

        # Quick test
        if not controller.quick_test():
            return

        # Configure LoRa (default settings)
        if controller.configure_lora():
            print("\nLoRa device ready for remote control!")
            print("\nCommands available:")
            print("  AT+SEND=<message>    - Send LoRa packet")
            print("  AT+LISTEN           - Start listening")
            print("  AT+BUFFER_COUNT?    - Check buffer")
            print("  AT+READ_BUFFER      - Read buffer")
            print("  AT+STATUS           - Get status")
            print("  AT+HELP             - Show all commands")
            print()

            # Interactive mode
            controller.interactive_mode()

    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        controller.disconnect()

if __name__ == "__main__":
    main()