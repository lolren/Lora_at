# Buffer Mode Usage Guide

## Overview

Buffer Mode allows your ESP32 LoRa device to automatically buffer received packets in the background while your main script is busy with other tasks. This is perfect for applications where you can't immediately process incoming packets.

## Buffer Mode vs. Real-time Mode

### Real-time Mode (`AT+LISTEN`)
- Packets are immediately reported via `+RCV=` messages
- Your script must be ready to handle packets instantly
- Good for simple applications with dedicated receiving loops

### Buffer Mode (`AT+BUFFER_RECEIVE=1`)
- Packets are automatically buffered in the background
- Your script can retrieve packets when it's ready
- Perfect for multi-threaded or busy applications
- Packets won't be missed even if your script is busy

## Buffer Mode AT Commands

### Enable/Disable Buffer Mode
```
AT+BUFFER_RECEIVE=1    # Enable buffer mode
AT+BUFFER_RECEIVE=0    # Disable buffer mode
AT+BUFFER_RECEIVE?     # Get current status
```

### Buffer Status
```
AT+BUFFER_COUNT?       # Get number of buffered packets and read index
```
Response example:
```
+BUFFER_COUNT=3
+BUFFER_READ_INDEX=1
OK
```

### Read Buffered Packets
```
AT+READ_BUFFER         # Read next buffered packet
```
Response example (with data):
```
+READ_BUFFER=15,Hello World,RSSI:-85.2,SNR:8.7,TIME:123456
+BUFFER_COUNT=2
OK
```

Response example (empty):
```
+READ_BUFFER=EMPTY
OK
```

### Auto-clear Configuration
```
AT+BUFFER_AUTOCLEAR=1  # Auto-clear after reading (default behavior)
AT+BUFFER_AUTOCLEAR=0  # Keep packets after reading
AT+BUFFER_AUTOCLEAR?   # Get auto-clear status
```

### Buffer Management
```
AT+BUFFER_CLEAR        # Clear all buffered packets
```

## Practical Usage Examples

### Example 1: Simple Buffer Operation
```python
import serial
import time

# Connect to device
ser = serial.Serial('/dev/ttyUSB0', 115200)

# Enable buffer mode
ser.write(b'AT+BUFFER_RECEIVE=1\r\n')
time.sleep(0.5)
print(ser.read_all().decode())

# Your script can do other work here...
time.sleep(10)

# Check if any packets were received
ser.write(b'AT+BUFFER_COUNT?\r\n')
time.sleep(0.5)
response = ser.read_all().decode()
print(response)

# Read buffered packets
while 'BUFFER_COUNT=' in response and 'BUFFER_COUNT=0' not in response:
    ser.write(b'AT+READ_BUFFER\r\n')
    time.sleep(0.5)
    packet_response = ser.read_all().decode()
    print(packet_response)

    # Check if more packets
    ser.write(b'AT+BUFFER_COUNT?\r\n')
    time.sleep(0.5)
    response = ser.read_all().decode()
```

### Example 2: Multi-threaded Application
```python
import serial
import threading
import time

class LoRaBuffer:
    def __init__(self, port='/dev/ttyUSB0'):
        self.ser = serial.Serial(port, 115200)
        self.buffer_enabled = False
        self.setup_buffer_mode()

    def setup_buffer_mode(self):
        """Initialize buffer mode"""
        self.send_command('AT+BUFFER_RECEIVE=1')
        self.send_command('AT+BUFFER_AUTOCLEAR=1')
        self.buffer_enabled = True

    def send_command(self, command):
        """Send AT command"""
        self.ser.write(f'{command}\r\n'.encode())
        time.sleep(0.2)
        return self.ser.read_all().decode()

    def check_packets(self):
        """Check and return buffered packets"""
        response = self.send_command('AT+BUFFER_COUNT?')

        packets = []
        if '+BUFFER_COUNT=' in response:
            count_line = [line for line in response.split('\n') if 'BUFFER_COUNT=' in line][0]
            count = int(count_line.split('=')[1])

            for _ in range(count):
                packet_response = self.send_command('AT+READ_BUFFER')
                if '+READ_BUFFER=' in packet_response:
                    packet_line = [line for line in packet_response.split('\n') if 'READ_BUFFER=' in line][0]
                    packets.append(packet_line)

        return packets

    def send_packet(self, data):
        """Send a packet"""
        return self.send_command(f'AT+SEND={data}')

# Main application
def main_application():
    lora = LoRaBuffer()

    while True:
        # Do your main work here
        print("Doing main application work...")
        time.sleep(5)

        # Periodically check for packets
        packets = lora.check_packets()
        if packets:
            print(f"Received {len(packets)} packets:")
            for packet in packets:
                print(f"  {packet}")

if __name__ == "__main__":
    main_application()
```

