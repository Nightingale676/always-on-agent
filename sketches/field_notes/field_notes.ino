#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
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

struct Entry { const char* text; bool done; };
Entry entries[] = {
  {"Read the blog", false},
  {"Study Liquid AI", false},
  {"Review notes", false},
  {"Sketch enclosure", false},
  {"Plan tomorrow", false}
};
constexpr int COUNT = sizeof(entries) / sizeof(entries[0]);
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

void drawHomeCard() {
  display.fillRoundRect(12, 181, 216, 84, 10, CREAM);
  text(display, 24, 193, "UP NEXT", 1, MUTED);
  text(display, 24, 210, captureNotice ? "Capture demo" : "Read the blog", 2, INK);
  text(display, 24, 240, captureNotice ? "Demo only" : "Example reminder", 1, MUTED);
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
    while (index < COUNT && line >= entryLineCount(index)) {
      line -= entryLineCount(index);
      ++index;
    }
    row.fillScreen(CREAM);
    if (index < COUNT) {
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
  if (page == 0) return;
  int start = entryStartLine(selected);
  int end = start + entryLineCount(selected);
  if (direction > 0 && scrollLine + VISIBLE_LINES < end) {
    ++scrollLine;
  } else if (direction < 0 && scrollLine > start) {
    --scrollLine;
  } else {
    int next = selected + direction;
    if (next < 0 || next >= COUNT) return;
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
      } else {
        entries[selected].done = !entries[selected].done;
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
}

void loop() {
  readEncoder();
  readButton(millis());
}
