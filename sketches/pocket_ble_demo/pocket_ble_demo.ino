#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include "bee_sprite.h"
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

constexpr int TFT_CS = 10, TFT_DC = 9, TFT_RST = 8;
constexpr int TFT_MOSI = 11, TFT_SCLK = 12, TFT_BL = 7;
constexpr int JOY_VERTICAL = 5, JOY_HORIZONTAL = 6, JOY_SW = 4;
constexpr bool INVERT_HORIZONTAL = false; // Change if left/right is reversed.
constexpr int MOVE_THRESHOLD = 500, CENTER_THRESHOLD = 200;
constexpr uint16_t CREAM = 0xFF7A, INK = 0x4208, HONEY = 0xFE08;
constexpr uint16_t PAPER = 0xF7BB, SAGE = 0xB671, WHITE = 0xFFFF;
constexpr int PANEL_X = 14, PANEL_W = 212, ROW_H = 36, ROW_Y = 76;
constexpr int VISIBLE_ROWS = 4;
Adafruit_ST7789 display(&SPI, TFT_CS, TFT_DC, TFT_RST);
GFXcanvas16 strip(PANEL_W, ROW_H);
// The garden is cached once. The working region is reused for every frame.
constexpr int BEE_X = 50, BEE_Y = 52, BEE_W = 140, BEE_H = 132;
GFXcanvas16 beeBackground(BEE_W, BEE_H);
GFXcanvas16 beeFrame(BEE_W, BEE_H);

enum class BeeExpression { Idle, Blinking, Listening, Thinking, Happy, Sleeping };
BeeExpression expression = BeeExpression::Idle;
unsigned long lastMotion = 0, nextBlink = 0, blinkStart = 0;
bool blinking = false;
int motionStep = 0;
uint32_t animationFrames = 0, animationMaxUs = 0;
uint64_t animationTotalUs = 0;

struct Item { const char* id; const char* text; bool done; };
char phoneItem[16] = "Awaiting phone";
Item items[] = {
  {"phone-demo", phoneItem, false},
  {"demo-1", "Read the blog", false},
  {"demo-2", "Study Liquid AI", false},
  {"demo-3", "Test the joystick", false},
  {"demo-4", "Review agent notes", false},
  {"demo-5", "Sketch the enclosure", false},
  {"demo-6", "Plan a focus session", false}
};
constexpr int ITEM_COUNT = sizeof(items) / sizeof(items[0]);
int page = 0, selected = 0, firstVisible = 0;
int centerV = 0, centerH = 0;
bool stickReady = true;
bool rawButton = HIGH, stableButton = HIGH;
unsigned long buttonChangedAt = 0;
bool notice = false;
unsigned long noticeAt = 0;

const char* SERVICE_UUID = "cc4e0001-8c19-4c70-a82a-f5201117a902";
const char* WRITE_UUID = "cc4e0002-8c19-4c70-a82a-f5201117a902";
const char* NOTIFY_UUID = "cc4e0003-8c19-4c70-a82a-f5201117a902";
struct BleMessage { char text[21]; };
QueueHandle_t bleMessages = nullptr;
BLECharacteristic* bleNotify = nullptr;
portMUX_TYPE bleLock = portMUX_INITIALIZER_UNLOCKED;
bool bleConnected = false;

class PocketServerEvents : public BLEServerCallbacks {
  void onConnect(BLEServer*) override {
    portENTER_CRITICAL(&bleLock);
    bleConnected = true;
    portEXIT_CRITICAL(&bleLock);
  }
  void onDisconnect(BLEServer*) override {
    portENTER_CRITICAL(&bleLock);
    bleConnected = false;
    portEXIT_CRITICAL(&bleLock);
    BLEDevice::startAdvertising();
  }
};

class PocketInputEvents : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* characteristic) override {
    String value = characteristic->getValue();
    if (value.length() > 20 || value.length() == 0) return;
    BleMessage message = {};
    memcpy(message.text, value.c_str(), value.length());
    xQueueSend(bleMessages, &message, 0);
  }
};

