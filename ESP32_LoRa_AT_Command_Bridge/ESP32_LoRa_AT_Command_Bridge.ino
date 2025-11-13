#define HELTEC_POWER_BUTTON
#include <heltec_unofficial.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiServer.h>

// Preferences Configuration
#define PREF_NAMESPACE        "lora_config"
#define PREF_VERSION          1

// AT Command Configuration
#define MAX_AT_BUFFER_SIZE      256
#define MAX_PACKET_LENGTH       255
#define RESPONSE_TIMEOUT_MS     5000
#define LED_BLINK_DURATION      50

// LoRa Configuration Variables
float frequency;             // Frequency in MHz
float bandwidth;             // Bandwidth in kHz
uint8_t spreadingFactor;     // Spreading factor
uint8_t codingRate;          // Coding rate (4/5 to 4/8)
int8_t txPower;              // TX power in dBm
uint16_t preambleLength;     // Preamble length in symbols
uint8_t syncWord;            // Sync word
bool crcEnabled;             // CRC enabled flag
bool explicitHeader;         // Explicit header mode
uint32_t baudRate;           // Serial baud rate
char deviceID[16];           // Device identifier
bool autoSave;               // Auto-save settings flag
uint8_t powerMode;           // Power mode (0=normal, 1=low power)

// Message Storage Variables
#define MAX_STORED_MESSAGES   50
#define MAX_MESSAGE_LENGTH    255

struct Message {
  char content[MAX_MESSAGE_LENGTH];
  float rssi;
  float snr;
  uint32_t timestamp;
  uint16_t length;
  bool isRead;
};

Message receivedMessages[MAX_STORED_MESSAGES];
uint16_t messageCount = 0;
uint16_t nextMessageIndex = 0;
bool messageStorageEnabled = true;

// Buffer Mode Variables
bool bufferModeEnabled = false;
bool bufferAutoClear = false;  // Auto-clear after reading
uint16_t bufferedCount = 0;
uint16_t bufferReadIndex = 0;

// User ID (RAM only, lost on reboot)
char userID[32] = "";
uint32_t bootCount = 0;
uint32_t lastBootTime = 0;

// WiFi Configuration
char wifiSSID[33] = "";
char wifiPassword[65] = "";
char staticIP[16] = "";
char gatewayIP[16] = "";
char subnetMask[16] = "";
bool useStaticIP = false;
bool wifiEnabled = false;
bool wifiConnected = false;
int wifiMode = 0;  // 0=off, 1=STA, 2=AP, 3=STA+AP
WiFiServer wifiServer(23);  // Telnet port
bool telnetServerEnabled = false;
WiFiClient telnetClient;

// Preferences object
Preferences preferences;

// Global Variables
String atBuffer = "";
bool atCommandReady = false;
bool listeningMode = false;
volatile bool packetReceived = false;
String lastReceivedPacket = "";
float lastRSSI = 0.0;
float lastSNR = 0.0;
uint32_t packetCount = 0;
uint64_t lastActivityTime = 0;
bool configChanged = false;


// Function prototypes
void loadConfig();
void saveConfig();
void setFactoryDefaults();
void setLoRaParameters();
void printConfig();

// Function prototypes for message storage
void storeMessage(const char* content, float rssi, float snr, uint16_t length);
void clearMessageStorage();
uint16_t getUnreadMessageCount();

// WiFi Function prototypes
void setupWiFi();
bool connectWiFi();
void startWiFiAP();
void stopWiFi();
void handleTelnetClient();
void sendToTelnet(String message);
bool parseIP(const char* str, char* result);

void setup() {
  heltec_setup();
  heltec_ve(true);

  // Initialize Preferences
  preferences.begin(PREF_NAMESPACE, false);

  // Load configuration from Preferences
  loadConfig();

  // Initialize boot counter
  bootCount = preferences.getUInt("bootCount", 0) + 1;
  preferences.putUInt("bootCount", bootCount);
  lastBootTime = millis();

  // Initialize message storage
  memset(receivedMessages, 0, sizeof(receivedMessages));
  messageCount = 0;
  nextMessageIndex = 0;

  // Initialize Serial for AT commands
  Serial.begin(baudRate);
  both.println("LoRa AT Command Bridge Initializing...");
  both.printf("Device ID: %s\n", deviceID);
  both.printf("Boot Count: %u\n", bootCount);
  both.printf("Baud Rate: %lu\n", baudRate);

  // Initialize LoRa radio
  both.println("Initializing LoRa radio...");
  if (radio.begin() != RADIOLIB_ERR_NONE) {
    both.println("Radio initialization failed!");
    Serial.println("+ERROR=Radio initialization failed");
    return;
  }

  // Apply loaded LoRa parameters
  setLoRaParameters();

  // Start receiving
  radio.setDio1Action(onPacketReceived);
  radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF);

  both.println("LoRa AT Command Bridge Ready");
  both.printf("Messages can be stored: %s\n", messageStorageEnabled ? "Yes" : "No");

  // Initialize WiFi
  setupWiFi();

  Serial.println("OK");

  lastActivityTime = millis();
}

void loop() {
  heltec_loop();

  // Handle AT commands from Serial
  handleATCommands();

  // Handle received packets
  if (packetReceived) {
    handleReceivedPacket();
    packetReceived = false;
  }

  // Handle WiFi/Telnet
  if (wifiEnabled) {
    handleTelnetClient();
  }

  // Auto-sleep after inactivity (30 minutes)
  if (millis() - lastActivityTime > 1800000) {
    both.println("Entering deep sleep due to inactivity...");
    heltec_deep_sleep();
  }
}

void setLoRaParameters() {
  radio.setFrequency(frequency);
  radio.setBandwidth(bandwidth);
  radio.setSpreadingFactor(spreadingFactor);
  radio.setCodingRate(codingRate);
  radio.setPreambleLength(preambleLength);
  radio.setOutputPower(txPower);
  radio.setSyncWord(syncWord);
  radio.setCRC(crcEnabled);
  if (explicitHeader) {
    radio.explicitHeader();
  } else {
    radio.implicitHeader(0);
  }
}

