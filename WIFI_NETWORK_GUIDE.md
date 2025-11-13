# WiFi and Network Configuration Guide

## Overview

Your ESP32 LoRa AT Command Bridge now supports WiFi connectivity, allowing you to:
- Configure WiFi settings via AT commands
- Control LoRa remotely over the network
- Use the device as a WiFi-to-Serial bridge
- Access LoRa functionality from any device on your network

## WiFi Configuration Commands

### Basic WiFi Setup
```
AT+WIFI_SSID=YourNetworkName    # Set WiFi SSID
AT+WIFI_PASS=YourPassword        # Set WiFi password
AT+WIFI_MODE=1                  # Set to Station mode (1=STA, 2=AP, 3=STA+AP)
AT+WIFI_CONNECT                 # Connect to WiFi
AT+WIFI_STATUS                  # Check connection status
```

### Static IP Configuration
```
AT+WIFI_STATIC_IP=192.168.1.100  # Set static IP address
AT+WIFI_GATEWAY=192.168.1.1        # Set gateway IP
AT+WIFI_CONNECT                    # Connect with static IP
```

### WiFi Scanning
```
AT+WIFI_SCAN                       # Scan for available networks
```
Response example:
```
+WIFI_SCAN=Scanning...
+WIFI_SCAN_FOUND=3
+WIFI_SCAN_0=Network1,-45
+WIFI_SCAN_1=Network2,-67
+WIFI_SCAN_2=Network3,-23
OK
```

### WiFi Status
```
AT+WIFI_STATUS
```
Response example:
```
+WIFI_STATUS=Connected
+WIFI_IP=192.168.1.100
+WIFI_SSID=YourNetworkName
+WIFI_MODE=1
+WIFI_RSSI=-45
OK
```

## Telnet Server (WiFi-to-Serial Bridge)

### Start Telnet Server
```
AT+TELNET_START                   # Start telnet server on port 23
```
Response example:
```
+TELNET_START=Server started on port 23
+TELNET_IP=192.168.1.100
OK
```

### Connect via Telnet
```bash
# From another computer on the same network:
telnet 192.168.1.100 23

# Or use any telnet client
```

### Stop Telnet Server
```
AT+TELNET_STOP                    # Stop telnet server
```

### Telnet Server Status
```
AT+TELNET_STATUS
```
Response example:
```
+TELNET_STATUS=Running
+TELNET_CLIENTS=1
OK
```

## Practical Usage Examples

### Example 1: Remote LoRa Control via Telnet
```bash
# Connect to ESP32 via telnet
telnet 192.168.1.100 23

# Once connected, you can send any AT command:
AT                                    # Test connection
AT+FREQ=868.3                        # Set frequency
AT+SF=10                             # Set spreading factor
AT+LISTEN                            # Start listening mode
AT+SEND=Hello from remote!           # Send LoRa packet
AT+STATUS                            # Check device status
```

### Example 2: Python Remote Control Script
```python
import telnetlib
import time

class RemoteLoRaController:
    def __init__(self, host, port=23):
        self.host = host
        self.port = port
        self.tn = None

    def connect(self):
        """Connect to ESP32 via telnet"""
        try:
            self.tn = telnetlib.Telnet(self.host, self.port)
            time.sleep(2)  # Wait for connection
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False

    def send_command(self, command):
        """Send AT command and return response"""
        if not self.tn:
            return "Not connected"

        try:
            self.tn.write(f"{command}\r\n".encode())
            time.sleep(1)
            response = self.tn.read_some().decode('ascii')
            return response
        except Exception as e:
            return f"Error: {e}"

    def send_packet(self, data):
        """Send LoRa packet"""
        return self.send_command(f"AT+SEND={data}")

    def check_buffer(self):
        """Check buffered messages"""
        response = self.send_command("AT+BUFFER_COUNT?")
        return response

    def read_buffer(self):
        """Read from buffer"""
        return self.send_command("AT+READ_BUFFER")

# Usage
controller = RemoteLoRaController("192.168.1.100")
if controller.connect():
    print("Connected to remote LoRa device")

    # Configure LoRa
    controller.send_command("AT+FREQ=868.3")
    controller.send_command("AT+SF=10")

    # Send packet
    controller.send_packet("Remote test message")

    # Check for received packets
    packets = controller.check_buffer()
    if "BUFFER_COUNT=" in packets:
        count = int(packets.split("BUFFER_COUNT=")[1].split("\n")[0])
        print(f"Buffer has {count} packets")
        for _ in range(count):
            packet = controller.read_buffer()
            print(f"Received: {packet}")
```

