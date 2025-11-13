#define HELTEC_POWER_BUTTON
#include <heltec_unofficial.h>

// Configuration
#define PAUSE               1
#define FREQUENCY           868.3       // EU868, 868.3 MHz
#define BANDWIDTH           125.0       // 125 kHz
#define SPREADING_FACTOR    10          // SF10
#define CODING_RATE         8           // 4/8
#define PREAMBLE_LENGTH     12          // Symbols
#define TRANSMIT_POWER      22          // dBm
#define SYNCWORD            0x12        // LoRaWAN private sync word
#define CRC_ENABLED         true        // Enable CRC
#define EXPLICIT_HEADER     true        // Use explicit header
#define SLEEP_TIMEOUT       1800000     // 30 minutes in milliseconds
#define TX_INTERVAL         2000        // Transmit every 2 seconds
#define ACK_TIMEOUT         1000        // Wait 1 second for ACK
#define MAX_PACKET_LEN      64          // Maximum packet length
#define BUTTON_PIN          0           // Assumed GPIO 0 for HELTEC_POWER_BUTTON
#define DEBOUNCE_DELAY      200         // Debounce time in milliseconds

enum Role { RECEIVER, TRANSMITTER };
Role currentRole = RECEIVER;    // Start as receiver
String rxdata;
volatile bool rxFlag = false;
uint64_t last_tx_attempt = 0;
uint64_t last_ack_check = 0;
uint64_t last_activity = 0;
uint64_t last_countdown_update = 0;
uint32_t packet_counter = 0;
bool waiting_for_ack = false;
uint32_t last_sent_packet = 0;
// TX State
bool last_packet_acked_by_tx = false; // TX: True if TX received ACK for last_sent_packet
float last_ack_rssi = -150.0;        // TX: RSSI of the last ACK received by TX
bool has_ever_received_ack = false;  // TX: Flag if last_ack_rssi is valid
// RX State
float last_rx_rssi = -150.0;         // RX: RSSI of the last packet received by RX
bool has_ever_received_pkt = false;  // RX: Flag if last_rx_rssi is valid
// Remote status reported back to RX
bool remote_ack_status_known = false; // RX: True if received ACK status from TX
bool remote_last_packet_acked = false;// RX: Stores the ACK status (Y/N) from TX
float remote_ack_rssi = -150.0;      // RX: Stores the ACK RSSI received from TX
bool remote_ack_rssi_known = false;  // RX: Flag if valid ARSSI received from TX
// Button State
bool lastButtonState = HIGH;          // Button not pressed (assuming active-low)
uint64_t lastButtonPress = 0;         // Last button press time for debouncing

void rx() {
  rxFlag = true;
}

int rssiToBars(float rssi) {
  if (rssi <= -150) return 0;
  if (rssi >= -65) return 4;
  if (rssi >= -80) return 3;
  if (rssi >= -95) return 2;
  if (rssi >= -110) return 1;
  return 0;
}

void drawSignalBars(int x, int y, int bars) {
  for (int i = 0; i < bars; i++) {
    display.fillRect(x + i * 3, y + (4 - i), 2, i + 1);
  }
}

void setup() {
  heltec_setup();
  pinMode(BUTTON_PIN, INPUT_PULLUP); // Setup button pin with internal pull-up
  heltec_ve(true);
  both.println("Radio init");
  RADIOLIB_OR_HALT(radio.begin());
  radio.setDio1Action(rx);
  both.printf("Frequency: %.2f MHz\n", FREQUENCY);
  RADIOLIB_OR_HALT(radio.setFrequency(FREQUENCY));
  both.printf("Bandwidth: %.1f kHz\n", BANDWIDTH);
  RADIOLIB_OR_HALT(radio.setBandwidth(BANDWIDTH));
  both.printf("Spreading Factor: %i\n", SPREADING_FACTOR);
  RADIOLIB_OR_HALT(radio.setSpreadingFactor(SPREADING_FACTOR));
  both.printf("Coding Rate: 4/%i\n", CODING_RATE);
  RADIOLIB_OR_HALT(radio.setCodingRate(CODING_RATE));
  both.printf("Preamble: %i symbols\n", PREAMBLE_LENGTH);
  RADIOLIB_OR_HALT(radio.setPreambleLength(PREAMBLE_LENGTH));
  both.printf("TX power: %i dBm\n", TRANSMIT_POWER);
  RADIOLIB_OR_HALT(radio.setOutputPower(TRANSMIT_POWER));
  both.printf("Syncword: 0x%02X (Private)\n", SYNCWORD);
  RADIOLIB_OR_HALT(radio.setSyncWord(SYNCWORD));
  both.printf("CRC: %s\n", CRC_ENABLED ? "Enabled" : "Disabled");
  RADIOLIB_OR_HALT(radio.setCRC(CRC_ENABLED));
  RADIOLIB_OR_HALT(radio.explicitHeader());
  both.println("Starting Receiver...");
  RADIOLIB_OR_HALT(radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF));
  last_activity = millis();
  display.init();
  display.flipScreenVertically();
  display.clear();
  display.setFont(ArialMT_Plain_10);
  display.setTextAlignment(TEXT_ALIGN_LEFT);
  updateDisplay();
}