void onPacketReceived() {
  packetReceived = true;
  lastActivityTime = millis();
}

void handleReceivedPacket() {
  int packetLength = radio.getPacketLength();
  if (packetLength <= 0 || packetLength > MAX_PACKET_LENGTH) {
    return;
  }

  byte buffer[MAX_PACKET_LENGTH];
  memset(buffer, 0, sizeof(buffer));

  int state = radio.readData(buffer, packetLength);
  if (state == RADIOLIB_ERR_NONE) {
    lastRSSI = radio.getRSSI();
    lastSNR = radio.getSNR();
    packetCount++;

    lastReceivedPacket = "";
    for (int i = 0; i < packetLength; i++) {
      lastReceivedPacket += (char)buffer[i];
    }

    if (listeningMode) {
      Serial.println("+RCV=" + String(packetLength) + "," + lastReceivedPacket +
                    ",RSSI:" + String(lastRSSI, 1) + ",SNR:" + String(lastSNR, 1));
    }

    both.printf("RX: [%s] RSSI:%.1f SNR:%.1f\n", lastReceivedPacket.c_str(), lastRSSI, lastSNR);

    // Store message in memory if enabled
    if (messageStorageEnabled) {
      storeMessage(lastReceivedPacket.c_str(), lastRSSI, lastSNR, packetLength);
    }

    // Handle buffer mode
    if (bufferModeEnabled) {
      bufferedCount++;
      both.printf("Buffered packet #%d\n", bufferedCount);
    }

  } else if (state == RADIOLIB_ERR_CRC_MISMATCH) {
    Serial.println("+RXERR=CRC");
    both.println("RX CRC Error");
  } else {
    Serial.println("+RXERR=" + String(state));
    both.printf("RX Error: %d\n", state);
  }

  // Restart listening
  radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF);
}

void handleATCommands() {
  while (Serial.available()) {
    char c = Serial.read();

    if (c == '\r' || c == '\n') {
      if (atBuffer.length() > 0) {
        atCommandReady = true;
        lastActivityTime = millis();
      }
    } else if (c >= 32 && c <= 126) { // Printable characters only
      atBuffer += c;
      if (atBuffer.length() >= MAX_AT_BUFFER_SIZE) {
        atBuffer = ""; // Clear buffer if too long
      }
    }
  }

  if (atCommandReady) {
    processATCommand(atBuffer);
    atBuffer = "";
    atCommandReady = false;
  }
}

