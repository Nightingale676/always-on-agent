#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include "landscape.h"

constexpr int TFT_CS = 10, TFT_DC = 9, TFT_RST = 8;
constexpr int TFT_MOSI = 11, TFT_SCLK = 12, TFT_BL = 7;
constexpr int ENC_CLK = 5, ENC_DT = 15, ENC_SW = 4;
constexpr bool REVERSE_ENCODER = false;
constexpr uint16_t INK = 0x3186, PAPER = 0xF79C, CREAM = 0xFF9A;
constexpr uint16_t SELECTED = 0xFEA9, MUTED = 0x632B;
constexpr unsigned long LONG_PRESS_MS = 800;

Adafruit_ST7789 display(&SPI, TFT_CS, TFT_DC, TFT_RST);
constexpr int CHARACTERS_PER_LINE = 14;
constexpr int VISIBLE_LINES = 10;
constexpr int LINE_HEIGHT = 20;
GFXcanvas16 row(212, LINE_HEIGHT);

constexpr int MAX_ITEMS = 20;
constexpr int MAX_TEXT = 120;
struct Entry { unsigned long id; char text[MAX_TEXT + 1]; bool done; };
Entry entries[MAX_ITEMS] = {};
Entry staging[MAX_ITEMS] = {};
int itemCount = 0, stagingCount = 0, expectedCount = 0;
bool syncing = false, itemOpen = false;
const char* SERVICE_UUID = "cc4e0001-8c19-4c70-a82a-f5201117a902";
const char* WRITE_UUID = "cc4e0002-8c19-4c70-a82a-f5201117a902";
const char* NOTIFY_UUID = "cc4e0003-8c19-4c70-a82a-f5201117a902";
struct Message { char text[21]; };
QueueHandle_t incoming = nullptr;
BLECharacteristic* notifications = nullptr;
portMUX_TYPE connectionLock = portMUX_INITIALIZER_UNLOCKED;
bool connected = false;
bool haveItem = false, pending = false, unconfirmed = false;
unsigned long itemId = 0, pendingSince = 0;
bool desiredDone = false;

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
  void onWrite(BLECharacteristic* input) override {
    String value = input->getValue();
    if (!value.length() || value.length() > 20 || !incoming) return;
    Message message = {};
    memcpy(message.text, value.c_str(), value.length());
    xQueueSend(incoming, &message, 0);
  }
};

bool isConnected() {
  portENTER_CRITICAL(&connectionLock);
  bool result = connected;
  portEXIT_CRITICAL(&connectionLock);
  return result;
}
int page = 0, selected = 0, scrollLine = 0;
uint8_t previousEncoder = 0;
int8_t encoderProgress = 0;
bool rawButton = HIGH, stableButton = HIGH, longHandled = false;
unsigned long buttonChanged = 0, pressedAt = 0;
bool captureNotice = false;
unsigned long captureAt = 0;

void text(Adafruit_GFX& target, int x, int y, const char* value, int size, uint16_t color) {
  target.setTextSize(size);
  target.setTextColor(color);
  target.setCursor(x, y);
  target.print(value);
}

void drawLandscape() {
  // The asset lives in flash; one scanline is copied to internal RAM at a time.
  uint16_t scanline[240];
  display.startWrite();
  display.setAddrWindow(0, 0, 240, 280);
  for (int y = 0; y < 280; ++y) {
    memcpy_P(scanline, landscape + y * 240, sizeof(scanline));
    display.writePixels(scanline, 240);
  }
  display.endWrite();
}

int nextLineLength(const char* value);

