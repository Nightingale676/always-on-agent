#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

// Temporary diagnostic UUIDs. All messages are at most 20 UTF-8 bytes.
const char* SERVICE_UUID = "cc4e0001-8c19-4c70-a82a-f5201117a902";
const char* WRITE_UUID   = "cc4e0002-8c19-4c70-a82a-f5201117a902";
const char* NOTIFY_UUID  = "cc4e0003-8c19-4c70-a82a-f5201117a902";
constexpr int JOY_SW = 4;
Adafruit_ST7789 display(&SPI, 10, 9, 8);
BLECharacteristic* notification = nullptr;
QueueHandle_t messages;
portMUX_TYPE connectionLock = portMUX_INITIALIZER_UNLOCKED;
bool connected = false;

struct Message { char text[21]; };

class ServerEvents : public BLEServerCallbacks {
  void onConnect(BLEServer*) override {
    portENTER_CRITICAL(&connectionLock);
    connected = true;
    portEXIT_CRITICAL(&connectionLock);
  }
  void onDisconnect(BLEServer*) override {
    portENTER_CRITICAL(&connectionLock);
    connected = false;
    portEXIT_CRITICAL(&connectionLock);
    BLEDevice::startAdvertising();
  }
};

class InputEvents : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* characteristic) override {
    String value = characteristic->getValue();
    if (value.length() > 20) return;
    Message message = {};
    memcpy(message.text, value.c_str(), value.length());
    xQueueSend(messages, &message, 0);
  }
};

bool isConnected() {
  portENTER_CRITICAL(&connectionLock);
  bool result = connected;
  portEXIT_CRITICAL(&connectionLock);
  return result;
}

void sendMessage(const char* text) {
  if (!isConnected()) return;
  notification->setValue(text);
  notification->notify();
  Serial.printf("Sent: %s\n", text);
}

void setup() {
  Serial.begin(115200);
  pinMode(JOY_SW, INPUT_PULLUP);
  pinMode(7, OUTPUT);
  digitalWrite(7, HIGH);
  SPI.begin(12, -1, 11, 10);
  display.init(240, 280);
  display.setSPISpeed(20000000);
  display.setRotation(2);
  display.fillScreen(0xFF7A);
  display.setTextColor(0x4208);
  display.setTextSize(2);
  display.setCursor(15, 20);
  display.print("BLE TEST");
  display.setTextSize(1);
  display.setCursor(15, 55);
  display.print("Connect to Pocket-Test");
  display.setCursor(15, 75);
  display.print("Waiting for message...");

  messages = xQueueCreate(8, sizeof(Message));
  if (!messages) {
    Serial.println("Could not allocate message queue");
    display.setCursor(15, 100);
    display.print("Queue allocation failed");
    return;
  }
  BLEDevice::init("Pocket-Test");
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(new ServerEvents());
  BLEService* service = server->createService(SERVICE_UUID);
  BLECharacteristic* input = service->createCharacteristic(
      WRITE_UUID, BLECharacteristic::PROPERTY_WRITE);
  input->setCallbacks(new InputEvents());
  notification = service->createCharacteristic(
      NOTIFY_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  notification->addDescriptor(new BLE2902());
  service->start();
  BLEAdvertising* advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(SERVICE_UUID);
  advertising->start();
  Serial.println("Pocket-Test advertising");
}

void loop() {
  if (!messages) return;
  Message message;
  if (xQueueReceive(messages, &message, 0) == pdTRUE) {
    Serial.printf("Received: %s\n", message.text);
    display.fillRect(15, 105, 210, 32, 0xFF7A);
    display.setCursor(15, 105);
    display.setTextSize(1);
    display.print(message.text);
    if (strcmp(message.text, "PING") == 0) sendMessage("PONG");
  }
  static bool raw = HIGH, stable = HIGH;
  static unsigned long changed = 0;
  bool reading = digitalRead(JOY_SW);
  if (reading != raw) { raw = reading; changed = millis(); }
  if (raw != stable && millis() - changed >= 35) {
    stable = raw;
    if (stable == LOW) sendMessage("BUTTON");
  }
  delay(10);
}