### Example 3: Web Interface (Simple HTML + JavaScript)
```html
<!DOCTYPE html>
<html>
<head>
    <title>Remote LoRa Controller</title>
</head>
<body>
    <h1>Remote LoRa Controller</h1>

    <div>
        <h2>Configuration</h2>
        <label>Frequency (MHz):</label>
        <input type="number" id="frequency" value="868.3" step="0.1">
        <br>
        <label>Spreading Factor:</label>
        <select id="sf">
            <option value="7">7</option>
            <option value="8">8</option>
            <option value="9">9</option>
            <option value="10" selected>10</option>
            <option value="11">11</option>
            <option value="12">12</option>
        </select>
        <br>
        <button onclick="configureLoRa()">Configure LoRa</button>
    </div>

    <div>
        <h2>Send Message</h2>
        <input type="text" id="message" placeholder="Enter message">
        <button onclick="sendMessage()">Send</button>
    </div>

    <div>
        <h2>Buffer Status</h2>
        <button onclick="checkBuffer()">Check Buffer</button>
        <button onclick="readBuffer()">Read Buffer</button>
        <pre id="output"></pre>
    </div>

    <script>
        const esp32IP = "192.168.1.100"; // Change to your ESP32 IP

        async function sendCommand(command) {
            try {
                // Note: This requires a WebSocket server or HTTP endpoint on ESP32
                // For telnet, you'd need a server-side proxy
                console.log("Sending command:", command);
                // Implementation would go here
            } catch (error) {
                console.error("Error:", error);
            }
        }

        function configureLoRa() {
            const freq = document.getElementById('frequency').value;
            const sf = document.getElementById('sf').value;

            sendCommand(`AT+FREQ=${freq}`);
            setTimeout(() => sendCommand(`AT+SF=${sf}`), 1000);
        }

        function sendMessage() {
            const message = document.getElementById('message').value;
            if (message) {
                sendCommand(`AT+SEND=${message}`);
            }
        }

        function checkBuffer() {
            sendCommand("AT+BUFFER_COUNT?");
        }

        function readBuffer() {
            sendCommand("AT+READ_BUFFER");
        }
    </script>
</body>
</html>
```

## Network Architecture

### Option 1: Station Mode (Client)
- ESP32 connects to your existing WiFi network
- Gets IP address via DHCP or static configuration
- Accessible from any device on the same network

### Option 2: Access Point Mode (Hotspot)
- ESP32 creates its own WiFi network
- Other devices connect directly to ESP32
- Useful for standalone operation

### Option 3: Station + AP Mode
- ESP32 connects to WiFi network AND acts as access point
- Allows both internet connectivity and direct device connection

## Security Considerations

### WiFi Security
- Use WPA2/WPA3 encryption when possible
- Change default WiFi passwords
- Consider using WiFi MAC filtering

### Telnet Security
- Telnet sends data in plain text (not encrypted)
- For production use, consider implementing:
  - SSH server instead of telnet
  - HTTPS/REST API instead of telnet
  - VPN tunneling for secure remote access

### Network Isolation
- Consider putting IoT devices on a separate VLAN
- Use firewall rules to restrict access
- Monitor network traffic for unusual activity

## Troubleshooting

### WiFi Connection Issues
```
AT+WIFI_STATUS     # Check connection status
AT+WIFI_SCAN      # Verify network is visible
AT+WIFI_DISCONNECT # Disconnect and reconnect
```

### Telnet Connection Issues
```
AT+TELNET_STATUS   # Check server status
AT+TELNET_STOP     # Stop and restart server
AT+WIFI_STATUS     # Verify WiFi is connected
```

### Performance Issues
- Use static IP addresses to avoid DHCP delays
- Consider reducing WiFi transmission power for interference
- Monitor RSSI levels (-30 to -60 dBm is good)

## Advanced Configuration

### Multiple Device Management
```
# Configure each device with unique settings
AT+DEVID=LoRa_Sensor_01
AT+WIFI_SSID=Network_01
AT+WIFI_STATIC_IP=192.168.1.101

# Use telnet to connect to specific devices
telnet 192.168.1.101 23
```

### Automated Configuration Script
```bash
#!/bin/bash
# Configure multiple ESP32 devices

DEVICES=("192.168.1.101" "192.168.1.102" "192.168.1.103")

for ip in "${DEVICES[@]}"; do
    echo "Configuring device at $ip"

    # Send configuration commands via telnet
    (echo "AT+FREQ=868.3"; echo "AT+SF=10"; echo "AT+LISTEN") | telnet $ip 23

    sleep 2
done
```

The WiFi and networking capabilities transform your ESP32 LoRa device into a versatile remote-controllable sensor/actuator that can be managed from anywhere on your network!