void updateDisplay() {
  display.clear();
  display.setFont(ArialMT_Plain_10);
  int bar_base_y = 2;
  int label_y_baseline = bar_base_y + 9;
  int bar_width_total = 11;

  // Top-Right: RX Signal Strength
  int rx_bar_start_x = display.width() - bar_width_total - 2;
  display.setTextAlignment(TEXT_ALIGN_RIGHT);
  display.drawString(rx_bar_start_x - 2, label_y_baseline, "RX:");
  int rx_bars = has_ever_received_pkt ? rssiToBars(last_rx_rssi) : 0;
  drawSignalBars(rx_bar_start_x, bar_base_y, rx_bars);

  // Top-Left: ACK Signal Strength
  bool show_ack_bars = false;
  float ack_rssi_to_display = -150.0;
  if (currentRole == TRANSMITTER && has_ever_received_ack && last_ack_rssi > -150.0) {
    ack_rssi_to_display = last_ack_rssi;
    show_ack_bars = true;
  } else if (currentRole == RECEIVER && remote_ack_rssi_known) {
    ack_rssi_to_display = remote_ack_rssi;
    show_ack_bars = true;
  }
  if (show_ack_bars) {
    display.setTextAlignment(TEXT_ALIGN_LEFT);
    int label_x = 2;
    display.drawString(label_x, label_y_baseline, "ACK:");
    int ack_bar_start_x = label_x + display.getStringWidth("ACK:") + 2;
    int ack_bars = rssiToBars(ack_rssi_to_display);
    drawSignalBars(ack_bar_start_x, bar_base_y, ack_bars);
  }

  // Role and Packet Counter
  display.setFont(ArialMT_Plain_24);
  display.setTextAlignment(TEXT_ALIGN_CENTER);
  String roleStr = currentRole == TRANSMITTER ? "TX" : "RX";
  display.drawString(64, 23, roleStr + ":" + String(packet_counter));

  // Previous Packet ACK Status
  display.setFont(ArialMT_Plain_16);
  uint32_t packet_num_for_ack_status = packet_counter > 0 ? packet_counter - 1 : 0;
  bool ack_status_is_valid = false;
  bool ack_status_to_display = false;
  if (currentRole == TRANSMITTER && packet_counter > 0) {
    ack_status_to_display = last_packet_acked_by_tx;
    ack_status_is_valid = has_ever_received_ack;
  } else if (currentRole == RECEIVER && packet_counter > 0 && remote_ack_status_known) {
    ack_status_to_display = remote_last_packet_acked;
    ack_status_is_valid = true;
  }
  int ack_status_y = display.height() - 20;
  if (ack_status_is_valid && packet_counter > 0) {
    String ackStatus = String(packet_num_for_ack_status) + (ack_status_to_display ? " Y" : " N");
    display.drawString(64, ack_status_y, ackStatus);
  } else if (packet_counter == 0) {
    display.drawString(64, ack_status_y, "Pkt:0 -");
  }

  // Sleep Countdown
  display.setFont(ArialMT_Plain_10);
  display.setTextAlignment(TEXT_ALIGN_CENTER);
  uint64_t time_remaining = SLEEP_TIMEOUT - (millis() - last_activity);
  if (time_remaining <= SLEEP_TIMEOUT) {
    uint32_t seconds_total = time_remaining / 1000;
    uint32_t minutes = seconds_total / 60;
    uint32_t seconds = seconds_total % 60;
    char buffer[16];
    snprintf(buffer, sizeof(buffer), "Sleep: %02u:%02u", minutes, seconds);
    display.drawString(64, display.height() - 10, buffer);
  }
  display.display();
}