void sendBle(const char* text) {
  portENTER_CRITICAL(&bleLock);
  bool connected = bleConnected;
  portEXIT_CRITICAL(&bleLock);
  if (connected && bleNotify) {
    bleNotify->setValue(text);
    bleNotify->notify();
  }
}

void startBle() {
  bleMessages = xQueueCreate(8, sizeof(BleMessage));
  if (!bleMessages) {
    Serial.println("BLE queue allocation failed");
    return;
  }
  BLEDevice::init("Pocket-Test");
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(new PocketServerEvents());
  BLEService* service = server->createService(SERVICE_UUID);
  BLECharacteristic* input = service->createCharacteristic(WRITE_UUID, BLECharacteristic::PROPERTY_WRITE);
  input->setCallbacks(new PocketInputEvents());
  bleNotify = service->createCharacteristic(NOTIFY_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  bleNotify->addDescriptor(new BLE2902());
  service->start();
  BLEAdvertising* advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(SERVICE_UUID);
  advertising->start();
}

void textAt(Adafruit_GFX& target, int x, int y, const char* text, int size = 1) {
  target.setTextSize(size);
  target.setTextColor(INK);
  target.setCursor(x, y);
  target.print(text);
}

void presentStrip(int y) {
  display.drawRGBBitmap(PANEL_X, y, strip.getBuffer(), PANEL_W, ROW_H);
}

void footer() {
  strip.fillScreen(CREAM);
  strip.drawFastHLine(0, 0, PANEL_W, INK);
  if (page == 0) {
    textAt(strip, 2, 8, notice ? "Demo capture requested" : "Press: capture request");
    textAt(strip, 2, 23, "Left/right: navigate");
  } else {
    textAt(strip, 2, 8, "Up/down: browse");
    textAt(strip, 2, 23, "Press: toggle  (DEMO)");
  }
  presentStrip(240);
}

void drawBee() {
  if (!beeBackground.getBuffer() || !beeFrame.getBuffer()) return;
  unsigned long started = micros();
  beeFrame.drawRGBBitmap(0, 0, beeBackground.getBuffer(), BEE_W, BEE_H);
  const int bob = (motionStep == 1 || motionStep == 3) ? -2 : (motionStep == 2 ? -4 : 0);
  const int x = 14, y = 10 + bob;
  beeFrame.drawRGBBitmap(x, y, beeSprite, beeMask, 112, 112);
  // The face crops use the same RGB565 format as the shared body.
  BeeExpression face = blinking ? BeeExpression::Blinking : expression;
  const uint16_t* overlay = nullptr;
  switch (face) {
    case BeeExpression::Blinking: overlay = bee_face_blinking; break;
    case BeeExpression::Listening: overlay = bee_face_listening; break;
    case BeeExpression::Thinking: overlay = bee_face_thinking; break;
    case BeeExpression::Happy: overlay = bee_face_happy; break;
    case BeeExpression::Sleeping: overlay = bee_face_sleeping; break;
    case BeeExpression::Idle: break;
  }
  if (overlay) beeFrame.drawRGBBitmap(x + 30, y + 40, overlay, 56, 24);
  if (face == BeeExpression::Thinking) {
    beeFrame.fillCircle(126, 24, 2, INK);
    beeFrame.fillCircle(132, 17, 3, INK);
  } else if (face == BeeExpression::Sleeping) {
    beeFrame.setCursor(124, 18); beeFrame.setTextColor(INK); beeFrame.setTextSize(1); beeFrame.print("z");
  } else if (face == BeeExpression::Happy) {
    beeFrame.drawFastHLine(128, 25, 7, HONEY);
    beeFrame.drawFastVLine(131, 22, 7, HONEY);
  }
  display.drawRGBBitmap(BEE_X, BEE_Y, beeFrame.getBuffer(), BEE_W, BEE_H);
  uint32_t elapsed = micros() - started;
  ++animationFrames;
  animationTotalUs += elapsed;
  if (elapsed > animationMaxUs) animationMaxUs = elapsed;
}

void animateBee(unsigned long now) {
  if (page != 0) return;
  bool changed = false;
  if (!blinking && expression == BeeExpression::Idle && now - nextBlink >= 4000) {
    blinking = true;
    blinkStart = now;
    changed = true;
  }
  if (blinking && now - blinkStart >= 160) {
    blinking = false;
    nextBlink = now;
    changed = true;
  }
  if (now - lastMotion >= 600) {
    lastMotion = now;
    motionStep = (motionStep + 1) % 4;
    changed = true;
  }
  if (changed) drawBee();
}

void reportStats() {
  Serial.printf("[memory] heap_free=%u heap_min=%u psram_total=%u psram_free=%u\n",
                ESP.getFreeHeap(), ESP.getMinFreeHeap(), ESP.getPsramSize(), ESP.getFreePsram());
  Serial.printf("[timing] frames=%lu mean_us=%lu max_us=%lu\n",
                (unsigned long)animationFrames,
                (unsigned long)(animationFrames ? animationTotalUs / animationFrames : 0),
                (unsigned long)animationMaxUs);
}

void drawCount() {
  int done = 0;
  for (const Item& item : items) if (item.done) ++done;
  strip.fillScreen(CREAM);
  char count[32];
  snprintf(count, sizeof(count), "%d of %d done", done, ITEM_COUNT);
  textAt(strip, 0, 8, count);
  presentStrip(41);
}

void drawRow(int row) {
  int index = firstVisible + row;
  strip.fillScreen(CREAM);
  if (index < ITEM_COUNT) {
    const Item& item = items[index];
    strip.fillRoundRect(0, 1, PANEL_W, ROW_H - 3, 5, index == selected ? HONEY : PAPER);
    strip.drawRect(10, 11, 14, 14, INK);
    if (item.done) {
      strip.drawLine(12, 17, 16, 21, INK);
      strip.drawLine(16, 21, 22, 13, INK);
    }
    textAt(strip, 32, 14, item.text);
    if (item.done) {
      int length = strlen(item.text) * 6;
      if (length > 174) length = 174;
      strip.drawFastHLine(32, 17, length, INK);
    }
  }
  presentStrip(ROW_Y + row * ROW_H);
}

void drawPage() {
  unsigned long started = micros();
  // Clear the content in strips before drawing the next page.
  for (int y = 0; y < 240; y += ROW_H) {
    strip.fillScreen(CREAM);
    int height = min(ROW_H, 240 - y);
    display.drawRGBBitmap(PANEL_X, y, strip.getBuffer(), PANEL_W, height);
  }
  textAt(display, 14, 12, page == 0 ? "POCKET" : "SCRATCHPAD", 2);
  textAt(display, 197, 16, "DEMO");
  if (page == 0) {
    drawBee();
    textAt(display, 48, 195, "Hello, human!", 2);
    textAt(display, 36, 220, "Your ideas, close by.");
  } else {
    drawCount();
    for (int i = 0; i < VISIBLE_ROWS; ++i) drawRow(i);
  }
  footer();
  Serial.printf("[timing] page_us=%lu\n", micros() - started);
}

void moveSelection(int direction) {
  int next = selected + direction;
  if (next < 0 || next >= ITEM_COUNT) return;
  unsigned long started = micros();
  int previous = selected, oldFirst = firstVisible;
  selected = next;
  if (selected < firstVisible) firstVisible = selected;
  if (selected >= firstVisible + VISIBLE_ROWS) firstVisible = selected - VISIBLE_ROWS + 1;
  if (firstVisible != oldFirst) {
    for (int i = 0; i < VISIBLE_ROWS; ++i) drawRow(i);
  } else {
    drawRow(previous - firstVisible);
    drawRow(selected - firstVisible);
  }
  Serial.printf("[timing] selection_us=%lu\n", micros() - started);
}

void handleBle() {
  if (!bleMessages) return;
  BleMessage message;
  if (xQueueReceive(bleMessages, &message, 0) != pdTRUE) return;
  if (strcmp(message.text, "PING") == 0) {
    sendBle("PONG");
    return;
  }
  if (strncmp(message.text, "ITEM:", 5) != 0 || message.text[5] == '\0') {
    sendBle("INVALID");
    return;
  }
  // This diagnostic accepts visible ASCII so the built-in font can render it.
  const char* text = message.text + 5;
  for (const char* p = text; *p; ++p) {
    if (*p < 32 || *p > 126) {
      sendBle("INVALID");
      return;
    }
  }
  strncpy(phoneItem, text, sizeof(phoneItem) - 1);
  phoneItem[sizeof(phoneItem) - 1] = '\0';
  items[0].done = false;
  if (page == 1) {
    drawCount();
    if (firstVisible == 0) drawRow(0);
  }
  sendBle("ITEM:OK");
}

void handleStick() {
  int vertical = analogRead(JOY_VERTICAL) - centerV;
  int horizontal = analogRead(JOY_HORIZONTAL) - centerH;
  if (INVERT_HORIZONTAL) horizontal = -horizontal;
  if (abs(vertical) < CENTER_THRESHOLD && abs(horizontal) < CENTER_THRESHOLD) stickReady = true;
  if (!stickReady || (abs(vertical) < MOVE_THRESHOLD && abs(horizontal) < MOVE_THRESHOLD)) return;
  stickReady = false;
  if (abs(horizontal) > abs(vertical) && abs(horizontal) >= MOVE_THRESHOLD) {
    page = 1 - page;
    notice = false;
    drawPage();
  } else if (page == 1 && abs(vertical) >= MOVE_THRESHOLD) {
    moveSelection(vertical > 0 ? -1 : 1);
  }
}

void handleButton(unsigned long now) {
  bool reading = digitalRead(JOY_SW);
  if (reading != rawButton) { rawButton = reading; buttonChangedAt = now; }
  if (rawButton != stableButton && now - buttonChangedAt >= 35) {
    stableButton = rawButton;
    if (stableButton == LOW) {
      if (page == 0) {
        Serial.println("{\"source\":\"joystick\",\"event\":\"capture.requested\",\"demo\":true}");
        notice = true; noticeAt = now; footer();
      } else {
        unsigned long started = micros();
        items[selected].done = !items[selected].done;
        drawRow(selected - firstVisible);
        drawCount();
        Serial.printf("[timing] toggle_us=%lu\n", micros() - started);
      }
    }
  }
  if (notice && now - noticeAt >= 2000) { notice = false; footer(); }
}

void setup() {
  Serial.begin(115200);
  pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, LOW);
  pinMode(JOY_VERTICAL, INPUT); pinMode(JOY_HORIZONTAL, INPUT);
  pinMode(JOY_SW, INPUT_PULLUP); analogReadResolution(12);
  SPI.begin(TFT_SCLK, -1, TFT_MOSI, TFT_CS);
  display.init(240, 280);
  display.setSPISpeed(20000000);
  display.setRotation(2);
  display.setTextWrap(false); strip.setTextWrap(false);
  beeBackground.fillScreen(CREAM);
  // A small ground shadow fits entirely inside the cached animation area.
  beeBackground.fillRoundRect(25, 119, 90, 8, 4, SAGE);
  long v = 0, h = 0;
  for (int i = 0; i < 40; ++i) {
    v += analogRead(JOY_VERTICAL); h += analogRead(JOY_HORIZONTAL); delay(10);
  }
  centerV = v / 40; centerH = h / 40;
  Serial.printf("Joystick center vertical=%d horizontal=%d\n", centerV, centerH);
  rawButton = stableButton = digitalRead(JOY_SW);
  display.fillScreen(CREAM);
  if (strip.getBuffer() && beeBackground.getBuffer() && beeFrame.getBuffer()) drawPage();
  else textAt(display, 14, 50, "Display buffer failed");
  digitalWrite(TFT_BL, HIGH);
  Serial.println("Send m for memory and animation timing statistics.");
  reportStats();
  startBle();
}

void loop() {
  handleBle();
  handleStick();
  handleButton(millis());
  animateBee(millis());
  if (Serial.available() && Serial.read() == 'm') reportStats();
}