### Example 3: Background Monitoring
```python
import serial
import time
from datetime import datetime

class LoRaMonitor:
    def __init__(self, port):
        self.ser = serial.Serial(port, 115200)
        self.last_check = time.time()

    def setup(self):
        """Setup LoRa device"""
        # Configure LoRa parameters
        self.send_command('AT+FREQ=868.3')
        self.send_command('AT+SF=10')
        self.send_command('AT+BW=125')

        # Enable buffer mode
        self.send_command('AT+BUFFER_RECEIVE=1')
        self.send_command('AT+BUFFER_AUTOCLEAR=1')

    def send_command(self, cmd):
        """Send command and return response"""
        self.ser.write(f'{cmd}\r\n'.encode())
        time.sleep(0.2)
        return self.ser.read_all().decode()

    def check_messages(self):
        """Check for new messages"""
        response = self.send_command('AT+BUFFER_COUNT?')

        if '+BUFFER_COUNT=0' in response:
            return []

        messages = []
        while '+BUFFER_COUNT=' in response and '+BUFFER_COUNT=0' not in response:
            msg_response = self.send_command('AT+READ_BUFFER')
            if '+READ_BUFFER=' in msg_response:
                # Parse message: +READ_BUFFER=len,data,RSSI:xx,SNR:xx,TIME:xx
                msg_line = [line for line in msg_response.split('\n') if 'READ_BUFFER=' in line][0]

                # Extract message data
                parts = msg_line.split(',')
                msg_data = {
                    'length': int(parts[0].split('=')[1]),
                    'content': parts[1],
                    'rssi': float(parts[2].split(':')[1]),
                    'snr': float(parts[3].split(':')[1]),
                    'time': int(parts[4].split(':')[1]),
                    'timestamp': datetime.now()
                }
                messages.append(msg_data)

            response = self.send_command('AT+BUFFER_COUNT?')

        return messages

# Usage in your main application
monitor = LoRaMonitor('/dev/ttyUSB0')
monitor.setup()

while True:
    # Do your main work
    print("Main application running...")
    time.sleep(10)

    # Check for messages
    messages = monitor.check_messages()
    if messages:
        print(f"Received {len(messages)} messages:")
        for msg in messages:
            print(f"  {msg['content']} (RSSI: {msg['rssi']}, SNR: {msg['snr']})")
```

## Best Practices

### 1. Buffer Management
- **Enable auto-clear** (`AT+BUFFER_AUTOCLEAR=1`) for most applications
- **Check buffer regularly** to prevent overflow
- **Clear buffer** (`AT+BUFFER_CLEAR`) before critical operations

### 2. Error Handling
- Always check for `+ERROR=` responses
- Handle empty buffer responses (`+READ_BUFFER=EMPTY`)
- Implement timeout for read operations

### 3. Performance Considerations
- Buffer mode uses more memory than real-time mode
- Check buffer count before reading to avoid empty reads
- Use appropriate polling intervals (don't poll too frequently)

### 4. Integration Tips
- **Combine with message storage** for persistent logging
- **Use user ID** to track different application sessions
- **Monitor boot count** to detect unexpected restarts

## Comparison: Buffer Mode vs Message Storage

| Feature | Buffer Mode | Message Storage |
|---------|-------------|------------------|
| Purpose | Temporary buffering for busy apps | Persistent message storage |
| Capacity | Limited (depends on implementation) | 50 messages max |
| Persistence | Lost on reboot | Survives reboots |
| Access | FIFO queue (read in order) | Random access by index |
| Metadata | RSSI, SNR, timestamp | RSSI, SNR, timestamp, read status |
| Auto-clear | Available | Manual only |

## Troubleshooting

### Buffer Not Counting Packets
- Ensure `AT+BUFFER_RECEIVE=1` is set
- Check if packets are being received at all
- Verify LoRa configuration matches sender

### Missing Packets
- Check if buffer is full (check buffer count)
- Consider increasing check frequency
- Review packet size limits

### Performance Issues
- Reduce polling frequency
- Enable auto-clear to manage buffer size
- Consider using message storage for persistence

Buffer mode provides a robust solution for applications that can't immediately process incoming LoRa packets, ensuring no data is lost during busy periods.