/* CareMesh AI - SOS button implementation with simple debounce. */
#include "sos_button.h"
#include <Arduino.h>

namespace {
  int g_pin = -1;
  bool g_lastState = HIGH;
  unsigned long g_lastChangeMs = 0;
  const unsigned long DEBOUNCE_MS = 40;
}

namespace SosButton {

void begin(int pin) {
  g_pin = pin;
  pinMode(g_pin, INPUT_PULLUP);
  g_lastState = digitalRead(g_pin);
}

bool wasPressed() {
  if (g_pin < 0) return false;
  bool state = digitalRead(g_pin);
  bool pressed = false;
  if (state != g_lastState && millis() - g_lastChangeMs > DEBOUNCE_MS) {
    g_lastChangeMs = millis();
    g_lastState = state;
    // Button wired active-low with INPUT_PULLUP: pressed == LOW.
    pressed = (state == LOW);
  }
  return pressed;
}

}
