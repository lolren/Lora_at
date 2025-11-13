# ESP32 LoRa AT Command Bridge - Testing Guide

## Quick Start Testing

### Prerequisites

1. **Hardware Required:**
   - ESP32 LoRa device with the AT bridge sketch uploaded
   - USB cable to connect to PC
   - Another LoRa device for testing communication (optional)

2. **Software Required:**
   - For Linux/macOS: Bash script (included)
   - For Windows/Python cross-platform: Python script (included)
   - Python 3.6+ with pyserial (for Python version)

### Installation

#### Option 1: Bash Script (Linux/macOS)
```bash
# Make executable
chmod +x lora_at_test.sh

# Run (may require sudo for serial port access)
sudo ./lora_at_test.sh
```

#### Option 2: Python Script (Cross-platform)
```bash
# Install requirements
pip install -r requirements.txt

# Run
python lora_at_test.py
```

## Test Menu Options

### 1. Check Serial Connection
- Lists available serial ports
- Tests basic communication with the ESP32
- Verifies the device is responding

### 2. Run All Tests (Complete Test Suite)
- Executes all test functions sequentially
- Tests every AT command systematically
- **Note:** Resets device to factory defaults at the end

### 3. Test Basic Connectivity
- Tests `AT`, `AT+VERSION`, `AT+HELP`, `AT+TEST` commands
- Verifies basic communication functionality

### 4. Test Device Configuration
- Tests device ID, baud rate, auto-save settings
- Verifies configuration persistence

### 5. Test LoRa Configuration
- Tests all LoRa parameters:
  - Frequency, bandwidth, spreading factor
  - Coding rate, TX power, preamble length
  - Sync word, CRC, header mode

### 6. Test Data Transmission
- Sends various test packets
- Tests different data types and lengths
- Verifies transmission success/failure

### 7. Test Monitoring Commands
- Tests status, configuration, RSSI, packet count
- Verifies monitoring functionality

### 8. Test Storage Management
- Tests save, load, factory reset operations
- Verifies Preferences/NVS functionality

### 9. Start Listening Mode
- Puts device in continuous receive mode
- Displays received packets in real-time
- Press Ctrl+C to stop

### 10. Interactive Send Test
- Allows manual message sending
- Type messages and see transmission results
- Great for manual testing

### 11. Show Received Packets
- Displays history of received packets
- Shows packet count and details

### 12. Show Transmitted Packets
- Displays history of sent messages
- Shows transmission log

### 13. Configure Serial Port
- Change serial port and baud rate
- Lists available ports automatically

## Testing Scenarios

### Scenario 1: Basic Functionality Test
1. Connect ESP32 LoRa device to PC
2. Run test script
3. Select "1. Check Serial Connection"
4. Select "3. Test Basic Connectivity"
5. Verify all basic commands work

### Scenario 2: Full Feature Test
1. Select "2. Run All Tests"
2. Watch as all AT commands are tested
3. Verify no errors occur
4. Check that device resets to defaults at end

### Scenario 3: Communication Test (Two Devices)
**Device 1 (Receiver):**
1. Start test script
2. Select "9. Start Listening Mode"

**Device 2 (Transmitter):**
1. Start test script on another PC/terminal
2. Select "10. Interactive Send Test"
3. Send test messages
4. Verify packets are received on Device 1

### Scenario 4: Configuration Persistence Test
1. Configure device with custom settings
2. Save configuration
3. Power cycle device
4. Run test script
5. Select "12. Show Transmitted Packets"
6. Verify settings are preserved

## Expected Outputs

### Successful AT Command Response:
```
Sending: AT+FREQ=868.3
← OK
```

### Successful Packet Transmission:
```
Sending: AT+SEND=Hello World
← +TX=OK,LEN=11
← OK
```

### Successful Packet Reception:
```
📡 PACKET RECEIVED: +RCV=11,Hello World,RSSI:-85.2,SNR:9.5
```

### Configuration Display:
```
← +CONFIG=Device Configuration:
← Device ID: LORA01
← Baud Rate: 115200
← Frequency: 868.30 MHz
← ...
← OK
```

## Troubleshooting

### Common Issues:

1. **Permission Denied (Linux/macOS):**
   ```bash
   sudo ./lora_at_test.sh
   # Or add user to dialout group:
   sudo usermod -a -G dialout $USER
   ```

2. **Port Not Found:**
   - Check USB connection
   - Verify drivers are installed
   - Use "Configure Serial Port" option to select correct port

3. **No Response from Device:**
   - Verify sketch is uploaded correctly
   - Check baud rate matches (default: 115200)
   - Try pressing ESP32 reset button

4. **Garbage Characters:**
   - Wrong baud rate selected
   - Serial port configuration issue

5. **Python Import Error:**
   ```bash
   pip install pyserial
   ```

## Test Results Interpretation

- ✅ Green text: Success
- ⚠️ Yellow text: Warning or notice
- ❌ Red text: Error or failure
- 🔵 Blue text: Information
- 📡 Green with icon: Packet received

## Advanced Testing

For more advanced testing, you can:

1. **Modify the test scripts** to add custom test cases
2. **Use multiple devices** to test network communication
3. **Test edge cases** like maximum packet length
4. **Monitor serial traffic** with external tools
5. **Automate testing** by scripting the test calls

## Support

If you encounter issues:

1. Check the ESP32 is powered and connected
2. Verify the correct serial port is selected
3. Ensure the AT bridge sketch is uploaded
4. Try resetting the ESP32 device
5. Check for error messages in the test output