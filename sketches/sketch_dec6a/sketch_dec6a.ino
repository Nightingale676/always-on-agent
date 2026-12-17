#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

#define TFT_CS 10
#define TFT_DC 9
#define TFT_RST 8
#define TFT_MOSI 11
#define TFT_SCLK 12
#define TFT_BL 7

#define JOY_X 5
#define JOY_Y 6
#define JOY_SW 4

// Set this to match the physical orientation of your joystick module.
// The current wiring previously used SWAP_AXES=true, so keep that default.
const bool SWAP_AXES = true;
const bool INVERT_HORIZONTAL = false;
const bool INVERT_VERTICAL = false;

const int MOVE_THRESHOLD = 500;
const int CENTER_THRESHOLD = 200;

Adafruit_ST7789 tft(TFT_CS, TFT_DC, TFT_MOSI, TFT_SCLK, TFT_RST);

#define CREAM 0xFF7A
#define INK 0x528C
#define SKY 0xBEDB
#define GRASS 0xA5F3
#define DARKGRASS 0x854F
#define SUN 0xFF34
#define PINK 0xD4D5
#define LAVENDER 0xC5DD
#define PAPER 0xE6F8
#define MUTED 0x8C10

int page = 0;
int taskIndex = 0;
int centerX = 2048;
int centerY = 2048;
bool horizontalReady = true;
bool verticalReady = true;
bool awake = false;
bool blink = false;
bool lastButton = HIGH;
unsigned long lastPress = 0;
unsigned long lastBlink = 0;
unsigned long blinkStart = 0;

const char* tabs[] = {"Home", "Tasks", "Memory", "Status"};
const char* events[] = {"voice_trigger", "list_tasks", "view_memory", "agent_status"};
const char* tasks[] = {
  "Study Liquid AI",
  "Test joystick input",
  "Build TFT prototype",
  "Connect phone agent",
  "Design enclosure"
};
const int TASK_COUNT = sizeof(tasks) / sizeof(tasks[0]);

const char* sprite[] = {
  "001100001100", "011110011110", "011111111110", "011111111110",
  "111111111111", "111111111111", "111111111111", "111111111111",
  "111111111111", "111111111111", "011111111110", "001111111100",
  "001110011100", "001100001100"
};

void textAt(int x, int y, const char* s, int size, uint16_t color) {
  tft.setCursor(x, y);
  tft.setTextSize(size);
  tft.setTextColor(color);
  tft.print(s);
}

void centerText(int y, const char* s, int size, uint16_t color) {
  int width = strlen(s) * 6 * size;
  textAt((240 - width) / 2, y, s, size, color);
}

void cloud(int x, int y) {
  tft.fillRect(x, y + 5, 32, 9, CREAM);
  tft.fillRect(x + 7, y, 17, 18, CREAM);
}

// The eye background is supplied by drawHome. This lets blink redraw only the
// eye rectangles instead of repainting the whole display.
uint16_t skyColor = SKY;

void drawEyes() {
  int eyeHeight = blink ? 2 : (awake ? 12 : 8);
  int eyeY = 105 + (12 - eyeHeight) / 2;
  tft.fillRect(96, 103, 6, 16, CREAM);
  tft.fillRect(132, 103, 6, 16, CREAM);
  tft.fillRect(96, eyeY, 6, eyeHeight, INK);
  tft.fillRect(132, eyeY, 6, eyeHeight, INK);