void drawHomeCard() {
  display.fillRoundRect(12, 181, 216, 84, 10, CREAM);
  text(display, 24, 190, "SCRATCHPAD", 1, MUTED);
  if (captureNotice) {
    text(display, 24, 210, "Capture demo", 2, INK);
    text(display, 24, 244, "Demo only", 1, MUTED);
    return;
  }
  if (!isConnected() || !haveItem) {
    text(display, 24, 210, "Connect laptop", 2, INK);
    return;
  }
  int next = -1;
  for (int i = 0; i < itemCount; ++i) {
    if (!entries[i].done) { next = i; break; }
  }
  if (next < 0) {
    text(display, 24, 210, "All caught up", 2, INK);
    return;
  }
  const char* cursor = entries[next].text;
  for (int line = 0; line < 2 && *cursor; ++line) {
    char label[CHARACTERS_PER_LINE + 1];
    int length = nextLineLength(cursor);
    memcpy(label, cursor, length);
    label[length] = '\0';
    text(display, 24, 204 + line * 18, label, 2, INK);
    cursor += length;
  }
  if (*cursor) text(display, 24, 244, "Full item in Scratchpad", 1, MUTED);
}

int nextLineLength(const char* value) {
  int remaining = strlen(value);
  if (remaining <= CHARACTERS_PER_LINE) return remaining;
  for (int i = CHARACTERS_PER_LINE - 1; i > 0; --i) {
    if (value[i] == ' ') return i + 1;
  }
  return CHARACTERS_PER_LINE;
}

int entryLineCount(int index) {
  const char* cursor = entries[index].text;
  int lines = 0;
  do {
    cursor += nextLineLength(cursor);
    ++lines;
  } while (*cursor);
  return lines;
}

int entryStartLine(int index) {
  int start = 0;
  for (int i = 0; i < index; ++i) start += entryLineCount(i);
  return start;
}

void drawList() {
  for (int visible = 0; visible < VISIBLE_LINES; ++visible) {
    int line = scrollLine + visible;
    int index = 0;
    while (index < itemCount && line >= entryLineCount(index)) {
      line -= entryLineCount(index);
      ++index;
    }
    row.fillScreen(CREAM);
    if (index < itemCount) {
      if (index == selected) row.fillRect(0, 0, 212, LINE_HEIGHT, SELECTED);
      if (line == 0) {
        row.drawRoundRect(9, 1, 17, 17, 3, INK);
        if (entries[index].done) {
          row.fillRoundRect(9, 1, 17, 17, 3, INK);
          row.drawLine(12, 9, 15, 12, CREAM);
          row.drawLine(15, 12, 23, 4, CREAM);
        }
      }
      const char* cursor = entries[index].text;
      for (int i = 0; i < line; ++i) cursor += nextLineLength(cursor);
      char label[CHARACTERS_PER_LINE + 1];
      int count = nextLineLength(cursor);
      memcpy(label, cursor, count);
      label[count] = '\0';
      text(row, 34, 2, label, 2, INK);
      if (entries[index].done) row.drawFastHLine(34, 9, count * 12, INK);
    }
    display.drawRGBBitmap(14, 64 + visible * LINE_HEIGHT, row.getBuffer(), 212, LINE_HEIGHT);
  }
  display.fillRect(14, 268, 212, 10, CREAM);
  text(display, 14, 268, syncing ? "Syncing..." : pending ? "Saving..." : unconfirmed ? "Not confirmed; retry" : isConnected() ? (haveItem ? (itemCount ? "Connected" : "No items yet") : "Waiting for laptop") : "Disconnected", 1, MUTED);
}

void drawPage() {
  if (page == 0) {
    drawLandscape();
    drawHomeCard();
  } else {
    display.fillScreen(CREAM);
    text(display, 14, 20, "Scratchpad", 2, INK);
    drawList();
  }
}