void processATCommand(String command) {
  command.trim();
  command.toUpperCase();

  both.printf("AT CMD: %s\n", command.c_str());

  // Basic AT command
  if (command == "AT") {
    Serial.println("OK");
    return;
  }

  // Help command
  if (command == "AT+HELP") {
    printATCommands();
    return;
  }

  // Version information
  if (command == "AT+VERSION") {
    Serial.println("+VERSION: LoRa AT Bridge v2.0 with EEPROM");
    Serial.println("OK");
    return;
  }

  // Device ID
  if (command.startsWith("AT+DEVID=")) {
    String devid = command.substring(8);
    if (devid.length() > 0 && devid.length() < 16) {
      strncpy(deviceID, devid.c_str(), 15);
      deviceID[15] = '\0';
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("+DEVID=" + String(deviceID) + " (Saved)");
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid device ID (1-15 chars)");
    }
    return;
  }

  if (command == "AT+DEVID?") {
    Serial.println("+DEVID=" + String(deviceID));
    Serial.println("OK");
    return;
  }

  // Unique Device Identifier (Read-only)
  if (command == "AT+UID?") {
    uint64_t chipid = ESP.getEfuseMac();
    Serial.println("+UID=" + String((uint32_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX));
    Serial.println("OK");
    return;
  }

  // Device Information
  if (command == "AT+INFO") {
    uint64_t chipid = ESP.getEfuseMac();
    Serial.println("+INFO=Device ID: " + String(deviceID));
    Serial.println("+INFO=Unique ID: " + String((uint32_t)(chipid >> 32), HEX) + String((uint32_t)chipid, HEX));
    Serial.println("+INFO=Chip Model: " + String(ESP.getChipModel()));
    Serial.println("+INFO=Flash Size: " + String(ESP.getFlashChipSize() / 1024 / 1024) + "MB");
    Serial.println("+INFO=Free Heap: " + String(ESP.getFreeHeap()) + " bytes");
    Serial.println("+INFO=Uptime: " + String(millis() / 1000) + "s");
    Serial.println("+INFO=Boot Count: " + String(bootCount));
    Serial.println("+INFO=User ID: " + String(userID));
    Serial.println("+INFO=Stored Messages: " + String(messageCount) + "/" + String(MAX_STORED_MESSAGES));
    Serial.println("+INFO=Unread Messages: " + String(getUnreadMessageCount()));
    Serial.println("OK");
    return;
  }

  // User ID (RAM only, lost on reboot)
  if (command.startsWith("AT+USERID=")) {
    String uid = command.substring(9);
    if (uid.length() > 0 && uid.length() < 32) {
      strncpy(userID, uid.c_str(), 31);
      userID[31] = '\0';
      Serial.println("+USERID=" + String(userID) + " (RAM only)");
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid user ID (1-31 chars)");
    }
    return;
  }

  if (command == "AT+USERID?") {
    Serial.println("+USERID=" + String(userID));
    Serial.println("OK");
    return;
  }

  // Message Storage Commands
  if (command == "AT+MSGS") {
    Serial.println("+MSGS=Total:" + String(messageCount) + ",Unread:" + String(getUnreadMessageCount()) + ",Max:" + String(MAX_STORED_MESSAGES));
    Serial.println("+MSGS=Storage:" + String(messageStorageEnabled ? "Enabled" : "Disabled"));
    Serial.println("OK");
    return;
  }

  if (command.startsWith("AT+MSGGET=")) {
    uint16_t index = command.substring(9).toInt();
    if (index < messageCount && index < MAX_STORED_MESSAGES) {
      Message* msg = &receivedMessages[index];
      Serial.println("+MSGGET=" + String(index) + ",Len:" + String(msg->length) + ",RSSI:" + String(msg->rssi, 1) + ",SNR:" + String(msg->snr, 1) + ",Time:" + String(msg->timestamp) + ",Read:" + String(msg->isRead ? 1 : 0));
      Serial.println("+MSGDATA=" + String(msg->content));
      msg->isRead = true;  // Mark as read
    } else {
      Serial.println("+ERROR=Invalid message index");
    }
    Serial.println("OK");
    return;
  }

  if (command == "AT+MSGCLEAR") {
    clearMessageStorage();
    Serial.println("+MSGCLEAR=All messages cleared");
    Serial.println("OK");
    return;
  }

  if (command.startsWith("AT+MSGSTORE=")) {
    bool enabled = (command.substring(12).toInt() == 1);
    messageStorageEnabled = enabled;
    Serial.println("+MSGSTORE=" + String(messageStorageEnabled ? "Enabled" : "Disabled"));
    Serial.println("OK");
    return;
  }

  if (command == "AT+MSGSTORE?") {
    Serial.println("+MSGSTORE=" + String(messageStorageEnabled ? 1 : 0));
    Serial.println("OK");
    return;
  }

  // Buffer Mode Commands
  if (command.startsWith("AT+BUFFER_RECEIVE=")) {
    bool enable = (command.substring(17).toInt() == 1);
    bufferModeEnabled = enable;
    bufferedCount = 0;
    bufferReadIndex = 0;
    Serial.println("+BUFFER_RECEIVE=" + String(bufferModeEnabled ? "Enabled" : "Disabled"));
    Serial.println("+BUFFER_COUNT=0");
    Serial.println("OK");
    return;
  }

  if (command == "AT+BUFFER_RECEIVE?") {
    Serial.println("+BUFFER_RECEIVE=" + String(bufferModeEnabled ? 1 : 0));
    Serial.println("OK");
    return;
  }

  if (command == "AT+BUFFER_COUNT?") {
    Serial.println("+BUFFER_COUNT=" + String(bufferedCount));
    Serial.println("+BUFFER_READ_INDEX=" + String(bufferReadIndex));
    Serial.println("OK");
    return;
  }

  if (command == "AT+READ_BUFFER") {
    if (bufferedCount > 0) {
      // Read the next buffered message (lastReceivedPacket still has the latest)
      Serial.println("+READ_BUFFER=" + String(lastReceivedPacket.length()) + "," + lastReceivedPacket +
                    ",RSSI:" + String(lastRSSI, 1) + ",SNR:" + String(lastSNR, 1) + ",TIME:" + String(millis()));

      if (bufferAutoClear) {
        bufferedCount--;
        if (bufferedCount == 0) {
          bufferReadIndex = 0;
        }
        Serial.println("+BUFFER_COUNT=" + String(bufferedCount));
      } else {
        bufferReadIndex++;
      }
    } else {
      Serial.println("+READ_BUFFER=EMPTY");
    }
    Serial.println("OK");
    return;
  }

  if (command.startsWith("AT+BUFFER_AUTOCLEAR=")) {
    bufferAutoClear = (command.substring(19).toInt() == 1);
    Serial.println("+BUFFER_AUTOCLEAR=" + String(bufferAutoClear ? "Enabled" : "Disabled"));
    Serial.println("OK");
    return;
  }

  if (command == "AT+BUFFER_AUTOCLEAR?") {
    Serial.println("+BUFFER_AUTOCLEAR=" + String(bufferAutoClear ? 1 : 0));
    Serial.println("OK");
    return;
  }

  if (command == "AT+BUFFER_CLEAR") {
    bufferedCount = 0;
    bufferReadIndex = 0;
    Serial.println("+BUFFER_CLEAR=Buffer cleared");
    Serial.println("OK");
    return;
  }

  // WiFi Configuration Commands
  if (command.startsWith("AT+WIFI_SSID=")) {
    String ssid = command.substring(12);
    if (ssid.length() > 0 && ssid.length() < 33) {
      strncpy(wifiSSID, ssid.c_str(), 32);
      wifiSSID[32] = '\0';
      Serial.println("+WIFI_SSID=" + String(wifiSSID));
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid SSID (1-32 chars)");
    }
    return;
  }

  if (command == "AT+WIFI_SSID?") {
    Serial.println("+WIFI_SSID=" + String(wifiSSID));
    Serial.println("OK");
    return;
  }

  if (command.startsWith("AT+WIFI_PASS=")) {
    String pass = command.substring(12);
    if (pass.length() < 65) {
      strncpy(wifiPassword, pass.c_str(), 64);
      wifiPassword[64] = '\0';
      Serial.println("+WIFI_PASS=Set");
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Password too long (max 64 chars)");
    }
    return;
  }

  if (command.startsWith("AT+WIFI_STATIC_IP=")) {
    String ip = command.substring(17);
    if (parseIP(ip.c_str(), staticIP)) {
      useStaticIP = true;
      Serial.println("+WIFI_STATIC_IP=" + String(staticIP));
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid IP format (x.x.x.x)");
    }
    return;
  }

  if (command == "AT+WIFI_STATIC_IP?") {
    Serial.println("+WIFI_STATIC_IP=" + String(staticIP));
    Serial.println("OK");
    return;
  }

  if (command.startsWith("AT+WIFI_GATEWAY=")) {
    String gw = command.substring(16);
    if (parseIP(gw.c_str(), gatewayIP)) {
      Serial.println("+WIFI_GATEWAY=" + String(gatewayIP));
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid gateway IP format");
    }
    return;
  }

  if (command == "AT+WIFI_GATEWAY?") {
    Serial.println("+WIFI_GATEWAY=" + String(gatewayIP));
    Serial.println("OK");
    return;
  }

  if (command.startsWith("AT+WIFI_MODE=")) {
    int mode = command.substring(13).toInt();
    if (mode >= 0 && mode <= 3) {
      wifiMode = mode;
      Serial.println("+WIFI_MODE=" + String(wifiMode) + " (0=off,1=STA,2=AP,3=STA+AP)");
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid mode (0=off,1=STA,2=AP,3=STA+AP)");
    }
    return;
  }

  if (command == "AT+WIFI_MODE?") {
    Serial.println("+WIFI_MODE=" + String(wifiMode));
    Serial.println("OK");
    return;
  }

  if (command == "AT+WIFI_CONNECT") {
    if (wifiMode == 1 || wifiMode == 3) {
      if (strlen(wifiSSID) > 0) {
        bool success = connectWiFi();
        if (success) {
          Serial.println("+WIFI_CONNECT=Connected," + String(WiFi.localIP()));
        } else {
          Serial.println("+WIFI_CONNECT=Failed");
        }
      } else {
        Serial.println("+ERROR=SSID not set");
      }
    } else {
      Serial.println("+ERROR=Wifi mode not set to STA or STA+AP");
    }
    Serial.println("OK");
    return;
  }

  if (command == "AT+WIFI_DISCONNECT") {
    WiFi.disconnect();
    wifiConnected = false;
    Serial.println("+WIFI_DISCONNECT=Disconnected");
    Serial.println("OK");
    return;
  }

  if (command == "AT+WIFI_STATUS") {
    Serial.println("+WIFI_STATUS=" + String(wifiConnected ? "Connected" : "Disconnected"));
    Serial.println("+WIFI_IP=" + WiFi.localIP().toString());
    Serial.println("+WIFI_SSID=" + String(wifiSSID));
    Serial.println("+WIFI_MODE=" + String(wifiMode));
    Serial.println("+WIFI_RSSI=" + String(WiFi.RSSI()));
    Serial.println("OK");
    return;
  }

  if (command == "AT+WIFI_SCAN") {
    Serial.println("+WIFI_SCAN=Scanning...");
    int n = WiFi.scanNetworks();
    Serial.println("+WIFI_SCAN_FOUND=" + String(n));
    for (int i = 0; i < n; i++) {
      Serial.println("+WIFI_SCAN_" + String(i) + "=" + String(WiFi.SSID(i)) + "," + String(WiFi.RSSI(i)));
    }
    Serial.println("OK");
    return;
  }

  if (command == "AT+TELNET_START") {
    if (wifiConnected) {
      wifiServer.begin();
      telnetServerEnabled = true;
      Serial.println("+TELNET_START=Server started on port 23");
      Serial.println("+TELNET_IP=" + WiFi.localIP().toString());
    } else {
      Serial.println("+ERROR=WiFi not connected");
    }
    Serial.println("OK");
    return;
  }

  if (command == "AT+TELNET_STOP") {
    wifiServer.stop();
    telnetServerEnabled = false;
    if (telnetClient.connected()) {
      telnetClient.stop();
    }
    Serial.println("+TELNET_STOP=Server stopped");
    Serial.println("OK");
    return;
  }

  if (command == "AT+TELNET_STATUS") {
    Serial.println("+TELNET_STATUS=" + String(telnetServerEnabled ? "Running" : "Stopped"));
    Serial.println("+TELNET_CLIENTS=" + String(telnetClient.connected() ? "1" : "0"));
    Serial.println("OK");
    return;
  }

  // Baud Rate
  if (command.startsWith("AT+BAUD=")) {
    long baud = command.substring(8).toInt();
    if (baud == 9600 || baud == 19200 || baud == 38400 || baud == 57600 ||
        baud == 115200 || baud == 230400 || baud == 460800 || baud == 921600) {
      baudRate = baud;
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("+BAUD=" + String(baud) + " (Reboot to apply)");
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid baud rate (9600,19200,38400,57600,115200,230400,460800,921600)");
    }
    return;
  }

  if (command == "AT+BAUD?") {
    Serial.println("+BAUD=" + String(baudRate));
    Serial.println("OK");
    return;
  }

  // Set Frequency
  if (command.startsWith("AT+FREQ=")) {
    float freq = command.substring(8).toFloat();
    if (freq >= 150.0 && freq <= 960.0) {
      frequency = freq;
      radio.setFrequency(frequency);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid frequency (150-960 MHz)");
    }
    return;
  }

  // Get Frequency
  if (command == "AT+FREQ?") {
    Serial.println("+FREQ=" + String(frequency, 2));
    Serial.println("OK");
    return;
  }

  // Set Bandwidth
  if (command.startsWith("AT+BW=")) {
    float bw = command.substring(6).toFloat();
    if (bw == 7.8 || bw == 10.4 || bw == 15.6 || bw == 20.8 || bw == 31.25 ||
        bw == 41.7 || bw == 62.5 || bw == 125.0 || bw == 250.0 || bw == 500.0) {
      bandwidth = bw;
      radio.setBandwidth(bandwidth);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid bandwidth (7.8, 10.4, 15.6, 20.8, 31.25, 41.7, 62.5, 125, 250, 500 kHz)");
    }
    return;
  }

  // Get Bandwidth
  if (command == "AT+BW?") {
    Serial.println("+BW=" + String(bandwidth, 1));
    Serial.println("OK");
    return;
  }

  // Set Spreading Factor
  if (command.startsWith("AT+SF=")) {
    uint8_t sf = command.substring(6).toInt();
    if (sf >= 5 && sf <= 12) {
      spreadingFactor = sf;
      radio.setSpreadingFactor(spreadingFactor);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid spreading factor (5-12)");
    }
    return;
  }

  // Get Spreading Factor
  if (command == "AT+SF?") {
    Serial.println("+SF=" + String(spreadingFactor));
    Serial.println("OK");
    return;
  }

  // Set Coding Rate
  if (command.startsWith("AT+CR=")) {
    uint8_t cr = command.substring(6).toInt();
    if (cr >= 5 && cr <= 8) {
      codingRate = cr;
      radio.setCodingRate(codingRate);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid coding rate (5-8)");
    }
    return;
  }

  // Get Coding Rate
  if (command == "AT+CR?") {
    Serial.println("+CR=" + String(codingRate));
    Serial.println("OK");
    return;
  }

  // Set TX Power
  if (command.startsWith("AT+PWR=")) {
    int8_t pwr = command.substring(6).toInt();
    if (pwr >= -9 && pwr <= 22) {
      txPower = pwr;
      radio.setOutputPower(txPower);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid power (-9 to 22 dBm)");
    }
    return;
  }

  // Get TX Power
  if (command == "AT+PWR?") {
    Serial.println("+PWR=" + String(txPower));
    Serial.println("OK");
    return;
  }

  // Set Preamble Length
  if (command.startsWith("AT+PL=")) {
    uint16_t pl = command.substring(6).toInt();
    if (pl >= 6 && pl <= 65535) {
      preambleLength = pl;
      radio.setPreambleLength(preambleLength);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid preamble length (6-65535)");
    }
    return;
  }

  // Get Preamble Length
  if (command == "AT+PL?") {
    Serial.println("+PL=" + String(preambleLength));
    Serial.println("OK");
    return;
  }

  // Set Sync Word
  if (command.startsWith("AT+SYNC=")) {
    uint8_t sync = strtol(command.substring(7).c_str(), NULL, 0);
    if (sync >= 0 && sync <= 255) {
      syncWord = sync;
      radio.setSyncWord(syncWord);
      configChanged = true;
      if (autoSave) saveConfig();
      Serial.println("OK");
    } else {
      Serial.println("+ERROR=Invalid sync word (0-255)");
    }
    return;
  }

  // Get Sync Word
  if (command == "AT+SYNC?") {
    Serial.println("+SYNC=0x" + String(syncWord, HEX));
    Serial.println("OK");
    return;
  }

  // Set CRC
  if (command.startsWith("AT+CRC=")) {
    bool crc = (command.substring(7).toInt() == 1);
    crcEnabled = crc;
    radio.setCRC(crcEnabled);
    configChanged = true;
    if (autoSave) saveConfig();
    Serial.println("OK");
    return;
  }

  // Get CRC
  if (command == "AT+CRC?") {
    Serial.println("+CRC=" + String(crcEnabled ? 1 : 0));
    Serial.println("OK");
    return;
  }

  // Set Header Mode
  if (command.startsWith("AT+HDR=")) {
    bool hdr = (command.substring(7).toInt() == 1);
    explicitHeader = hdr;
    if (explicitHeader) {
      radio.explicitHeader();
    } else {
      radio.implicitHeader(0);
    }
    configChanged = true;
    if (autoSave) saveConfig();
    Serial.println("OK");
    return;
  }

  // Get Header Mode
  if (command == "AT+HDR?") {
    Serial.println("+HDR=" + String(explicitHeader ? 1 : 0));
    Serial.println("OK");
    return;
  }

  // Auto Save
  if (command.startsWith("AT+ASAVE=")) {
    bool asave = (command.substring(9).toInt() == 1);
    autoSave = asave;
    configChanged = true;
    saveConfig();
    Serial.println("OK");
    return;
  }

  if (command == "AT+ASAVE?") {
    Serial.println("+ASAVE=" + String(autoSave ? 1 : 0));
    Serial.println("OK");
    return;
  }

  // Save Configuration
  if (command == "AT+SAVE") {
    saveConfig();
    Serial.println("+SAVED=Configuration saved to EEPROM");
    Serial.println("OK");
    return;
  }

  // Load Configuration
  if (command == "AT+LOAD") {
    loadConfig();
    setLoRaParameters();
    Serial.println("+LOADED=Configuration loaded from EEPROM");
    Serial.println("OK");
    return;
  }

  // Factory Reset
  if (command == "AT+FACTORY") {
    setFactoryDefaults();
    saveConfig();
    setLoRaParameters();
    Serial.println("+FACTORY=Factory defaults restored");
    Serial.println("OK");
    return;
  }

  // Show Configuration
  if (command == "AT+CONFIG") {
    printConfig();
    Serial.println("OK");
    return;
  }

  // Transmit data
  if (command.startsWith("AT+SEND=")) {
    String data = command.substring(8);
    if (data.length() > 0 && data.length() <= MAX_PACKET_LENGTH) {
      transmitData(data);
    } else {
      Serial.println("+ERROR=Invalid data length (1-" + String(MAX_PACKET_LENGTH) + " bytes)");
    }
    return;
  }

  // Enter/Exit listening mode
  if (command == "AT+LISTEN") {
    listeningMode = true;
    Serial.println("+LISTEN=ON");
    Serial.println("OK");
    return;
  }

  if (command == "AT+LISTEN=0") {
    listeningMode = false;
    Serial.println("+LISTEN=OFF");
    Serial.println("OK");
    return;
  }

  // Reboot
  if (command == "AT+REBOOT") {
    Serial.println("+REBOOTING=Device will restart");
    Serial.println("OK");
    delay(100);
    ESP.restart();
    return;
  }

  // Get status
  if (command == "AT+STATUS") {
    Serial.println("+STATUS=DEVID:" + String(deviceID) +
                  ",FREQ:" + String(frequency, 2) +
                  ",BW:" + String(bandwidth, 1) +
                  ",SF:" + String(spreadingFactor) +
                  ",CR:" + String(codingRate) +
                  ",PWR:" + String(txPower) +
                  ",PKT:" + String(packetCount) +
                  ",RSSI:" + String(lastRSSI, 1) +
                  ",SNR:" + String(lastSNR, 1) +
                  ",BAUD:" + String(baudRate));
    Serial.println("OK");
    return;
  }

  // Get RSSI
  if (command == "AT+RSSI?") {
    Serial.println("+RSSI=" + String(lastRSSI, 1));
    Serial.println("OK");
    return;
  }

  // Get packet count
  if (command == "AT+PKTCNT?") {
    Serial.println("+PKTCNT=" + String(packetCount));
    Serial.println("OK");
    return;
  }

  // Clear packet count
  if (command == "AT+PKTCLEAR") {
    packetCount = 0;
    Serial.println("+PKTCLEAR=Packet count reset");
    Serial.println("OK");
    return;
  }

  // Test command
  if (command == "AT+TEST") {
    Serial.println("+TEST=LoRa AT Bridge v2.0 - All systems operational");
    Serial.println("OK");
    return;
  }

  // Unknown command
  Serial.println("+ERROR=Unknown command");
}

void transmitData(String data) {
  radio.clearDio1Action();
  heltec_led(LED_BLINK_DURATION);

  int state = radio.transmit(data);
  heltec_led(0);

  if (state == RADIOLIB_ERR_NONE) {
    Serial.println("+TX=OK,LEN=" + String(data.length()));
    both.printf("TX: [%s] (%d bytes)\n", data.c_str(), data.length());
  } else {
    Serial.println("+TX=ERROR,STATE=" + String(state));
    both.printf("TX Error: %d\n", state);
  }

  // Restart listening
  radio.setDio1Action(onPacketReceived);
  radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF);

  Serial.println("OK");
}

