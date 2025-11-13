# ESP32 LoRa AT Command Bridge v2.0

A comprehensive AT command interface for ESP32 LoRa modules that provides **complete control** over all device and LoRa radio functionality from a PC via serial communication. This sketch turns your ESP32 LoRa device into a fully configurable LoRa transceiver with persistent settings storage via EEPROM.

## Key Features

- **Complete Device Control**: Configure every aspect of the device via AT commands
- **Persistent Storage**: All settings saved to EEPROM automatically or manually
- **Full LoRa Configuration**: Configure all LoRa parameters dynamically
- **Real-time Communication**: Send and receive LoRa packets from your PC
- **Device Management**: Set device ID, baud rates, factory reset
- **Auto-Save Options**: Automatic or manual configuration persistence
- **Monitoring**: Built-in RSSI, SNR monitoring and packet counting
- **Standard AT Commands**: Compatible with serial terminals and custom applications
- **Factory Reset**: Restore defaults and manage configurations
- **Reboot Control**: Remote device reboot capability

## Hardware Requirements

- ESP32 with LoRa (tested with Heltec LoRa ESP32 V3)
- USB connection to PC
- Arduino IDE or PlatformIO

## Installation

1. Open the Arduino IDE
2. Install the required libraries:
   - `heltec_unofficial` library
   - RadioLib library (if not included with heltec_unofficial)
   - Preferences library (built-in ESP32 library)
3. Load the `ESP32_LoRa_AT_Command_Bridge.ino` sketch
4. Select your ESP32 board from the Tools menu
5. Upload the sketch to your ESP32
6. Open Serial Monitor at 115200 baud rate (default)

## First Time Setup

When first powered on, the device will:
1. Detect first boot and load factory defaults (since Preferences namespace is empty)
2. Save defaults to Preferences for future boots
3. Initialize LoRa radio with default settings
4. Start listening for AT commands
5. Respond with "OK" when ready

**Factory Defaults:**
- Device ID: LORA01
- Baud Rate: 115200
- Frequency: 868.3 MHz (EU868)
- Bandwidth: 125 kHz
- Spreading Factor: 10
- Coding Rate: 4/7
- TX Power: 22 dBm
- Preamble Length: 12
- Sync Word: 0x12
- CRC: Enabled
- Header Mode: Explicit
- Auto-Save: Enabled

## Complete AT Command Reference

### Basic Commands

| Command | Description | Response |
|---------|-------------|----------|
| `AT` | Basic connectivity test | `OK` |
| `AT+HELP` | Show available commands | Complete command list + `OK` |
| `AT+VERSION` | Show version information | `+VERSION: LoRa AT Bridge v2.0 with Preferences` |
| `AT+TEST` | Run system test | `+TEST=LoRa AT Bridge v2.0 - All systems operational` |
| `AT+REBOOT` | Reboot the device | `+REBOOTING=Device will restart` |

### Device Configuration Commands

| Command | Description | Range/Format |
|---------|-------------|--------------|
| `AT+DEVID=<text>` | Set device ID | 1-15 characters |
| `AT+DEVID?` | Get device ID | Example: `+DEVID=LORA01` |
| `AT+BAUD=<rate>` | Set serial baud rate | 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600 |
| `AT+BAUD?` | Get current baud rate | Example: `+BAUD=115200` |
| `AT+ASAVE=<0|1>` | Set auto-save (0=off, 1=on) | 0 or 1 |
| `AT+ASAVE?` | Get auto-save status | Example: `+ASAVE=1` |

### LoRa Configuration Commands

| Command | Description | Range/Format |
|---------|-------------|--------------|
| `AT+FREQ=<MHz>` | Set frequency | 150.0 - 960.0 MHz |
| `AT+FREQ?` | Get current frequency | Example: `+FREQ=868.30` |
| `AT+BW=<kHz>` | Set bandwidth | 7.8, 10.4, 15.6, 20.8, 31.25, 41.7, 62.5, 125, 250, 500 |
| `AT+BW?` | Get current bandwidth | Example: `+BW=125.0` |
| `AT+SF=<value>` | Set spreading factor | 5 - 12 |
| `AT+SF?` | Get current spreading factor | Example: `+SF=10` |
| `AT+CR=<value>` | Set coding rate | 5 - 8 (4/5 to 4/8) |
| `AT+CR?` | Get current coding rate | Example: `+CR=7` |
| `AT+PWR=<dBm>` | Set TX power | -9 to 22 dBm |
| `AT+PWR?` | Get current TX power | Example: `+PWR=22` |
| `AT+PL=<len>` | Set preamble length | 6 - 65535 symbols |
| `AT+PL?` | Get current preamble length | Example: `+PL=12` |
| `AT+SYNC=<value>` | Set sync word | 0 - 255 (hex or decimal supported) |
| `AT+SYNC?` | Get current sync word | Example: `+SYNC=0x12` |
| `AT+CRC=<0|1>` | Set CRC (0=off, 1=on) | 0 or 1 |
| `AT+CRC?` | Get CRC status | Example: `+CRC=1` |
| `AT+HDR=<0|1>` | Set header mode (0=implicit, 1=explicit) | 0 or 1 |
| `AT+HDR?` | Get header mode | Example: `+HDR=1` |

### Data Communication Commands

| Command | Description | Response |
|---------|-------------|----------|
| `AT+SEND=<data>` | Transmit data packet | `+TX=OK,LEN=<len>` or error |
| `AT+LISTEN` | Enter continuous listening mode | `+LISTEN=ON` |
| `AT+LISTEN=0` | Exit listening mode | `+LISTEN=OFF` |

