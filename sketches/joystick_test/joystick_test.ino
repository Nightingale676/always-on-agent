// Standalone joystick diagnostic. Upload Pocket again after testing.
constexpr int JOY_5 = 5;
constexpr int JOY_6 = 6;
constexpr int JOY_SW = 4;
unsigned long lastReading = 0;

void setup() {
  Serial.begin(115200);
  pinMode(JOY_5, INPUT);
  pinMode(JOY_6, INPUT);
  pinMode(JOY_SW, INPUT_PULLUP);
  analogReadResolution(12);
}

void loop() {
  unsigned long now = millis();
  if (now - lastReading >= 400) {
    lastReading = now;
    Serial.printf("GPIO5: %4d  GPIO6: %4d  Button: %s\n",
                  analogRead(JOY_5), analogRead(JOY_6),
                  digitalRead(JOY_SW) == LOW ? "pressed" : "released");
  }
}