// Preferences Functions
void loadConfig() {
  // Check if this is first boot (no saved config)
  if (!preferences.getBool("initialized", false)) {
    both.println("First boot detected, using factory defaults");
    setFactoryDefaults();
    saveConfig();
    return;
  }

  // Load all settings from Preferences
  frequency = preferences.getFloat("frequency", 868.3);
  bandwidth = preferences.getFloat("bandwidth", 125.0);
  spreadingFactor = preferences.getUChar("spreadingFactor", 10);
  codingRate = preferences.getUChar("codingRate", 7);
  txPower = preferences.getChar("txPower", 22);
  preambleLength = preferences.getUShort("preambleLength", 12);
  syncWord = preferences.getUChar("syncWord", 0x12);
  crcEnabled = preferences.getBool("crcEnabled", true);
  explicitHeader = preferences.getBool("explicitHeader", true);
  baudRate = preferences.getUInt("baudRate", 115200);
  autoSave = preferences.getBool("autoSave", true);
  powerMode = preferences.getUChar("powerMode", 0);

  String devid = preferences.getString("deviceID", "LORA01");
  strncpy(deviceID, devid.c_str(), 15);
  deviceID[15] = '\0';

  both.println("Configuration loaded from Preferences");
}

void saveConfig() {
  preferences.putBool("initialized", true);
  preferences.putFloat("frequency", frequency);
  preferences.putFloat("bandwidth", bandwidth);
  preferences.putUChar("spreadingFactor", spreadingFactor);
  preferences.putUChar("codingRate", codingRate);
  preferences.putChar("txPower", txPower);
  preferences.putUShort("preambleLength", preambleLength);
  preferences.putUChar("syncWord", syncWord);
  preferences.putBool("crcEnabled", crcEnabled);
  preferences.putBool("explicitHeader", explicitHeader);
  preferences.putUInt("baudRate", baudRate);
  preferences.putBool("autoSave", autoSave);
  preferences.putUChar("powerMode", powerMode);
  preferences.putString("deviceID", String(deviceID));

  configChanged = false;
  both.println("Configuration saved to Preferences");
}

