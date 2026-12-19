/*
  SoilSense – Soil pH and NPK Tester
  EVS Project – BMS Institute of Technology and Management (2026-27)
  "SoilSense: Low-Cost Sensor Testing of Soil pH and NPK"

  Hardware
    - Arduino Uno
    - Analog soil pH sensor module      -> A0
    - RS485 soil NPK sensor (Modbus RTU, e.g. JXCT type)
        via MAX485 RS485 module:
          RO -> D2   (SoftwareSerial RX)
          DI -> D3   (SoftwareSerial TX)
          DE + RE (tied together) -> D7
          A/B -> sensor A/B (yellow/blue on most JXCT probes)
        Sensor power: 9-24 V DC (NOT the Arduino 5 V pin); share GND.
    - 16x2 LCD with I2C backpack (address 0x27, try 0x3F if blank)
          SDA -> A4, SCL -> A5

  Libraries (Arduino IDE > Library Manager)
    - LiquidCrystal I2C  (Frank de Brabander)
    - SoftwareSerial     (built in)

  Serial Monitor: 9600 baud, line ending "Newline".
    Every reading is printed as one CSV line:
      site,sample,ph,nitrogen_mgkg,phosphorus_mgkg,potassium_mgkg
    Commands:
      site <name>   change the current site label (e.g. "site S1-Rice")
      read          take one averaged reading now
      auto on|off   toggle automatic readings every READ_INTERVAL_MS
      cal           print raw pH voltage (for calibration)
*/

#include <SoftwareSerial.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// ---------------- Pins ----------------
const uint8_t PH_PIN      = A0;
const uint8_t RS485_RX    = 2;
const uint8_t RS485_TX    = 3;
const uint8_t RS485_DE_RE = 7;

// ---------------- Settings ----------------
const long     NPK_BAUD          = 9600;   // many JXCT probes ship at 9600; some at 4800
const uint8_t  NPK_ADDR          = 0x01;   // Modbus slave address
const uint16_t REG_NITROGEN      = 0x001E;
const uint16_t REG_PHOSPHORUS    = 0x001F;
const uint16_t REG_POTASSIUM     = 0x0020;
const uint8_t  SAMPLES_PER_READ  = 5;      // readings averaged into one result
const unsigned long READ_INTERVAL_MS = 5000;

// pH calibration: pH = PH_SLOPE * voltage + PH_OFFSET
// Do a two-point calibration with pH 4.00 and pH 6.86 (or 7.00) buffer:
//   1. type "cal" with the probe in each buffer and note the voltage
//   2. slope  = (pH2 - pH1) / (V2 - V1)
//   3. offset = pH1 - slope * V1
float PH_SLOPE  = -5.70;
float PH_OFFSET = 21.34;

// ---------------- Globals ----------------
SoftwareSerial rs485(RS485_RX, RS485_TX);
LiquidCrystal_I2C lcd(0x27, 16, 2);

String   siteName    = "S1";
uint16_t sampleNo    = 0;
bool     autoMode    = true;
unsigned long lastRead = 0;

// ---------------- Modbus helpers ----------------
uint16_t modbusCRC(const uint8_t *buf, uint8_t len) {
  uint16_t crc = 0xFFFF;
  for (uint8_t i = 0; i < len; i++) {
    crc ^= buf[i];
    for (uint8_t b = 0; b < 8; b++) {
      if (crc & 0x0001) crc = (crc >> 1) ^ 0xA001;
      else              crc >>= 1;
    }
  }
  return crc;
}

// Reads one holding register. Returns -1 on timeout / bad CRC.
long readRegister(uint16_t reg) {
  uint8_t req[8] = { NPK_ADDR, 0x03, (uint8_t)(reg >> 8), (uint8_t)(reg & 0xFF), 0x00, 0x01, 0, 0 };
  uint16_t crc = modbusCRC(req, 6);
  req[6] = crc & 0xFF;
  req[7] = crc >> 8;

  while (rs485.available()) rs485.read();      // clear stale bytes

  digitalWrite(RS485_DE_RE, HIGH);              // transmit
  delay(2);
  rs485.write(req, sizeof(req));
  rs485.flush();
  digitalWrite(RS485_DE_RE, LOW);               // receive

  uint8_t resp[7];
  uint8_t n = 0;
  unsigned long start = millis();
  while (n < 7 && millis() - start < 300) {
    if (rs485.available()) resp[n++] = rs485.read();
  }
  if (n < 7 || resp[0] != NPK_ADDR || resp[1] != 0x03) return -1;

  uint16_t got = resp[5] | (resp[6] << 8);
  if (got != modbusCRC(resp, 5)) return -1;

  return ((uint16_t)resp[3] << 8) | resp[4];    // value in mg/kg
}