void moveSelection(int direction) {
  if (page == 0 || itemCount == 0 || syncing) return;
  int start = entryStartLine(selected);
  int end = start + entryLineCount(selected);
  if (direction > 0 && scrollLine + VISIBLE_LINES < end) {
    ++scrollLine;
  } else if (direction < 0 && scrollLine > start) {
    --scrollLine;
  } else {
    int next = selected + direction;
    if (next < 0 || next >= itemCount) return;
    selected = next;
    start = entryStartLine(selected);
    end = start + entryLineCount(selected);
    if (direction > 0 && end > scrollLine + VISIBLE_LINES) {
      scrollLine = entryLineCount(selected) > VISIBLE_LINES ? start : end - VISIBLE_LINES;
    } else if (direction < 0 && start < scrollLine) {
      scrollLine = entryLineCount(selected) > VISIBLE_LINES ? end - VISIBLE_LINES : start;
    }
  }
  drawList();
}

void readEncoder() {
  // Reject invalid two-bit jumps and wait for a complete quadrature cycle.
  static const int8_t transitions[16] = {
     0, -1,  1, 0,  1, 0, 0, -1,
    -1,  0,  0, 1,  0, 1, -1, 0
  };
  uint8_t state = (digitalRead(ENC_CLK) << 1) | digitalRead(ENC_DT);
  if (state == previousEncoder) return;
  if ((state ^ previousEncoder) == 3) encoderProgress = 0;
  else encoderProgress += transitions[(previousEncoder << 2) | state];
  previousEncoder = state;
  if (encoderProgress >= 4 || encoderProgress <= -4) {
    int direction = encoderProgress > 0 ? 1 : -1;
    encoderProgress = 0;
    moveSelection(REVERSE_ENCODER ? -direction : direction);
  }
}

void readButton(unsigned long now) {
  bool reading = digitalRead(ENC_SW);
  if (reading != rawButton) {
    rawButton = reading;
    buttonChanged = now;
  }
  if (rawButton != stableButton && now - buttonChanged >= 35) {
    stableButton = rawButton;
    if (stableButton == LOW) {
      pressedAt = now;
      longHandled = false;
    } else if (!longHandled) {
      if (page == 0) {
        page = 1;
        drawPage();
      } else if (isConnected() && haveItem && itemCount > 0 && !pending && !syncing && !unconfirmed) {
        desiredDone = !entries[selected].done;
        pending = true;
        unconfirmed = false;
        pendingSince = now;
        itemId = entries[selected].id;
        char command[21];
        snprintf(command, sizeof(command), "S:%lu:%d", itemId, desiredDone ? 1 : 0);
        notifications->setValue(command);
        notifications->notify();
        drawList();
      }
    }
  }
  if (stableButton == LOW && !longHandled && now - pressedAt >= LONG_PRESS_MS) {
    longHandled = true;
    if (page == 1) {
      page = 0;
      drawPage();
    } else {
      captureNotice = true;
      captureAt = now;
      drawHomeCard();
      Serial.println("{\"event\":\"capture.requested\",\"demo\":true}");
    }
  }
  if (captureNotice && now - captureAt >= 2000) {
    captureNotice = false;
    if (page == 0) drawHomeCard();
  }
}

