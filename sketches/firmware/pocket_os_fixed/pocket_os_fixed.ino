#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

constexpr int TFT_CS = 10, TFT_DC = 9, TFT_RST = 8;
constexpr int TFT_MOSI = 11, TFT_SCLK = 12, TFT_BL = 7;
constexpr int JOY_X = 5, JOY_Y = 6, JOY_SW = 4;

// Physical up/down is on JOY_Y with the current wiring.
constexpr bool SWAP_AXES = false;
constexpr bool INVERT_VERTICAL = false;
constexpr int MOVE_THRESHOLD = 500, CENTER_THRESHOLD = 200;

constexpr uint16_t CREAM = 0xFF7A, INK = 0x528C, SKY = 0xBEDB;
constexpr uint16_t PAPER = 0xE6F8, GRASS = 0xA5F3, MUTED = 0x528C;

constexpr int PANEL_X = 14, PANEL_W = 212;
constexpr int ROW_Y = 84, ROW_H = 38, VISIBLE_ROWS = 4;
constexpr int FOOTER_Y = 244;
constexpr unsigned long REQUEST_NOTICE_MS = 2000;

Adafruit_ST7789 screen(&SPI, TFT_CS, TFT_DC, TFT_RST);
GFXcanvas16 rowBuffer(PANEL_W, ROW_H);

struct Reminder {
  const char* title;
  const char* when;
};

constexpr Reminder reminders[] = {
  {"Read the blog", "Today 11:30 AM"},
  {"Study Liquid AI", "Today 2:00 PM"},
  {"Review notes", "Today 5:00 PM"},
  {"Water the plants", "Tomorrow 9:00 AM"},
  {"Test the joystick", "Tomorrow 10:00 AM"},
  {"Review agent traces", "Tomorrow 2:00 PM"},
  {"Sketch an enclosure", "Tomorrow 5:00 PM"}
};
constexpr int REMINDER_COUNT = sizeof(reminders) / sizeof(reminders[0]);

int selected = 0;
int firstVisible = 0;
int centerX = 0, centerY = 0;
bool stickReady = true;
bool rawButton = HIGH, stableButton = HIGH;
unsigned long buttonChangedAt = 0;
bool requestNotice = false;
unsigned long requestedAt = 0;

void label(Adafruit_GFX& target, int x, int y, const char* text,
           int size = 1, uint16_t color = INK) {
  target.setCursor(x, y);
  target.setTextSize(size);
  target.setTextColor(color);
  target.print(text);
}

void sendStrip(int y, int height) {
  // The strip is already composed. Keep the current image visible until
  // its replacement pixels arrive, with one contiguous SPI transfer.
  if (rowBuffer.getBuffer()) {
    screen.drawRGBBitmap(PANEL_X, y, rowBuffer.getBuffer(), PANEL_W, height);
  }
}

void drawHeader() {
  label(screen, 14, 12, "POCKET OS");
  label(screen, 202, 12, "DEMO");
  screen.fillRoundRect(PANEL_X, 29, PANEL_W, 34, 6, GRASS);
  label(screen, 23, 36, "NEXT REMINDER");
  label(screen, 23, 49, reminders[0].title);
  label(screen, 135, 49, reminders[0].when);
  label(screen, 14, 70, "UPCOMING");
}

void drawRow(int row) {
  const int index = firstVisible + row;
  const bool focused = index == selected;
  rowBuffer.fillScreen(CREAM);
  rowBuffer.fillRoundRect(0, 1, PANEL_W, ROW_H - 4, 5, focused ? SKY : PAPER);
  if (focused) {
    label(rowBuffer, 9, 9, ">");
  }
  label(rowBuffer, 23, 6, reminders[index].title);
  label(rowBuffer, 23, 20, reminders[index].when);
  sendStrip(ROW_Y + row * ROW_H, ROW_H);
}