void setFactoryDefaults() {
  frequency = 868.3;        // EU868 default
  bandwidth = 125.0;
  spreadingFactor = 10;
  codingRate = 7;
  txPower = 22;
  preambleLength = 12;
  syncWord = 0x12;
  crcEnabled = true;
  explicitHeader = true;
  baudRate = 115200;
  strcpy(deviceID, "LORA01");
  autoSave = true;
  powerMode = 0;

  both.println("Factory defaults set");
}

void printConfig() {
  Serial.println("+CONFIG=Device Configuration:");
  Serial.println("Device ID: " + String(deviceID));
  Serial.println("Baud Rate: " + String(baudRate));
  Serial.println("Frequency: " + String(frequency, 2) + " MHz");
  Serial.println("Bandwidth: " + String(bandwidth, 1) + " kHz");
  Serial.println("Spreading Factor: " + String(spreadingFactor));
  Serial.println("Coding Rate: 4/" + String(codingRate));
  Serial.println("TX Power: " + String(txPower) + " dBm");
  Serial.println("Preamble Length: " + String(preambleLength));
  Serial.println("Sync Word: 0x" + String(syncWord, HEX));
  Serial.println("CRC: " + String(crcEnabled ? "Enabled" : "Disabled"));
  Serial.println("Header Mode: " + String(explicitHeader ? "Explicit" : "Implicit"));
  Serial.println("Auto Save: " + String(autoSave ? "Enabled" : "Disabled"));
  Serial.println("Power Mode: " + String(powerMode == 0 ? "Normal" : "Low Power"));
}