void setupBle() {
  incoming = xQueueCreate(8, sizeof(Message));
  if (!incoming) return;
  BLEDevice::init("Pocket-Scratchpad");
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(new ServerEvents());
  BLEService* service = server->createService(SERVICE_UUID);
  BLECharacteristic* input = service->createCharacteristic(WRITE_UUID, BLECharacteristic::PROPERTY_WRITE);
  input->setCallbacks(new InputEvents());
  notifications = service->createCharacteristic(NOTIFY_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  notifications->addDescriptor(new BLE2902());
  service->start();
  BLEAdvertising* advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(SERVICE_UUID);
  advertising->start();
}

void handleBle(unsigned long now) {
  static bool lastConnected = false;
  bool currentConnected = isConnected();
  bool changed = currentConnected != lastConnected;
  if (!currentConnected && lastConnected) {
    if (pending) unconfirmed = true;
    pending = false;
    haveItem = false;
    syncing = false;
    itemOpen = false;
  }
  lastConnected = currentConnected;
  if (pending && now - pendingSince >= 5000) {
    pending = false;
    unconfirmed = true;
    if (currentConnected && notifications) {
      notifications->setValue("R");
      notifications->notify();
    }
    changed = true;
  }
  Message message;
  if (incoming && xQueueReceive(incoming, &message, 0) == pdTRUE && currentConnected) {
    unsigned long incomingId;
    int done;
    if (sscanf(message.text, "A:%lu:%d", &incomingId, &done) == 2 &&
               pending && incomingId == itemId && done == static_cast<int>(desiredDone)) {
      for (int i = 0; i < itemCount; ++i) {
        if (entries[i].id == itemId) entries[i].done = desiredDone;
      }
      pending = false;
      unconfirmed = false;
      changed = true;
    } else if (strncmp(message.text, "B:", 2) == 0) {
      char* end = nullptr;
      long count = strtol(message.text + 2, &end, 10);
      syncing = end != message.text + 2 && *end == '\0' && count >= 0 && count <= MAX_ITEMS;
      expectedCount = syncing ? count : 0;
      stagingCount = 0;
      itemOpen = false;
      changed = true;
      notifications->setValue(syncing ? "K" : "N");
      notifications->notify();
    } else if (syncing) {
      bool valid = false;
      if (sscanf(message.text, "I:%lu:%d", &incomingId, &done) == 2 &&
          !itemOpen && stagingCount < expectedCount && incomingId > 0 &&
          incomingId <= 999999 && (done == 0 || done == 1)) {
        staging[stagingCount] = {};
        staging[stagingCount].id = incomingId;
        staging[stagingCount].done = done;
        itemOpen = true;
        valid = true;
      } else if (strncmp(message.text, "T:", 2) == 0 && itemOpen) {
        size_t used = strlen(staging[stagingCount].text);
        size_t length = strlen(message.text + 2);
        if (length && used + length <= MAX_TEXT) {
          memcpy(staging[stagingCount].text + used, message.text + 2, length + 1);
          valid = true;
        }
      } else if (strcmp(message.text, "E") == 0 && itemOpen && staging[stagingCount].text[0]) {
        ++stagingCount;
        itemOpen = false;
        valid = true;
      } else if (strcmp(message.text, "Z") == 0 && !itemOpen && stagingCount == expectedCount) {
        memcpy(entries, staging, stagingCount * sizeof(Entry));
        itemCount = stagingCount;
        selected = itemCount ? min(selected, itemCount - 1) : 0;
        scrollLine = itemCount ? entryStartLine(selected) : 0;
        haveItem = true;
        syncing = false;
        unconfirmed = false;
        valid = true;
        changed = true;
      }
      if (!valid) {
        syncing = false;
        changed = true;
      }
      notifications->setValue(valid ? "K" : "N");
      notifications->notify();
    }
  }
  if (changed) {
    if (page == 1) drawList();
    else drawHomeCard();
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(ENC_CLK, INPUT_PULLUP);
  pinMode(ENC_DT, INPUT_PULLUP);
  pinMode(ENC_SW, INPUT_PULLUP);
  previousEncoder = (digitalRead(ENC_CLK) << 1) | digitalRead(ENC_DT);
  rawButton = stableButton = digitalRead(ENC_SW);
  pinMode(TFT_BL, OUTPUT);
  digitalWrite(TFT_BL, LOW);
  SPI.begin(TFT_SCLK, -1, TFT_MOSI, TFT_CS);
  display.init(240, 280);
  display.setSPISpeed(20000000);
  display.setRotation(2);
  display.setTextWrap(false);
  row.setTextWrap(false);
  if (row.getBuffer()) drawPage();
  else {
    display.fillScreen(CREAM);
    text(display, 14, 30, "Display buffer failed", 1, INK);
  }
  digitalWrite(TFT_BL, HIGH);
  setupBle();
}

void loop() {
  readEncoder();
  readButton(millis());
  handleBle(millis());
}