void drawFooter() {
  char position[16];
  snprintf(position, sizeof(position), "%d/%d", selected + 1, REMINDER_COUNT);
  rowBuffer.fillScreen(CREAM);
  rowBuffer.drawFastHLine(0, 0, PANEL_W, MUTED);
  label(rowBuffer, 0, 9, requestNotice ? "Refresh requested" : "Up/down: browse");
  label(rowBuffer, 0, 22, "Press: request refresh");
  label(rowBuffer, 181, 9, position);
  sendStrip(FOOTER_Y, 32);
}

void moveSelection(int direction) {
  const int oldSelected = selected;
  const int oldFirst = firstVisible;
  const int next = selected + direction;
  if (next < 0 || next >= REMINDER_COUNT) {
    return;
  }

  selected = next;
  if (selected < firstVisible) {
    firstVisible = selected;
  } else if (selected >= firstVisible + VISIBLE_ROWS) {
    firstVisible = selected - VISIBLE_ROWS + 1;
  }

  if (firstVisible != oldFirst) {
    for (int row = 0; row < VISIBLE_ROWS; ++row) {
      drawRow(row);
    }
  } else {
    drawRow(oldSelected - firstVisible);
    drawRow(selected - firstVisible);
  }
  drawFooter();
}

void calibrateJoystick() {
  long x = 0, y = 0;
  for (int i = 0; i < 40; ++i) {
    x += analogRead(JOY_X);
    y += analogRead(JOY_Y);
    delay(5);
  }
  centerX = x / 40;
  centerY = y / 40;
}

void readStick() {
  const int dx = analogRead(JOY_X) - centerX;
  const int dy = analogRead(JOY_Y) - centerY;
  const int horizontal = SWAP_AXES ? dy : dx;
  int vertical = SWAP_AXES ? dx : dy;
  if (INVERT_VERTICAL) {
    vertical = -vertical;
  }

  if (abs(vertical) < CENTER_THRESHOLD && abs(horizontal) < CENTER_THRESHOLD) {
    stickReady = true;
  }
  if (!stickReady || (abs(vertical) < MOVE_THRESHOLD &&
                       abs(horizontal) < MOVE_THRESHOLD)) {
    return;
  }
  stickReady = false;
  if (abs(vertical) >= MOVE_THRESHOLD && abs(vertical) > abs(horizontal)) {
    moveSelection(vertical > 0 ? 1 : -1);
  }
}

void readButton(unsigned long now) {
  const bool reading = digitalRead(JOY_SW);
  if (reading != rawButton) {
    rawButton = reading;
    buttonChangedAt = now;
  }
  if (rawButton != stableButton && now - buttonChangedAt >= 35) {
    stableButton = rawButton;
    if (stableButton == LOW) {
      Serial.println("{\"source\":\"joystick\",\"event\":\"list_tasks\"}");
      requestNotice = true;
      requestedAt = now;
      drawFooter();
    }
  }
  if (requestNotice && now - requestedAt >= REQUEST_NOTICE_MS) {
    requestNotice = false;
    drawFooter();
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(TFT_BL, OUTPUT);
  digitalWrite(TFT_BL, LOW);
  pinMode(JOY_X, INPUT);
  pinMode(JOY_Y, INPUT);
  pinMode(JOY_SW, INPUT_PULLUP);
  analogReadResolution(12);

  SPI.begin(TFT_SCLK, -1, TFT_MOSI, TFT_CS);
  screen.init(240, 280);
  screen.setRotation(2);
  screen.setTextWrap(false);
  rowBuffer.setTextWrap(false);

  calibrateJoystick();
  rawButton = stableButton = digitalRead(JOY_SW);

  screen.fillScreen(CREAM);
  drawHeader();
  if (rowBuffer.getBuffer()) {
    for (int row = 0; row < VISIBLE_ROWS; ++row) {
      drawRow(row);
    }
    drawFooter();
  } else {
    label(screen, 14, 95, "Display buffer unavailable");
  }
  digitalWrite(TFT_BL, HIGH);
}

void loop() {
  readStick();
  readButton(millis());
  delay(8);
}