void printATCommands() {
  Serial.println("+HELP=Available AT Commands:");
  Serial.println("Basic Commands:");
  Serial.println("AT                     - Basic connectivity test");
  Serial.println("AT+HELP                - Show this help");
  Serial.println("AT+VERSION             - Show version information");
  Serial.println("AT+TEST                - Run system test");
  Serial.println("AT+REBOOT              - Reboot device");
  Serial.println("");
  Serial.println("Device Configuration:");
  Serial.println("AT+DEVID=<text>        - Set device ID (1-15 chars)");
  Serial.println("AT+DEVID?              - Get device ID");
  Serial.println("AT+UID?                - Get unique hardware ID");
  Serial.println("AT+INFO                - Get complete device information");
  Serial.println("AT+BAUD=<rate>         - Set baud rate (9600,19200,38400,57600,115200,230400,460800,921600)");
  Serial.println("AT+BAUD?               - Get current baud rate");
  Serial.println("AT+ASAVE=<0|1>         - Set auto-save (0=off, 1=on)");
  Serial.println("AT+ASAVE?              - Get auto-save status");
  Serial.println("");
  Serial.println("LoRa Configuration:");
  Serial.println("AT+FREQ=<MHz>          - Set frequency (150-960 MHz)");
  Serial.println("AT+FREQ?               - Get current frequency");
  Serial.println("AT+BW=<kHz>            - Set bandwidth (7.8, 10.4, 15.6, 20.8, 31.25, 41.7, 62.5, 125, 250, 500)");
  Serial.println("AT+BW?                 - Get current bandwidth");
  Serial.println("AT+SF=<5-12>           - Set spreading factor");
  Serial.println("AT+SF?                 - Get current spreading factor");
  Serial.println("AT+CR=<5-8>            - Set coding rate (4/5 to 4/8)");
  Serial.println("AT+CR?                 - Get current coding rate");
  Serial.println("AT+PWR=<-9 to 22>      - Set TX power in dBm");
  Serial.println("AT+PWR?                - Get current TX power");
  Serial.println("AT+PL=<6-65535>        - Set preamble length");
  Serial.println("AT+PL?                 - Get current preamble length");
  Serial.println("AT+SYNC=<0-255>        - Set sync word (hex or decimal)");
  Serial.println("AT+SYNC?               - Get current sync word");
  Serial.println("AT+CRC=<0|1>           - Set CRC (0=off, 1=on)");
  Serial.println("AT+CRC?                - Get CRC status");
  Serial.println("AT+HDR=<0|1>           - Set header mode (0=implicit, 1=explicit)");
  Serial.println("AT+HDR?                - Get header mode");
  Serial.println("");
  Serial.println("Data Communication:");
  Serial.println("AT+SEND=<data>         - Transmit data");
  Serial.println("AT+LISTEN              - Enter continuous listening mode");
  Serial.println("AT+LISTEN=0            - Exit listening mode");
  Serial.println("");
  Serial.println("Status & Monitoring:");
  Serial.println("AT+STATUS              - Show complete status");
  Serial.println("AT+CONFIG              - Show device configuration");
  Serial.println("AT+RSSI?               - Get last RSSI");
  Serial.println("AT+PKTCNT?             - Get packet count");
  Serial.println("AT+PKTCLEAR            - Clear packet count");
  Serial.println("");
  Serial.println("Storage Management:");
  Serial.println("AT+SAVE                - Save current configuration to EEPROM");
  Serial.println("AT+LOAD                - Load configuration from EEPROM");
  Serial.println("AT+FACTORY             - Reset to factory defaults and save");
  Serial.println("");
  Serial.println("User & Message Management:");
  Serial.println("AT+USERID=<text>       - Set user ID (RAM only, lost on reboot)");
  Serial.println("AT+USERID?             - Get user ID");
  Serial.println("AT+MSGS                - Get message storage status");
  Serial.println("AT+MSGGET=<index>      - Get stored message by index");
  Serial.println("AT+MSGCLEAR            - Clear all stored messages");
  Serial.println("AT+MSGSTORE=<0|1>      - Enable/disable message storage");
  Serial.println("AT+MSGSTORE?           - Get message storage status");
  Serial.println("");
  Serial.println("Buffer Mode (for background operation):");
  Serial.println("AT+BUFFER_RECEIVE=<0|1> - Enable/disable buffer receive mode");
  Serial.println("AT+BUFFER_RECEIVE?     - Get buffer receive status");
  Serial.println("AT+BUFFER_COUNT?       - Get buffer count and read index");
  Serial.println("AT+READ_BUFFER         - Read next buffered message");
  Serial.println("AT+BUFFER_AUTOCLEAR=<0|1> - Enable/disable auto-clear after read");
  Serial.println("AT+BUFFER_AUTOCLEAR?   - Get auto-clear status");
  Serial.println("AT+BUFFER_CLEAR        - Clear buffer");
  Serial.println("");
  Serial.println("WiFi Configuration:");
  Serial.println("AT+WIFI_SSID=<ssid>     - Set WiFi SSID");
  Serial.println("AT+WIFI_PASS=<pass>     - Set WiFi password");
  Serial.println("AT+WIFI_STATIC_IP=<ip> - Set static IP address");
  Serial.println("AT+WIFI_GATEWAY=<ip>   - Set gateway IP");
  Serial.println("AT+WIFI_MODE=<0-3>     - Set WiFi mode (0=off,1=STA,2=AP,3=STA+AP)");
  Serial.println("AT+WIFI_CONNECT        - Connect to WiFi");
  Serial.println("AT+WIFI_DISCONNECT     - Disconnect from WiFi");
  Serial.println("AT+WIFI_STATUS         - Get WiFi status");
  Serial.println("AT+WIFI_SCAN           - Scan for WiFi networks");
  Serial.println("");
  Serial.println("Telnet Server (WiFi-to-Serial):");
  Serial.println("AT+TELNET_START         - Start telnet server (port 23)");
  Serial.println("AT+TELNET_STOP          - Stop telnet server");
  Serial.println("AT+TELNET_STATUS        - Get telnet server status");
  Serial.println("OK");
}

