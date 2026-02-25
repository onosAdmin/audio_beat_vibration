#include <HardwareSerial.h>

const int motorPin = 2;  // GPIO2 for motor PWM

void setup() {
  Serial.begin(115200);
  pinMode(motorPin, OUTPUT);
  ledcSetup(0, 1000, 8);  // Channel 0, 1kHz, 8-bit (0-255)
  ledcAttachPin(motorPin, 0);
}

void loop() {
  if (Serial.available()) {
    int intensity = Serial.read();
    if (intensity >= 0 && intensity <= 255) {
      ledcWrite(0, intensity);
    }
  }
  delay(10);
}
