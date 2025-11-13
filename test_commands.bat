@echo off
ESP32 LoRa AT Command Bridge - Test Script
======================================

echo Testing basic connectivity...
python3 at_cmd.py "AT"

echo.
echo Testing device information...
python3 at_cmd.py "AT+INFO"

echo.
echo Testing LoRa configuration...
python3 at_cmd.py "AT+FREQ=868.3"
python3 at_cmd.py "AT+SF=10"
python3 at_cmd.py "AT+BW=125"

echo.
echo Testing WiFi configuration...
python3 at_cmd.py "AT+WIFI_STATUS"

echo.
echo Testing buffer mode...
python3 at_cmd.py "AT+BUFFER_RECEIVE=1"
python3 at_cmd.py "AT+BUFFER_COUNT?"

echo.
echo Sending test packet...
python3 at_cmd.py "AT+SEND=Test from batch script"

echo.
echo Tests completed!
pause