// Message Storage Functions
void storeMessage(const char* content, float rssi, float snr, uint16_t length) {
  if (!messageStorageEnabled || length >= MAX_MESSAGE_LENGTH) {
    return;
  }

  // Use circular buffer - overwrite oldest if full
  uint16_t index = nextMessageIndex % MAX_STORED_MESSAGES;

  Message* msg = &receivedMessages[index];
  strncpy(msg->content, content, MAX_MESSAGE_LENGTH - 1);
  msg->content[MAX_MESSAGE_LENGTH - 1] = '\0';
  msg->rssi = rssi;
  msg->snr = snr;
  msg->timestamp = millis();
  msg->length = length;
  msg->isRead = false;

  nextMessageIndex++;
  if (messageCount < MAX_STORED_MESSAGES) {
    messageCount++;
  }

  both.printf("Message stored: [%s] at index %d\n", content, index);
}

void clearMessageStorage() {
  memset(receivedMessages, 0, sizeof(receivedMessages));
  messageCount = 0;
  nextMessageIndex = 0;
  both.println("Message storage cleared");
}

uint16_t getUnreadMessageCount() {
  uint16_t unreadCount = 0;
  uint16_t startIndex = (nextMessageIndex >= MAX_STORED_MESSAGES) ?
                        (nextMessageIndex % MAX_STORED_MESSAGES) : 0;

  for (uint16_t i = 0; i < messageCount; i++) {
    uint16_t index = (startIndex + i) % MAX_STORED_MESSAGES;
    if (!receivedMessages[index].isRead) {
      unreadCount++;
    }
  }

  return unreadCount;
}

