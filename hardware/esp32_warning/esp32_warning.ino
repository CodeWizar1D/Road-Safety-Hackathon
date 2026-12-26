// SafePhase advisory tabletop warning. No traffic or vehicle interfaces.
// Install ArduinoJson (6.x). Configure SAFE..._PIN values for the actual board.
#include <ArduinoJson.h>

#ifndef SAFEPHASE_LED_PIN
#error "Set SAFEPHASE_LED_PIN to the chosen low-current indicator GPIO."
#endif
#ifndef SAFEPHASE_BUZZER_PIN
#define SAFEPHASE_BUZZER_PIN -1  // Optional active buzzer; -1 disables it.
#endif

static const char *DEVICE_ID = "esp32-warning-01";
static const uint32_t SERIAL_BAUD = 115200;
static const uint32_t MAX_LEASE_MS = 5000;
static const uint32_t REPEAT_COOLDOWN_MS = 1000;
static const size_t LINE_CAPACITY = 512;
static const size_t RECENT_ID_COUNT = 16;

enum WarningState : uint8_t { STATE_CLEAR, STATE_LOW, STATE_MEDIUM, STATE_HIGH };
WarningState currentState = STATE_CLEAR;
uint32_t expiresAt = 0;
uint32_t lastStateChangeAt = 0;
char inputLine[LINE_CAPACITY];
size_t inputLength = 0;
bool inputOverflow = false;
String recentIds[RECENT_ID_COUNT];
size_t recentIndex = 0;

const char *stateName(WarningState state) {
  switch (state) {
    case STATE_LOW: return "LOW";
    case STATE_MEDIUM: return "MEDIUM";
    case STATE_HIGH: return "HIGH";
    default: return "CLEAR";
  }
}

bool parseState(const char *value, WarningState &state) {
  if (!value) return false;
  if (!strcmp(value, "LOW")) state = STATE_LOW;
  else if (!strcmp(value, "MEDIUM")) state = STATE_MEDIUM;
  else if (!strcmp(value, "HIGH")) state = STATE_HIGH;
  else if (!strcmp(value, "CLEAR")) state = STATE_CLEAR;
  else return false;
  return true;
}

void safeOutputsOff() {
  digitalWrite(SAFEPHASE_LED_PIN, LOW);
#if SAFEPHASE_BUZZER_PIN >= 0
  noTone(SAFEPHASE_BUZZER_PIN);
  digitalWrite(SAFEPHASE_BUZZER_PIN, LOW);
#endif
}

void setState(WarningState state, uint32_t durationMs) {
  currentState = state;
  lastStateChangeAt = millis();
  expiresAt = state == STATE_CLEAR ? 0 : lastStateChangeAt + durationMs;
  if (state == STATE_CLEAR) safeOutputsOff();
}

void acknowledge(const char *messageId, const char *status, const char *fault) {
  StaticJsonDocument<256> ack;
  ack["schema_version"] = "1.0";
  ack["message_id"] = messageId ? messageId : "";
  ack["device_id"] = DEVICE_ID;
  ack["status"] = status;
  ack["state"] = stateName(currentState);
  if (fault && fault[0]) ack["fault"] = fault;
  else ack["fault"] = nullptr;
  ack["device_uptime_ms"] = millis();
  serializeJson(ack, Serial);
  Serial.println();
}

bool isDuplicate(const String &messageId) {
  for (size_t i = 0; i < RECENT_ID_COUNT; i++) {
    if (recentIds[i].length() && recentIds[i] == messageId) return true;
  }
  recentIds[recentIndex] = messageId;
  recentIndex = (recentIndex + 1) % RECENT_ID_COUNT;
  return false;
}

void handleLine(const char *line) {
  StaticJsonDocument<384> command;
  DeserializationError error = deserializeJson(command, line);
  const char *messageId = command["message_id"] | "";
  if (error || command["schema_version"] != "1.0" || !messageId[0] || strlen(messageId) > 64) {
    acknowledge(messageId, "REJECTED", "INVALID_MESSAGE");
    return;
  }
  for (JsonPair field : command.as<JsonObject>()) {
    const char *key = field.key().c_str();
    if (strcmp(key, "schema_version") && strcmp(key, "message_id") && strcmp(key, "event_id") &&
        strcmp(key, "state") && strcmp(key, "duration_ms")) {
      acknowledge(messageId, "REJECTED", "UNKNOWN_FIELD");
      return;
    }
  }
  if (isDuplicate(String(messageId))) {
    acknowledge(messageId, "REJECTED", "DUPLICATE_MESSAGE_ID");
    return;
  }
  WarningState requested;
  const char *requestedText = command["state"] | "";
  JsonVariantConst durationValue = command["duration_ms"];
  if (!parseState(requestedText, requested) || !durationValue.is<uint32_t>()) {
    acknowledge(messageId, "REJECTED", "INVALID_STATE_OR_DURATION");
    return;
  }
  const uint32_t durationMs = durationValue.as<uint32_t>();
  if ((requested == STATE_CLEAR && durationMs != 0) ||
      (requested != STATE_CLEAR && (durationMs < 250 || durationMs > MAX_LEASE_MS))) {
    acknowledge(messageId, "REJECTED", "DURATION_OUT_OF_RANGE");
    return;
  }
  const uint32_t now = millis();
  if (requested != STATE_CLEAR && requested == currentState &&
      now - lastStateChangeAt < REPEAT_COOLDOWN_MS) {
    acknowledge(messageId, "REJECTED", "WARNING_COOLDOWN");
    return;
  }
  setState(requested, durationMs);
  acknowledge(messageId, requested == STATE_CLEAR ? "CLEARED" : "DISPLAY_ACTIVE", nullptr);
}

void updateOutputs() {
  const uint32_t now = millis();
  if (currentState != STATE_CLEAR && (int32_t)(now - expiresAt) >= 0) {
    setState(STATE_CLEAR, 0);  // Lease expired / communication stopped: safe outputs off.
  }
  bool ledOn = false;
  if (currentState == STATE_HIGH) ledOn = true;
  else if (currentState == STATE_MEDIUM) ledOn = (now % 500) < 250;
  else if (currentState == STATE_LOW) ledOn = (now % 1200) < 150;
  digitalWrite(SAFEPHASE_LED_PIN, ledOn ? HIGH : LOW);
#if SAFEPHASE_BUZZER_PIN >= 0
  if (currentState == STATE_HIGH && (now % 600) < 200) tone(SAFEPHASE_BUZZER_PIN, 1800);
  else noTone(SAFEPHASE_BUZZER_PIN);
#endif
}

void setup() {
  pinMode(SAFEPHASE_LED_PIN, OUTPUT);
  safeOutputsOff();
#if SAFEPHASE_BUZZER_PIN >= 0
  pinMode(SAFEPHASE_BUZZER_PIN, OUTPUT);
#endif
  Serial.begin(SERIAL_BAUD);
  setState(STATE_CLEAR, 0);
}

void loop() {
  while (Serial.available() > 0) {
    const char c = (char)Serial.read();
    if (c == '\n') {
      if (inputOverflow) acknowledge("", "REJECTED", "MESSAGE_TOO_LONG");
      else {
        inputLine[inputLength] = '\0';
        if (inputLength) handleLine(inputLine);
      }
      inputLength = 0;
      inputOverflow = false;
    } else if (c != '\r') {
      if (inputLength + 1 >= LINE_CAPACITY) inputOverflow = true;
      else if (!inputOverflow) inputLine[inputLength++] = c;
    }
  }
  updateOutputs();
  delay(5);
}
