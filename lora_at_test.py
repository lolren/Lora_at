#!/usr/bin/env python3
"""
ESP32 LoRa AT Command Bridge Test Script
Version: 1.0
Cross-platform Python version for testing all AT commands
"""

import serial
import time
import sys
import signal
import threading
from datetime import datetime
from typing import List, Optional

class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    PURPLE = '\033[0;35m'
    CYAN = '\033[0;36m'
    NC = '\033[0m'  # No Color

class LoRaATTester:
    def __init__(self):
        self.serial_port = None
        self.port_name = ""
        self.baud_rate = 115200
        self.timeout = 5
        self.listening = False
        self.received_packets = []
        self.transmitted_packets = []
        self.discovered_devices = []  # List of discovered LoRa devices

    def display_header(self):
        """Display the script header"""
        self.clear_screen()
        print(f"{Colors.CYAN}╔══════════════════════════════════════════════════════════════╗")
        print(f"║          ESP32 LoRa AT Command Bridge Test Script            ║")
        print(f"║                    Python Version 1.0                        ║")
        print(f"╚══════════════════════════════════════════════════════════════╝{Colors.NC}")
        print()

    def clear_screen(self):
        """Clear the terminal screen"""
        import os
        os.system('cls' if os.name == 'nt' else 'clear')

    def list_serial_ports(self):
        """List available serial ports"""
        import serial.tools.list_ports

        ports = serial.tools.list_ports.comports()
        available_ports = []

        print("Available serial ports:")
        for port in ports:
            available_ports.append(port.device)
            description = port.description if port.description else "No description"
            print(f"  {port.device} - {description}")

        return available_ports

    def discover_lora_devices(self):
        """Discover LoRa AT Command Bridge devices on all serial ports"""
        print(f"{Colors.BLUE}Discovering LoRa AT Command Bridge devices...{Colors.NC}")

        available_ports = self.list_serial_ports()
        discovered = []

        for port in available_ports:
            print(f"{Colors.YELLOW}Testing {port}...{Colors.NC}")

            try:
                # Try to connect to this port
                test_serial = serial.Serial(
                    port=port,
                    baudrate=self.baud_rate,
                    timeout=2,
                    write_timeout=2
                )

                # Clear buffers
                test_serial.reset_input_buffer()
                test_serial.reset_output_buffer()

                # Send AT command
                test_serial.write(b"AT\r\n")
                test_serial.flush()

                # Wait for response
                time.sleep(0.5)

                # Read response
                response = ""
                start_time = time.time()
                test_serial.timeout = 0.1

                while time.time() - start_time < 2:
                    if test_serial.in_waiting > 0:
                        line = test_serial.readline().decode().strip()
                        if line:
                            response += line + "\n"
                            if "OK" in line:
                                break
                    time.sleep(0.05)

                # Check if this is a LoRa AT device
                if "OK" in response:
                    # Try to get device info
                    test_serial.write(b"AT+INFO\r\n")
                    time.sleep(1)

                    info_response = ""
                    start_time = time.time()

                    while time.time() - start_time < 2:
                        if test_serial.in_waiting > 0:
                            line = test_serial.readline().decode().strip()
                            if line:
                                info_response += line + "\n"
                                if "OK" in line:
                                    break
                        time.sleep(0.05)

                    # Parse device info
                    device_id = "Unknown"
                    unique_id = "Unknown"

                    for line in info_response.split('\n'):
                        if "+INFO=Device ID:" in line:
                            device_id = line.split(": ")[1]
                        elif "+INFO=Unique ID:" in line:
                            unique_id = line.split(": ")[1]

                    device_info = {
                        'port': port,
                        'device_id': device_id,
                        'unique_id': unique_id,
                        'description': self.get_port_description(port)
                    }

                    discovered.append(device_info)
                    print(f"{Colors.GREEN}✓ Found LoRa device on {port}{Colors.NC}")
                    print(f"  Device ID: {device_id}")
                    print(f"  Unique ID: {unique_id}")
                    print()

                test_serial.close()

            except Exception as e:
                print(f"{Colors.RED}Error testing {port}: {e}{Colors.NC}")
                continue

        self.discovered_devices = discovered
        return discovered

    def get_port_description(self, port):
        """Get description for a serial port"""
        try:
            import serial.tools.list_ports
            ports = serial.tools.list_ports.comports()
            for p in ports:
                if p.device == port:
                    return p.description if p.description else "No description"
        except:
            pass
        return "Unknown device"

    def select_port_from_discovered(self):
        """Show discovered devices and let user select"""
        if not self.discovered_devices:
            print(f"{Colors.YELLOW}No LoRa devices discovered. Running discovery...{Colors.NC}")
            self.discover_lora_devices()

        if not self.discovered_devices:
            print(f"{Colors.RED}No LoRa AT Command Bridge devices found!{Colors.NC}")
            print("Please ensure:")
            print("1. Device is connected via USB")
            print("2. AT Command Bridge sketch is uploaded")
            print("3. Device is powered on")
            return False

        print(f"{Colors.GREEN}Discovered LoRa AT Command Bridge devices:{Colors.NC}")
        print()

        for i, device in enumerate(self.discovered_devices, 1):
            print(f"{i}. Port: {device['port']}")
            print(f"   Device ID: {device['device_id']}")
            print(f"   Unique ID: {device['unique_id']}")
            print(f"   Description: {device['description']}")
            print()

        while True:
            try:
                choice = input(f"Select device (1-{len(self.discovered_devices)}) or press Enter for first: ").strip()

                if not choice:
                    selected = 0
                else:
                    selected = int(choice) - 1

                if 0 <= selected < len(self.discovered_devices):
                    self.port_name = self.discovered_devices[selected]['port']
                    print(f"{Colors.GREEN}Selected: {self.discovered_devices[selected]['device_id']} on {self.port_name}{Colors.NC}")
                    return True
                else:
                    print(f"{Colors.RED}Invalid selection. Please try again.{Colors.NC}")

            except ValueError:
                print(f"{Colors.RED}Invalid input. Please enter a number.{Colors.NC}")
            except KeyboardInterrupt:
                return False

    def connect_serial(self):
        """Connect to serial port"""
        try:
            self.serial_port = serial.Serial(
                port=self.port_name,
                baudrate=self.baud_rate,
                timeout=self.timeout,
                write_timeout=self.timeout
            )

            # Wait for connection to stabilize
            time.sleep(2)

            # Clear any existing data
            self.serial_port.reset_input_buffer()
            self.serial_port.reset_output_buffer()

            print(f"{Colors.GREEN}✓ Connected to {self.port_name} at {self.baud_rate} baud{Colors.NC}")
            return True

        except serial.SerialException as e:
            print(f"{Colors.RED}Error connecting to {self.port_name}: {e}{Colors.NC}")
            return False

    def disconnect_serial(self):
        """Disconnect from serial port"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            print(f"{Colors.YELLOW}Disconnected from serial port{Colors.NC}")

    def send_command(self, command: str, expect_ok: bool = True) -> bool:
        """Send AT command to device"""
        try:
            if not self.serial_port or not self.serial_port.is_open:
                print(f"{Colors.RED}Serial port not connected{Colors.NC}")
                return False

            # Clear any pending data first
            self.serial_port.reset_input_buffer()
            time.sleep(0.1)

            # Send command with CRLF
            full_command = f"{command}\r\n"
            self.serial_port.write(full_command.encode())
            self.serial_port.flush()

            print(f"{Colors.YELLOW}Sending: {command}{Colors.NC}")

            if expect_ok:
                # Wait a moment for response
                time.sleep(0.3)
                return True

            return True

        except Exception as e:
            print(f"{Colors.RED}Error sending command: {e}{Colors.NC}")
            return False

    def read_response(self, timeout: float = 3.0) -> List[str]:
        """Read response from serial port"""
        responses = []

        try:
            if not self.serial_port or not self.serial_port.is_open:
                return responses

            start_time = time.time()
            self.serial_port.timeout = 0.1  # Non-blocking read with short timeout

            while time.time() - start_time < timeout:
                if self.serial_port.in_waiting > 0:
                    # Read available data
                    line = self.serial_port.readline().decode('ascii', errors='ignore').strip()
                    if line:
                        responses.append(line)
                        print(f"{Colors.CYAN}← {line}{Colors.NC}")

                        # Stop reading if we got "OK"
                        if line == "OK":
                            break
                else:
                    time.sleep(0.05)

        except Exception as e:
            print(f"{Colors.RED}Error reading response: {e}{Colors.NC}")

        return responses

    def send_and_read(self, command: str, timeout: float = 3.0) -> List[str]:
        """Send command and read response in one call"""
        if self.send_command(command):
            return self.read_response(timeout)
        return []

    def test_basic_connectivity(self):
        """Test basic AT commands"""
        self.display_header()
        print(f"{Colors.PURPLE}=== BASIC CONNECTIVITY TEST ==={Colors.NC}")
        print()

        # Test AT command
        print("1. Testing AT command...")
        self.send_and_read("AT", 3)

        print()
        print("2. Testing version command...")
        self.send_and_read("AT+VERSION", 3)

        print()
        print("3. Testing help command...")
        self.send_and_read("AT+HELP", 5)

        print()
        print("4. Testing system test...")
        self.send_and_read("AT+TEST", 3)

        print()
        print(f"{Colors.GREEN}✓ Basic connectivity test completed{Colors.NC}")
        input("Press Enter to continue...")

    def test_device_configuration(self):
        """Test device configuration commands"""
        self.display_header()
        print(f"{Colors.PURPLE}=== DEVICE CONFIGURATION TEST ==={Colors.NC}")
        print()

        commands = [
            ("AT+DEVID=TestDevice01", "Setting device ID"),
            ("AT+DEVID?", "Reading device ID"),
            ("AT+BAUD=115200", "Testing baud rate"),
            ("AT+BAUD?", "Getting baud rate"),
            ("AT+ASAVE=1", "Setting auto-save mode"),
            ("AT+ASAVE?", "Getting auto-save status")
        ]

        for cmd, desc in commands:
            print(f"{desc}...")
            if self.send_command(cmd):
                self.read_response(3)
            print()

        print(f"{Colors.GREEN}✓ Device configuration test completed{Colors.NC}")
        input("Press Enter to continue...")

    def test_lora_configuration(self):
        """Test LoRa configuration commands"""
        self.display_header()
        print(f"{Colors.PURPLE}=== LORA CONFIGURATION TEST ==={Colors.NC}")
        print()

        commands = [
            ("AT+FREQ=868.3", "Setting frequency (EU868)"),
            ("AT+FREQ?", "Getting frequency"),
            ("AT+BW=125", "Setting bandwidth"),
            ("AT+BW?", "Getting bandwidth"),
            ("AT+SF=10", "Setting spreading factor"),
            ("AT+SF?", "Getting spreading factor"),
            ("AT+CR=7", "Setting coding rate"),
            ("AT+CR?", "Getting coding rate"),
            ("AT+PWR=22", "Setting TX power"),
            ("AT+PWR?", "Getting TX power"),
            ("AT+PL=12", "Setting preamble length"),
            ("AT+PL?", "Getting preamble length"),
            ("AT+SYNC=0x12", "Setting sync word"),
            ("AT+SYNC?", "Getting sync word"),
            ("AT+CRC=1", "Setting CRC mode"),
            ("AT+CRC?", "Getting CRC status"),
            ("AT+HDR=1", "Setting header mode"),
            ("AT+HDR?", "Getting header mode")
        ]

        for i, (cmd, desc) in enumerate(commands, 1):
            print(f"{i}. {desc}...")
            if self.send_command(cmd):
                self.read_response(3)
            print()

        print(f"{Colors.GREEN}✓ LoRa configuration test completed{Colors.NC}")
        input("Press Enter to continue...")

    def test_data_transmission(self):
        """Test data transmission commands"""
        self.display_header()
        print(f"{Colors.PURPLE}=== DATA TRANSMISSION TEST ==={Colors.NC}")
        print()

        test_messages = [
            "Hello from Python Test",
            "123456789",
            "Test123!@#",
            "This is a longer test packet to test the maximum length capability",
            "",  # Empty (should fail)
            "Special: $%^&*(){}[]"
        ]

        for i, message in enumerate(test_messages, 1):
            print(f"{i}. Sending: '{message}'...")
            if self.send_command(f"AT+SEND={message}"):
                self.read_response(5)
            print()

        print(f"{Colors.GREEN}✓ Data transmission test completed{Colors.NC}")
        input("Press Enter to continue...")

    def test_monitoring_commands(self):
        """Test monitoring commands"""
        self.display_header()
        print(f"{Colors.PURPLE}=== MONITORING COMMANDS TEST ==={Colors.NC}")
        print()

        commands = [
            ("AT+STATUS", "Getting current status", 5),
            ("AT+CONFIG", "Getting full configuration", 8),
            ("AT+RSSI?", "Getting RSSI", 3),
            ("AT+PKTCNT?", "Getting packet count", 3),
            ("AT+PKTCLEAR", "Clearing packet count", 3),
            ("AT+PKTCNT?", "Checking packet count after clear", 3)
        ]

        for cmd, desc, timeout in commands:
            print(f"{desc}...")
            if self.send_command(cmd):
                self.read_response(timeout)
            print()

        print(f"{Colors.GREEN}✓ Monitoring commands test completed{Colors.NC}")
        input("Press Enter to continue...")

    def test_storage_management(self):
        """Test storage management commands"""
        self.display_header()
        print(f"{Colors.PURPLE}=== STORAGE MANAGEMENT TEST ==={Colors.NC}")
        print()

        print("1. Saving current configuration...")
        if self.send_command("AT+SAVE"):
            self.read_response(3)

        print()
        print("2. Modifying frequency...")
        if self.send_command("AT+FREQ=433.0"):
            self.read_response(3)

        print()
        print("3. Loading saved configuration...")
        if self.send_command("AT+LOAD"):
            self.read_response(3)

        print()
        print("4. Checking if frequency was restored...")
        if self.send_command("AT+FREQ?"):
            self.read_response(3)

        print()
        print("5. Testing factory reset...")
        if self.send_command("AT+FACTORY"):
            self.read_response(5)

        print()
        print("6. Checking factory defaults...")
        if self.send_command("AT+CONFIG"):
            self.read_response(8)

        print()
        print(f"{Colors.YELLOW}⚠ Note: Device has been reset to factory defaults{Colors.NC}")
        print(f"{Colors.GREEN}✓ Storage management test completed{Colors.NC}")
        input("Press Enter to continue...")

    def start_listening_mode(self):
        """Start listening mode for receiving packets"""
        self.display_header()
        print(f"{Colors.PURPLE}=== LISTENING MODE ==={Colors.NC}")
        print()

        print("Starting listening mode...")
        if self.send_command("AT+LISTEN"):
            self.read_response(3)

        print()
        print(f"{Colors.GREEN}✓ Listening mode activated{Colors.NC}")
        print(f"{Colors.YELLOW}The device is now listening for incoming packets...{Colors.NC}")
        print("Press Ctrl+C to stop listening")
        print()

        self.listening = True
        self.serial_port.timeout = 1  # Set timeout for reading

        try:
            while self.listening:
                if self.serial_port.in_waiting > 0:
                    line = self.serial_port.readline().decode().strip()
                    if line:
                        if "+RCV=" in line:
                            print(f"{Colors.GREEN}📡 PACKET RECEIVED: {line}{Colors.NC}")
                            self.received_packets.append(line)
                        else:
                            print(f"{Colors.CYAN}← {line}{Colors.NC}")
                else:
                    time.sleep(0.1)

        except KeyboardInterrupt:
            self.stop_listening_mode()

    def stop_listening_mode(self):
        """Stop listening mode"""
        self.listening = False
        print()
        print(f"{Colors.YELLOW}Stopping listening mode...{Colors.NC}")
        if self.send_command("AT+LISTEN=0"):
            self.read_response(3)
        print(f"{Colors.GREEN}✓ Listening mode stopped{Colors.NC}")

    def interactive_send(self):
        """Interactive send test"""
        self.display_header()
        print(f"{Colors.PURPLE}=== INTERACTIVE SEND TEST ==={Colors.NC}")
        print()

        while True:
            print()
            print(f"{Colors.YELLOW}Enter message to send (or 'quit' to exit):{Colors.NC}")
            message = input("> ")

            if message.lower() == 'quit':
                break

            if message:
                if self.send_command(f"AT+SEND={message}"):
                    self.read_response(5)
                    self.transmitted_packets.append(message)
                    print(f"{Colors.GREEN}✓ Message sent: {message}{Colors.NC}")

    def show_received_packets(self):
        """Display received packets"""
        self.display_header()
        print(f"{Colors.PURPLE}=== RECEIVED PACKETS ==={Colors.NC}")
        print()

        if not self.received_packets:
            print(f"{Colors.YELLOW}No packets received yet.{Colors.NC}")
        else:
            print(f"{Colors.GREEN}Total packets received: {len(self.received_packets)}{Colors.NC}")
            print()
            for i, packet in enumerate(self.received_packets, 1):
                print(f"{Colors.CYAN}{i}. {packet}{Colors.NC}")

        print()
        input("Press Enter to continue...")

    def show_transmitted_packets(self):
        """Display transmitted packets"""
        self.display_header()
        print(f"{Colors.PURPLE}=== TRANSMITTED PACKETS ==={Colors.NC}")
        print()

        if not self.transmitted_packets:
            print(f"{Colors.YELLOW}No packets transmitted yet.{Colors.NC}")
        else:
            print(f"{Colors.GREEN}Total packets transmitted: {len(self.transmitted_packets)}{Colors.NC}")
            print()
            for i, packet in enumerate(self.transmitted_packets, 1):
                print(f"{Colors.CYAN}{i}. {packet}{Colors.NC}")

        print()
        input("Press Enter to continue...")

    def run_all_tests(self):
        """Run all test functions"""
        self.display_header()
        print(f"{Colors.PURPLE}=== RUNNING ALL TESTS ==={Colors.NC}")
        print()
        print(f"{Colors.YELLOW}This will test all AT commands systematically.{Colors.NC}")
        print(f"{Colors.YELLOW}Note: This will reset device to factory defaults at the end.{Colors.NC}")
        print()
        input("Press Enter to start all tests or Ctrl+C to cancel...")

        self.test_basic_connectivity()
        self.test_device_configuration()
        self.test_lora_configuration()
        self.test_data_transmission()
        self.test_monitoring_commands()
        self.test_storage_management()

        self.display_header()
        print(f"{Colors.GREEN}╔══════════════════════════════════════════════════════════════╗")
        print(f"║                    ALL TESTS COMPLETED                        ║")
        print(f"╚══════════════════════════════════════════════════════════════╝{Colors.NC}")
        print()
        input("Press Enter to return to main menu...")

    def discover_and_connect(self):
        """Discover devices and auto-connect to the first one"""
        print(f"{Colors.BLUE}Discovering and connecting to LoRa device...{Colors.NC}")

        if not self.discover_lora_devices():
            return False

        if self.discovered_devices:
            # Auto-select first device
            device = self.discovered_devices[0]
            self.port_name = device['port']
            print(f"{Colors.GREEN}Auto-connecting to: {device['device_id']} on {self.port_name}{Colors.NC}")
            return self.connect_serial()

        return False

    def quick_test_device(self):
        """Quick test of basic functionality"""
        self.display_header()
        print(f"{Colors.PURPLE}=== QUICK DEVICE TEST ==={Colors.NC}")
        print()

        print("1. Testing basic AT command...")
        if self.send_command("AT"):
            self.read_response(3)

        print()
        print("2. Getting device information...")
        if self.send_command("AT+INFO"):
            self.read_response(5)

        print()
        print("3. Testing message transmission...")
        if self.send_command("AT+SEND=Quick Test"):
            self.read_response(3)

        print()
        print(f"{Colors.GREEN}✓ Quick test completed{Colors.NC}")

    def test_message_storage(self):
        """Test message storage, user ID, and buffer mode functionality"""
        self.display_header()
        print(f"{Colors.PURPLE}=== MESSAGE STORAGE, USER ID & BUFFER MODE TEST ==={Colors.NC}")
        print()

        commands = [
            ("AT+USERID=TestUser123", "Setting user ID"),
            ("AT+USERID?", "Getting user ID"),
            ("AT+MSGS", "Getting message storage status"),
            ("AT+MSGSTORE=1", "Enabling message storage"),
            ("AT+MSGSTORE?", "Checking storage status"),
            ("AT+MSGCLEAR", "Clearing message storage"),
            ("AT+MSGS", "Checking cleared status")
        ]

        for cmd, desc in commands:
            print(f"{desc}...")
            if self.send_command(cmd):
                self.read_response(3)
            print()

        # Test Buffer Mode
        print(f"{Colors.YELLOW}=== Testing Buffer Mode ==={Colors.NC}")

        buffer_commands = [
            ("AT+BUFFER_RECEIVE=1", "Enabling buffer receive mode"),
            ("AT+BUFFER_RECEIVE?", "Checking buffer status"),
            ("AT+BUFFER_COUNT?", "Getting buffer count"),
            ("AT+BUFFER_AUTOCLEAR=1", "Enabling auto-clear"),
            ("AT+BUFFER_AUTOCLEAR?", "Checking auto-clear status"),
            ("AT+BUFFER_CLEAR", "Clearing buffer")
        ]

        for cmd, desc in buffer_commands:
            print(f"{desc}...")
            if self.send_command(cmd):
                self.read_response(3)
            print()

        # Test buffer mode by listening for packets
        print("Testing buffer mode (send a packet if you have another device)...")
        print("Waiting 10 seconds for incoming packets to test buffering...")

        # Listen for packets briefly
        if self.send_command("AT+LISTEN"):
            time.sleep(10)
            self.send_command("AT+LISTEN=0")
            time.sleep(1)

        # Check if any packets were buffered
        print()
        print("Checking buffer status...")
        if self.send_command("AT+BUFFER_COUNT?"):
            self.read_response(3)

        print()
        print("Trying to read from buffer...")
        if self.send_command("AT+READ_BUFFER"):
            self.read_response(3)

        print()
        print(f"{Colors.GREEN}✓ Message storage and buffer mode test completed{Colors.NC}")
        input("Press Enter to continue...")

    def configure_serial(self):
        """Configure serial port settings"""
        self.display_header()
        print(f"{Colors.PURPLE}=== SERIAL PORT CONFIGURATION ==={Colors.NC}")
        print()

        print("Current configuration:")
        print(f"  Serial Port: {self.port_name}")
        print(f"  Baud Rate: {self.baud_rate}")
        print()

        # List available ports
        available_ports = self.list_serial_ports()
        print()

        # Get new port
        new_port = input(f"Enter serial port (current: {self.port_name}): ").strip()
        if new_port:
            self.port_name = new_port

        # Get new baud rate
        print("Available baud rates: 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600")
        new_baud = input(f"Enter baud rate (current: {self.baud_rate}): ").strip()
        if new_baud:
            try:
                self.baud_rate = int(new_baud)
            except ValueError:
                print(f"{Colors.RED}Invalid baud rate, keeping current value{Colors.NC}")

        print()
        print(f"{Colors.GREEN}✓ Configuration updated{Colors.NC}")
        print(f"  Serial Port: {self.port_name}")
        print(f"  Baud Rate: {self.baud_rate}")
        print()

        # Reconnect with new settings
        self.disconnect_serial()
        if self.connect_serial():
            input("Press Enter to continue...")
        else:
            input("Failed to connect. Press Enter to continue...")

    def show_main_menu(self):
        """Display main menu"""
        while True:
            self.display_header()
            print(f"{Colors.BLUE}=== MAIN MENU ==={Colors.NC}")
            if self.port_name:
                print(f"Current Port: {self.port_name}")
            print()
            print("1. Discover LoRa Devices")
            print("2. Auto-connect and Test Device")
            print("3. Run All Tests (Complete Test Suite)")
            print("4. Test Basic Connectivity")
            print("5. Test Device Configuration")
            print("6. Test LoRa Configuration")
            print("7. Test Data Transmission")
            print("8. Test Monitoring Commands")
            print("9. Test Storage Management")
            print("10. Test Message Storage & User ID")
            print("11. Start Listening Mode")
            print("12. Interactive Send Test")
            print("13. Show Received Packets")
            print("14. Show Transmitted Packets")
            print("15. Configure Serial Port")
            print("16. Exit")
            print()

            try:
                choice = input("Select an option (1-16): ").strip()

                if choice == "1":
                    self.discover_lora_devices()
                    if self.discovered_devices:
                        self.select_port_from_discovered()
                    input("Press Enter to continue...")
                elif choice == "2":
                    if self.discover_and_connect():
                        self.quick_test_device()
                    input("Press Enter to continue...")
                elif choice == "3":
                    if self.connect_serial():
                        self.run_all_tests()
                elif choice == "4":
                    if self.connect_serial():
                        self.test_basic_connectivity()
                elif choice == "5":
                    if self.connect_serial():
                        self.test_device_configuration()
                elif choice == "6":
                    if self.connect_serial():
                        self.test_lora_configuration()
                elif choice == "7":
                    if self.connect_serial():
                        self.test_data_transmission()
                elif choice == "8":
                    if self.connect_serial():
                        self.test_monitoring_commands()
                elif choice == "9":
                    if self.connect_serial():
                        self.test_storage_management()
                elif choice == "10":
                    if self.connect_serial():
                        self.test_message_storage()
                elif choice == "11":
                    if self.connect_serial():
                        self.start_listening_mode()
                elif choice == "12":
                    if self.connect_serial():
                        self.interactive_send()
                elif choice == "13":
                    self.show_received_packets()
                elif choice == "14":
                    self.show_transmitted_packets()
                elif choice == "15":
                    self.configure_serial()
                elif choice == "16":
                    print(f"{Colors.GREEN}Goodbye!{Colors.NC}")
                    break
                else:
                    print(f"{Colors.RED}Invalid option. Please try again.{Colors.NC}")
                    time.sleep(2)

            except KeyboardInterrupt:
                print(f"\n{Colors.YELLOW}Use Ctrl+C in listening mode to stop it{Colors.NC}")
                time.sleep(2)
            except Exception as e:
                print(f"{Colors.RED}Error: {e}{Colors.NC}")
                time.sleep(2)

    def signal_handler(self, signum, frame):
        """Handle Ctrl+C signal"""
        if self.listening:
            self.stop_listening_mode()
        else:
            self.disconnect_serial()
            print(f"\n{Colors.GREEN}Goodbye!{Colors.NC}")
            sys.exit(0)

def main():
    """Main function"""
    print(f"{Colors.CYAN}ESP32 LoRa AT Command Bridge Test Script{Colors.NC}")
    print(f"{Colors.CYAN}Python Version 1.0{Colors.NC}")
    print()

    # Check for required packages
    try:
        import serial.tools.list_ports
    except ImportError:
        print(f"{Colors.RED}Error: pyserial package is required.{Colors.NC}")
        print("Install it with: pip install pyserial")
        return

    # Create tester instance
    tester = LoRaATTester()

    # Set up signal handler
    signal.signal(signal.SIGINT, tester.signal_handler)

    # Start the application
    tester.show_main_menu()

if __name__ == "__main__":
    main()