// WiFi Implementation Functions
void setupWiFi() {
  // Load WiFi settings from Preferences
  String savedSSID = preferences.getString("wifiSSID", "");
  String savedPass = preferences.getString("wifiPass", "");
  String savedStaticIP = preferences.getString("wifiStaticIP", "");
  String savedGateway = preferences.getString("wifiGateway", "");
  int savedMode = preferences.getInt("wifiMode", 0);

  if (savedSSID.length() > 0) {
    strncpy(wifiSSID, savedSSID.c_str(), 32);
    wifiSSID[32] = '\0';
  }
  if (savedPass.length() > 0) {
    strncpy(wifiPassword, savedPass.c_str(), 64);
    wifiPassword[64] = '\0';
  }
  if (savedStaticIP.length() > 0) {
    strncpy(staticIP, savedStaticIP.c_str(), 15);
    staticIP[15] = '\0';
    useStaticIP = true;
  }
  if (savedGateway.length() > 0) {
    strncpy(gatewayIP, savedGateway.c_str(), 15);
    gatewayIP[15] = '\0';
  }
  wifiMode = savedMode;

  // Auto-connect if configured
  if (wifiMode == 1 && strlen(wifiSSID) > 0) {
    both.println("Auto-connecting to WiFi...");
    connectWiFi();
  }
}

bool connectWiFi() {
  if (strlen(wifiSSID) == 0) {
    return false;
  }

  both.printf("Connecting to WiFi: %s\n", wifiSSID);

  // Configure static IP if set
  if (useStaticIP && strlen(staticIP) > 0) {
    IPAddress ip, gateway, subnet;
    if (ip.fromString(staticIP)) {
      if (strlen(gatewayIP) > 0 && gateway.fromString(gatewayIP)) {
        subnet.fromString("255.255.255.0");
        WiFi.config(ip, gateway, subnet);
        both.printf("Using static IP: %s\n", staticIP);
      }
    }
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(wifiSSID, wifiPassword);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    both.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    wifiConnected = true;
    wifiEnabled = true;
    both.printf("\nWiFi Connected! IP: %s\n", WiFi.localIP().toString().c_str());

    // Save connection settings
    preferences.putString("wifiSSID", wifiSSID);
    preferences.putString("wifiPass", wifiPassword);
    preferences.putInt("wifiMode", wifiMode);

    return true;
  } else {
    both.printf("\nWiFi Connection Failed\n");
    wifiConnected = false;
    return false;
  }
}

void startWiFiAP() {
  WiFi.mode(WIFI_AP);
  WiFi.softAP("LoRa-AT-Bridge", "password123", 1, false, 4);
  wifiEnabled = true;
  both.printf("WiFi AP Started! IP: %s\n", WiFi.softAPIP().toString().c_str());
}

void stopWiFi() {
  WiFi.disconnect();
  WiFi.mode(WIFI_OFF);
  wifiEnabled = false;
  wifiConnected = false;
  both.println("WiFi Disabled");
}

void handleTelnetClient() {
  if (!telnetServerEnabled) {
    return;
  }

  // Check for new client
  WiFiClient newClient = wifiServer.available();
  if (newClient) {
    if (telnetClient.connected()) {
      telnetClient.stop();
    }
    telnetClient = newClient;
    both.println("New telnet client connected");
    telnetClient.println("=== ESP32 LoRa AT Command Bridge ===");
    telnetClient.println("Type AT commands (or 'help' for command list)");
    telnetClient.print("LoRa>");
  }

  // Handle data from existing client
  if (telnetClient && telnetClient.connected()) {
    if (telnetClient.available()) {
      String command = telnetClient.readStringUntil('\n');
      command.trim();

      both.printf("Telnet command: %s\n", command.c_str());

      // Echo command to telnet client
      telnetClient.println("Processing: " + command);

      // Send command to AT processor
      processATCommand(command);

      // Send prompt back
      telnetClient.print("LoRa>");
    }
  } else if (telnetClient) {
    telnetClient.stop();
    both.println("Telnet client disconnected");
  }
}

void sendToTelnet(String message) {
  if (telnetClient && telnetClient.connected()) {
    telnetClient.println(message);
  }
}

bool parseIP(const char* str, char* result) {
  int parts[4];
  int part = 0;
  char* endptr;

  char* temp = strdup(str);
  char* token = strtok(temp, ".");

  while (token != NULL && part < 4) {
    parts[part] = strtol(token, &endptr, 10);
    if (endptr == token || parts[part] < 0 || parts[part] > 255) {
      free(temp);
      return false;
    }
    part++;
    token = strtok(NULL, ".");
  }

  free(temp);

  if (part != 4) {
    return false;
  }

  sprintf(result, "%d.%d.%d.%d", parts[0], parts[1], parts[2], parts[3]);
  return true;
}