### Status and Monitoring Commands

| Command | Description | Response |
|---------|-------------|----------|
| `AT+STATUS` | Show complete status | Full status string with all parameters |
| `AT+CONFIG` | Show device configuration | Complete configuration dump |
| `AT+RSSI?` | Get last received RSSI | `+RSSI=-85.2` |
| `AT+PKTCNT?` | Get packet count | `+PKTCNT=42` |
| `AT+PKTCLEAR` | Clear packet counter | `+PKTCLEAR=Packet count reset` |

### Storage Management Commands

| Command | Description | Response |
|---------|-------------|----------|
| `AT+SAVE` | Save current configuration to Preferences | `+SAVED=Configuration saved to Preferences` |
| `AT+LOAD` | Load configuration from Preferences | `+LOADED=Configuration loaded from Preferences` |
| `AT+FACTORY` | Reset to factory defaults and save | `+FACTORY=Factory defaults restored` |

## Usage Examples

### Basic Setup and Test
```
AT
AT+VERSION
AT+TEST
```

### Device Configuration
```
AT+DEVID=MyLoRa01
AT+BAUD=115200
AT+ASAVE=1
AT+SAVE
```

### Configure for EU868 Band
```
AT+FREQ=868.3
AT+BW=125
AT+SF=7
AT+CR=5
AT+PWR=14
AT+PL=8
AT+SYNC=0x34
AT+CRC=1
AT+HDR=1
```

### Send and Receive Data
```
AT+LISTEN
+RCV=12,Hello World,RSSI:-85.2,SNR:9.5
AT+SEND=Hello LoRa!
+TX=OK,LEN=11
OK
```

### Check Status and Configuration
```
AT+STATUS
+STATUS=DEVID:MyLoRa01,FREQ:868.30,BW:125.0,SF:7,CR:5,PWR:14,PKT:5,RSSI:-85.2,SNR:9.5,BAUD:115200
OK

AT+CONFIG
+CONFIG=Device Configuration:
Device ID: MyLoRa01
Baud Rate: 115200
Frequency: 868.30 MHz
...
OK
```

### Configuration Management
```
AT+SAVE          # Save current settings
AT+FACTORY       # Reset to defaults and save
AT+REBOOT        # Reboot device
```

## Listening Mode

When listening mode is enabled (`AT+LISTEN`), the device will automatically report received packets in the following format:
```
+RCV=<length>,<data>,RSSI:<rssi>,SNR:<snr>
```

Example:
```
+RCV=15,Test Message 1,RSSI:-82.3,SNR:8.7
```

## Storage and Persistence

This device uses the ESP32 **Preferences library** (NVS - Non-Volatile Storage) for configuration persistence, which provides:

- **Wear Leveling**: Automatic management of flash wear to extend lifetime
- **Namespace Isolation**: Settings stored in dedicated "lora_config" namespace
- **Type Safety**: Proper data type handling for all settings
- **First Boot Detection**: Automatic factory default application on first use

### Auto-Save Feature

When auto-save is enabled (`AT+ASAVE=1`), any configuration change is automatically saved to Preferences. When disabled, changes are temporary until manually saved with `AT+SAVE`.

### Factory Defaults

- **Device ID**: LORA01
- **Baud Rate**: 115200
- **Frequency**: 868.3 MHz (EU868)
- **Bandwidth**: 125 kHz
- **Spreading Factor**: 10
- **Coding Rate**: 4/7
- **TX Power**: 22 dBm
- **Preamble Length**: 12 symbols
- **Sync Word**: 0x12 (LoRaWAN private)
- **CRC**: Enabled
- **Header Mode**: Explicit
- **Auto-Save**: Enabled

## Error Handling

The system provides comprehensive error reporting:

- `+ERROR=Invalid frequency (150-960 MHz)` - Invalid parameter value
- `+ERROR=Unknown command` - Command not recognized
- `+TX=ERROR,STATE=<code>` - Transmission failed
- `+RXERR=CRC` - CRC error in received packet
- `+RXERR=<code>` - General receive error

## Power Management

- The device automatically enters deep sleep after 30 minutes of inactivity
- Any AT command or packet reception resets the inactivity timer
- The LED blinks briefly during transmission

## Integration with PC Applications

This AT command bridge can be easily integrated with:

- **Python scripts** using pySerial
- **Node.js applications** using SerialPort library
- **C/C++ applications** using serial libraries
- **Terminal programs** like PuTTY, minicom, or Arduino Serial Monitor
- **Custom applications** in any language supporting serial communication

### Python Example
```python
import serial
import time

ser = serial.Serial('COM3', 115200, timeout=1)

# Test connection
ser.write(b'AT\r\n')
print(ser.readline().decode().strip())

# Configure LoRa
ser.write(b'AT+FREQ=868.3\r\n')
print(ser.readline().decode().strip())

# Send data
ser.write(b'AT+SEND=Hello from PC!\r\n')
print(ser.readline().decode().strip())

ser.close()
```

## Troubleshooting

1. **No response to AT commands**:
   - Check serial connection and baud rate (115200)
   - Verify the sketch uploaded successfully
   - Press reset button on the ESP32

2. **LoRa communication fails**:
   - Check frequency settings match between devices
   - Verify bandwidth and spreading factor compatibility
   - Ensure sync words match between devices

3. **Poor reception**:
   - Increase TX power (up to 22 dBm)
   - Try lower spreading factor (higher data rate)
   - Check antenna connection

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## Support

For support and questions:
- Check the troubleshooting section
- Review the AT command list
- Test with the AT+TEST command to verify system functionality