void switchToRole(Role newRole) {
  currentRole = newRole;
  both.printf("Switched to %s\n", currentRole == TRANSMITTER ? "Transmitter" : "Receiver");
  waiting_for_ack = false;
  last_ack_rssi = -150.0;
  has_ever_received_ack = false;
  // Preserve remote_ack_rssi and remote_ack_rssi_known to maintain ACK bars
  radio.clearDio1Action();
  radio.setDio1Action(rx);
  RADIOLIB_OR_HALT(radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF));
  last_activity = millis();
  updateDisplay();
}

void loop() {
  heltec_loop();

  // Button Handling
  bool currentButtonState = digitalRead(BUTTON_PIN);
  if (currentButtonState != lastButtonState && millis() - lastButtonPress > DEBOUNCE_DELAY) {
    if (currentButtonState == LOW) { // Button pressed (active-low)
      Role newRole = (currentRole == TRANSMITTER) ? RECEIVER : TRANSMITTER;
      switchToRole(newRole);
      lastButtonPress = millis();
    }
    lastButtonState = currentButtonState;
  }

  if (millis() - last_countdown_update >= 1000) {
    updateDisplay();
    last_countdown_update = millis();
  }

  if (millis() - last_activity > SLEEP_TIMEOUT) {
    both.println("Entering deep sleep...");
    heltec_deep_sleep();
  }

  // Transmitter Logic
  if (currentRole == TRANSMITTER && !waiting_for_ack && millis() - last_tx_attempt >= TX_INTERVAL) {
    packet_counter++;
    last_sent_packet = packet_counter;
    String packet = "PKT:" + String(packet_counter);
    if (packet_counter > 1) {
      packet += ",ACK:" + String(last_packet_acked_by_tx ? 'Y' : 'N');
    }
    packet += ",ARSSI:" + String(last_ack_rssi, 0); // Always include ARSSI
    both.printf("TX -> [%s]\n", packet.c_str());
    radio.clearDio1Action();
    heltec_led(50);
    uint64_t tx_start_time = millis();
    int state = radio.transmit(packet);
    uint64_t tx_time = millis() - tx_start_time;
    heltec_led(0);
    last_tx_attempt = millis();
    if (state == RADIOLIB_ERR_NONE) {
      both.printf("TX OK (%lu ms)\n", tx_time);
      waiting_for_ack = true;
      last_ack_check = millis();
    } else {
      both.printf("TX fail code:(%i)\n", state);
      waiting_for_ack = false;
      last_packet_acked_by_tx = false;
      has_ever_received_ack = false;
      last_ack_rssi = -150.0;
    }
    radio.setDio1Action(rx);
    RADIOLIB_OR_HALT(radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF));
    updateDisplay();
    delay(50); // Small delay to allow RX to process
  }

  // ACK Timeout
  if (waiting_for_ack && millis() - last_ack_check > ACK_TIMEOUT) {
    both.printf("ACK timeout for PKT:%u\n", last_sent_packet);
    waiting_for_ack = false;
    last_packet_acked_by_tx = false;
    last_ack_rssi = -150.0;
    has_ever_received_ack = false;
    last_activity = millis();
    updateDisplay();
  }

  // Packet Reception Logic
  if (rxFlag) {
    last_activity = millis();
    rxFlag = false;
    float current_rssi = radio.getRSSI();
    float current_snr = radio.getSNR();
    int packetLen = radio.getPacketLength();
    if (packetLen > 0 && packetLen <= MAX_PACKET_LEN) {
      byte rxBuffer[MAX_PACKET_LEN];
      memset(rxBuffer, 0, sizeof(rxBuffer));
      int state = radio.readData(rxBuffer, packetLen);
      rxdata = "";
      for (int i = 0; i < packetLen; i++) {
        rxdata += (char)rxBuffer[i];
      }
      if (state == RADIOLIB_ERR_NONE) {
        last_rx_rssi = current_rssi;
        has_ever_received_pkt = true;
        both.printf("RX <- [%s] (RSSI:%.2f, SNR:%.2f)\n", rxdata.c_str(), last_rx_rssi, current_snr);
        if (currentRole == RECEIVER && rxdata.startsWith("PKT:")) {
          uint32_t received_packet_num = 0;
          remote_ack_status_known = false;
          remote_ack_rssi_known = false;
          int start = 4;
          int endPktNum = rxdata.indexOf(',', start);
          if (endPktNum == -1) endPktNum = rxdata.length();
          received_packet_num = rxdata.substring(start, endPktNum).toInt();
          if (endPktNum < rxdata.length()) {
            start = endPktNum + 1;
            if (rxdata.substring(start).startsWith("ACK:")) {
              start += 4;
              remote_last_packet_acked = (rxdata.charAt(start) == 'Y');
              remote_ack_status_known = true;
              start++;
              if (start < rxdata.length()) start++; // Skip comma
            }
            if (start < rxdata.length() && rxdata.substring(start).startsWith("ARSSI:")) {
              start += 6;
              int endArssi = rxdata.indexOf(',', start);
              if (endArssi == -1) endArssi = rxdata.length();
              float parsed_rssi = rxdata.substring(start, endArssi).toFloat();
              both.printf("RX parsed ARSSI: %.2f\n", parsed_rssi); // Debug log
              remote_ack_rssi = parsed_rssi;
              remote_ack_rssi_known = true;
            }
          }
          if (received_packet_num > packet_counter) {
            packet_counter = received_packet_num;
            String ack = "ACK:" + String(packet_counter) + ",RSSI:" + String(last_rx_rssi, 0);
            both.printf("RX -> [%s]\n", ack.c_str());
            radio.clearDio1Action();
            heltec_led(50);
            uint64_t tx_start_time = millis();
            int ack_tx_state = radio.transmit(ack);
            uint64_t tx_time = millis() - tx_start_time;
            heltec_led(0);
            if (ack_tx_state == RADIOLIB_ERR_NONE) {
              both.printf("ACK TX OK (%lu ms)\n", tx_time);
            } else {
              both.printf("ACK TX Fail code:(%i), retrying...\n", ack_tx_state);
              radio.clearDio1Action();
              heltec_led(50);
              ack_tx_state = radio.transmit(ack);
              tx_time = millis() - tx_start_time;
              heltec_led(0);
              if (ack_tx_state == RADIOLIB_ERR_NONE) {
                both.printf("ACK TX Retry OK (%lu ms)\n", tx_time);
              } else {
                both.printf("ACK TX Retry Fail code:(%i)\n", ack_tx_state);
              }
            }
            radio.setDio1Action(rx);
            RADIOLIB_OR_HALT(radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF));
          } else {
            both.printf("Ignoring old/repeated packet PKT:%u (current: %u)\n", received_packet_num, packet_counter);
          }
        } else if (currentRole == TRANSMITTER && waiting_for_ack && rxdata.startsWith("ACK:")) {
          uint32_t ack_num = 0;
          float ack_rssi = -150.0;
          bool parsed_rssi = false;
          int commaPos = rxdata.indexOf(',');
          if (commaPos != -1) {
            ack_num = rxdata.substring(4, commaPos).toInt();
            String rssiStrPart = rxdata.substring(commaPos + 1);
            if (rssiStrPart.startsWith("RSSI:")) {
              float parsed_rssi = rssiStrPart.substring(5).toFloat();
              both.printf("TX parsed RSSI: %.2f\n", parsed_rssi); // Debug log
              ack_rssi = parsed_rssi;
              parsed_rssi = true;
            }
          } else {
            ack_num = rxdata.substring(4).toInt();
          }
          if (ack_num == last_sent_packet) {
            both.printf("ACK received for PKT:%u", ack_num);
            if (parsed_rssi) {
              both.printf(" (Remote RSSI: %.2f)\n", ack_rssi);
              last_ack_rssi = ack_rssi;
              has_ever_received_ack = true;
            } else {
              both.println(" (RSSI not reported)");
              last_ack_rssi = -150.0;
              has_ever_received_ack = false;
            }
            last_packet_acked_by_tx = true;
            waiting_for_ack = false;
          } else {
            both.printf("Received stray ACK:%u (expected:%u)\n", ack_num, last_sent_packet);
          }
        }
      } else if (state == RADIOLIB_ERR_CRC_MISMATCH) {
        last_rx_rssi = current_rssi;
        has_ever_received_pkt = true;
        both.printf("RX CRC Error! (RSSI:%.2f, SNR:%.2f)\n", last_rx_rssi, current_snr);
      } else {
        both.printf("RX failed, code %i\n", state);
      }
    } else if (packetLen > MAX_PACKET_LEN) {
      both.printf("RX failed, packet too long: %d bytes\n", packetLen);
    }
    if (!waiting_for_ack) {
      radio.setDio1Action(rx);
      RADIOLIB_OR_HALT(radio.startReceive(RADIOLIB_SX126X_RX_TIMEOUT_INF));
    }
    updateDisplay();
  }
}