// ---------------- pH ----------------
float readPhVoltage() {
  long sum = 0;
  for (uint8_t i = 0; i < 20; i++) {
    sum += analogRead(PH_PIN);
    delay(10);
  }
  return (sum / 20.0) * 5.0 / 1023.0;
}

float voltageToPh(float v) {
  float ph = PH_SLOPE * v + PH_OFFSET;
  return constrain(ph, 0.0, 14.0);
}

// ---------------- One averaged reading ----------------
void takeReading() {
  float phSum = 0;
  long  nSum = 0, pSum = 0, kSum = 0;
  uint8_t npkOk = 0;

  lcd.clear();
  lcd.print("Reading ");
  lcd.print(siteName);

  for (uint8_t i = 0; i < SAMPLES_PER_READ; i++) {
    phSum += voltageToPh(readPhVoltage());

    long n = readRegister(REG_NITROGEN);   delay(50);
    long p = readRegister(REG_PHOSPHORUS); delay(50);
    long k = readRegister(REG_POTASSIUM);  delay(50);
    if (n >= 0 && p >= 0 && k >= 0) {
      nSum += n; pSum += p; kSum += k;
      npkOk++;
    }
    lcd.setCursor(i, 1);
    lcd.print('.');
    delay(200);
  }

  sampleNo++;
  float ph = phSum / SAMPLES_PER_READ;

  // CSV line for the logger / Excel
  Serial.print(siteName);  Serial.print(',');
  Serial.print(sampleNo);  Serial.print(',');
  Serial.print(ph, 2);     Serial.print(',');
  if (npkOk > 0) {
    Serial.print(nSum / npkOk); Serial.print(',');
    Serial.print(pSum / npkOk); Serial.print(',');
    Serial.println(kSum / npkOk);
  } else {
    Serial.println(",,");                       // NPK sensor not answering
  }

  // LCD:  "S1 #3  pH 6.42"
  //       "N45 P18 K110"
  lcd.clear();
  lcd.print(siteName.substring(0, 5));
  lcd.print(" #");
  lcd.print(sampleNo);
  lcd.setCursor(8, 0);
  lcd.print("pH");
  lcd.print(ph, 2);
  lcd.setCursor(0, 1);
  if (npkOk > 0) {
    lcd.print("N"); lcd.print(nSum / npkOk);
    lcd.print(" P"); lcd.print(pSum / npkOk);
    lcd.print(" K"); lcd.print(kSum / npkOk);
  } else {
    lcd.print("NPK: no reply");
  }
}

// ---------------- Serial commands ----------------
void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.startsWith("site ")) {
    siteName = cmd.substring(5);
    siteName.trim();
    siteName.replace(",", " ");                 // keep CSV valid
    sampleNo = 0;
    Serial.print("# site set to ");
    Serial.println(siteName);
  } else if (cmd == "read") {
    takeReading();
  } else if (cmd == "auto on") {
    autoMode = true;
    Serial.println("# auto mode on");
  } else if (cmd == "auto off") {
    autoMode = false;
    Serial.println("# auto mode off");
  } else if (cmd == "cal") {
    float v = readPhVoltage();
    Serial.print("# pH voltage = ");
    Serial.print(v, 3);
    Serial.print(" V  -> pH ");
    Serial.println(voltageToPh(v), 2);
  } else if (cmd.length()) {
    Serial.println("# commands: site <name> | read | auto on | auto off | cal");
  }
}

// ---------------- Setup / loop ----------------
void setup() {
  Serial.begin(9600);
  rs485.begin(NPK_BAUD);
  pinMode(RS485_DE_RE, OUTPUT);
  digitalWrite(RS485_DE_RE, LOW);

  lcd.init();
  lcd.backlight();
  lcd.print("SoilSense");
  lcd.setCursor(0, 1);
  lcd.print("Soil pH + NPK");
  delay(1500);

  Serial.println("# SoilSense soil pH + NPK tester ready");
  Serial.println("site,sample,ph,nitrogen_mgkg,phosphorus_mgkg,potassium_mgkg");
}

void loop() {
  if (Serial.available()) {
    handleCommand(Serial.readStringUntil('\n'));
  }
  if (autoMode && millis() - lastRead >= READ_INTERVAL_MS) {
    lastRead = millis();
    takeReading();
  }
}
