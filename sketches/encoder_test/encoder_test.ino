// Rotary encoder diagnostic for Pocket. Upload Field Notes again afterward.
constexpr int ENCODER_CLK = 5;
constexpr int ENCODER_DT = 15;
constexpr int ENCODER_SW = 4;
unsigned long lastReport = 0;

void setup() {
  Serial.begin(115200);
  pinMode(ENCODER_CLK, INPUT_PULLUP);
  pinMode(ENCODER_DT, INPUT_PULLUP);
  pinMode(ENCODER_SW, INPUT_PULLUP);
}

void loop() {
  if (millis() - lastReport >= 200) {
    lastReport = millis();
    Serial.printf("CLK=%d DT=%d SW=%d (%s)\n",
                  digitalRead(ENCODER_CLK), digitalRead(ENCODER_DT),
                  digitalRead(ENCODER_SW),
                  digitalRead(ENCODER_SW) == LOW ? "pressed" : "released");
  }
}
