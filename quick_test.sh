#!/bin/bash

# Quick LoRa AT Command Test Script
# This script tests individual commands without maintaining a persistent connection

ESP32_PORT="${1:-/dev/ttyUSB0}"
BAUD_RATE="${2:-115200}"

echo "ESP32 LoRa AT Command Bridge - Quick Test"
echo "======================================="
echo "Port: $ESP32_PORT"
echo "Baud: $BAUD_RATE"
echo ""

# Function to send AT command
send_at_command() {
    local cmd="$1"
    echo "Sending: $cmd"
    python3 -c "
import serial
import time
import sys

try:
    ser = serial.Serial('$ESP32_PORT', $BAUD_RATE, timeout=3)
    time.sleep(1)
    ser.reset_input_buffer()
    ser.write(b'$cmd\r\n')
    ser.flush()
    time.sleep(1)

    response = ''
    start_time = time.time()
    ser.timeout = 0.1

    while time.time() - start_time < 3:
        if ser.in_waiting > 0:
            line = ser.readline().decode('ascii', errors='ignore').strip()
            if line:
                response += line + '\n'
                if line == 'OK' or line.startswith('+ERROR'):
                    break
        time.sleep(0.05)

    ser.close()
    if response:
        for line in response.split('\n'):
            print(line)
except Exception as e:
    print(f'ERROR: {e}')
    sys.exit(1)
"
    echo ""
}

# Test commands
echo "Testing basic connectivity..."
send_at_command "AT"

echo "Testing device information..."
send_at_command "AT+INFO"

echo "Testing LoRa configuration..."
send_at_command "AT+FREQ=868.3"
send_at_command "AT+SF=10"
send_at_command "AT+BW=125"

echo "Testing buffer mode..."
send_at_command "AT+BUFFER_RECEIVE=1"
send_at_command "AT+BUFFER_COUNT?"

echo "Sending test packet..."
send_at_command "AT+SEND=Quick test from shell script"

echo "======================================="
echo "Quick test completed!"