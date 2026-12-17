#include <Wire.h>

// ----- Pins -----
const int STEP_L = 25, DIR_L = 26;
const int STEP_R = 32, DIR_R = 33;
const int MPU = 0x68;

// ----- PID settings (balanced in the 3D simulation; tune again on the real robot) -----
float Kp = 200.0;    // reacts to how far it's tilted
float Ki = 3000.0;   // needed to stay up: makes the wheels speed up under a lean
float Kd = 10.0;     // damps wobble (uses tilt speed)
float Kv = 8.0;      // "stay in place": degrees of lean per m/s of drift
float Kvi = 8.0;     // extra lean that builds up while it keeps drifting (slopes)
float setpoint = 0.0;   // angle where the robot is perfectly upright

const float MAX_SPEED = 6000;  // steps per second
// Both A4988 drivers must be on 1/8 step: MS1 and MS2 to 3V3, MS3 to GND
const float METRES_PER_STEP = 2 * PI * 0.046 / (200 * 8);

float angle = 0, gyroRate = 0, integral = 0;
float gyroBias = 0;                // what the gyro reads while the robot is still
float trim = 0;                    // built-up lean, degrees
float speed = 0, wheelSpeed = 0;   // wheelSpeed: smoothed, in m/s
unsigned long lastCtrl = 0, lastPrint = 0;

void readIMU(float dt) {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);                 // start at accelerometer data
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, 14);
  int16_t ax = Wire.read() << 8 | Wire.read();
  int16_t ay = Wire.read() << 8 | Wire.read();
  int16_t az = Wire.read() << 8 | Wire.read();
  Wire.read(); Wire.read();         // skip temperature
  int16_t gx = Wire.read() << 8 | Wire.read();
  Wire.read(); Wire.read(); Wire.read(); Wire.read();  // skip gy, gz

  float accAngle = atan2((float)ay, (float)az) * 180.0 / PI;  // tilt from gravity
  gyroRate = gx / 131.0 - gyroBias;                           // degrees per second

  // Complementary filter: trust the gyro short-term, the accelerometer long-term
  angle = 0.98 * (angle + gyroRate * dt) + 0.02 * accAngle;
}

// One raw gyro reading (x axis), in degrees per second
float readGyroX() {
  Wire.beginTransmission(MPU);
  Wire.write(0x43);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, 2);
  int16_t gx = Wire.read() << 8 | Wire.read();
  return gx / 131.0;
}

// Keep the robot still: average the gyro to find its error. Starts again if it was moved.
void calibrateGyro() {
  Serial.println("Calibrating gyro, keep still...");
  while (true) {
    float sum = 0, lowest = 1000, highest = -1000;
    for (int i = 0; i < 500; i++) {
      float r = readGyroX();
      sum += r;
      lowest = min(lowest, r);
      highest = max(highest, r);
      delay(2);
    }
    if (highest - lowest < 5) {
      gyroBias = sum / 500;
      break;
    }
    Serial.println("Moved, trying again");
  }
  Serial.print("Gyro bias: ");
  Serial.println(gyroBias, 2);
}

// The ESP32's PWM hardware makes the step pulses, so reading the sensor can't stall the motors
void startStepPin(int pin, int channel) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(pin, 1000, 10);
#else
  ledcSetup(channel, 1000, 10);
  ledcAttachPin(pin, channel);
#endif
}

void setStepRate(int pin, int channel, float stepsPerSecond) {
  uint32_t hz = stepsPerSecond > 5 ? (uint32_t)stepsPerSecond : 0;  // 0 = stopped
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWriteTone(pin, hz);
#else
  ledcWriteTone(channel, hz);
#endif
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  Wire.setClock(400000);
  Wire.beginTransmission(MPU);
  Wire.write(0x6B); Wire.write(0);  // wake up the MPU6050
  Wire.endTransmission();

  pinMode(DIR_L, OUTPUT); pinMode(DIR_R, OUTPUT);
  startStepPin(STEP_L, 0);
  startStepPin(STEP_R, 2);   // channel 2 has its own timer
  calibrateGyro();
  lastCtrl = micros();               // so the first time step isn't huge
  Serial.println("Balance bot ready");
}

void loop() {
  unsigned long now = micros();

  // ---- Control loop: 200 times per second ----
  if (now - lastCtrl >= 5000) {
    float dt = (now - lastCtrl) / 1e6;
    lastCtrl = now;
    readIMU(dt);

    // If it's drifting, lean slightly the other way
    wheelSpeed += 0.05 * (speed * METRES_PER_STEP - wheelSpeed);
    trim = constrain(trim - Kvi * wheelSpeed * dt, -10.0, 10.0);
    float lean = constrain(-Kv * wheelSpeed + trim, -12.0, 12.0);

    float error = angle - setpoint - lean;
    if (abs(error) > 45) {            // fell over: stop motors
      speed = 0; integral = 0; trim = 0;
    } else {
      integral += error * dt;
      if (Ki > 0) integral = constrain(integral, -MAX_SPEED / Ki, MAX_SPEED / Ki);
      speed = Kp * error + Ki * integral + Kd * gyroRate;
      speed = constrain(speed, -MAX_SPEED, MAX_SPEED);
    }
    digitalWrite(DIR_L, speed > 0 ? HIGH : LOW);
    digitalWrite(DIR_R, speed > 0 ? LOW : HIGH);   // right motor is mirrored
    setStepRate(STEP_L, 0, abs(speed));
    setStepRate(STEP_R, 2, abs(speed));
  }

  // ---- Print status 10 times per second ----
  if (millis() - lastPrint > 100) {
    lastPrint = millis();
    Serial.print("Angle: "); Serial.print(angle, 1);
    Serial.print("  Speed: "); Serial.println(speed, 0);
  }
}
