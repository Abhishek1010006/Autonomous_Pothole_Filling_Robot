#include <Servo.h>

// ============================================================================
// Autonomous Pothole Filling Robot - Arduino Nano Motor & Hopper Firmware
// Hardware:
//   - Arduino Nano (ATmega328P) connected via USB to Jetson Nano (9600 baud)
//   - 2x BTS7960 (IBT-2 / drv-1012) H-Bridge Motor Drivers (R_EN & L_EN -> 5V)
//   - 1x Hopper Gate Servo on D9 (powered via external 5V XL4016 buck rail)
// ============================================================================

// --------------------
// Pin Definitions
// --------------------
#define SERVO_PIN   9

#define RIGHT_RPWM  5
#define RIGHT_LPWM  6

#define LEFT_RPWM   11
#define LEFT_LPWM   3

// --------------------
// Tuning Parameters
// --------------------
const int SPEED_FAST = 220;          // Straight drive PWM (0-255)
const int SPEED_SLOW = 160;          // Inner wheel PWM during slight turn

const int SERVO_CLOSED_ANGLE = 0;
const int SERVO_OPEN_ANGLE   = 180;

// Timing for potholeAction() — keep total < FILL_COOLDOWN (8.0s on Jetson).
// Default total: 400 + 2500 + 400 + 3000 = 6300 ms (~6.3 s).
// Set ALIGN_CRAWL_MS to 0 for bench testing or if camera aligns directly over hopper.
const unsigned long SETTLE_DELAY_MS = 400;
const unsigned long ALIGN_CRAWL_MS  = 2500;
const unsigned long FILL_OPEN_MS    = 3000;

Servo myServo;

// --------------------
// Motor Control Helpers
// --------------------
void stopMotor()
{
  analogWrite(LEFT_RPWM, 0);
  analogWrite(LEFT_LPWM, 0);

  analogWrite(RIGHT_RPWM, 0);
  analogWrite(RIGHT_LPWM, 0);
}

void forward()
{
  analogWrite(LEFT_RPWM, SPEED_FAST);
  analogWrite(LEFT_LPWM, 0);

  analogWrite(RIGHT_RPWM, SPEED_FAST);
  analogWrite(RIGHT_LPWM, 0);
}

void backward()
{
  analogWrite(LEFT_RPWM, 0);
  analogWrite(LEFT_LPWM, SPEED_FAST);

  analogWrite(RIGHT_RPWM, 0);
  analogWrite(RIGHT_LPWM, SPEED_FAST);
}

void slightLeft()
{
  // Slow left wheels, keep right wheels fast -> turns left
  analogWrite(LEFT_RPWM, SPEED_SLOW);
  analogWrite(LEFT_LPWM, 0);

  analogWrite(RIGHT_RPWM, SPEED_FAST);
  analogWrite(RIGHT_LPWM, 0);
}

void slightRight()
{
  // Keep left wheels fast, slow right wheels -> turns right
  analogWrite(LEFT_RPWM, SPEED_FAST);
  analogWrite(LEFT_LPWM, 0);

  analogWrite(RIGHT_RPWM, SPEED_SLOW);
  analogWrite(RIGHT_LPWM, 0);
}

// --------------------
// Demo Sequence (Command 'T')
// --------------------
void demoSequence()
{
  forward();
  delay(1500);

  slightLeft();
  delay(1500);

  stopMotor();
  delay(1500);

  slightRight();
  delay(3000);

  backward();
  delay(1500);

  stopMotor();
}

// --------------------
// Pothole Filling Routine (Command 'P')
// --------------------
void potholeAction()
{
  // 1. Stop and settle after visual trigger
  stopMotor();
  delay(SETTLE_DELAY_MS);

  // 2. Crawl forward so the hopper sits directly above the pothole
  if (ALIGN_CRAWL_MS > 0)
  {
    forward();
    delay(ALIGN_CRAWL_MS);
    stopMotor();
    delay(SETTLE_DELAY_MS);
  }

  // 3. Open hopper gate to dispense filler material, then close
  myServo.write(SERVO_OPEN_ANGLE);
  delay(FILL_OPEN_MS);

  myServo.write(SERVO_CLOSED_ANGLE);

  // Flush any stale serial commands buffered during the fill sequence
  while (Serial.available() > 0)
  {
    Serial.read();
  }
}

// --------------------
// Setup
// --------------------
void setup()
{
  pinMode(RIGHT_RPWM, OUTPUT);
  pinMode(RIGHT_LPWM, OUTPUT);

  pinMode(LEFT_RPWM, OUTPUT);
  pinMode(LEFT_LPWM, OUTPUT);

  stopMotor();

  Serial.begin(9600);

  myServo.attach(SERVO_PIN);
  myServo.write(SERVO_CLOSED_ANGLE);
}

// --------------------
// Main Loop
// --------------------
void loop()
{
  if (Serial.available() > 0)
  {
    char cmd = toupper(Serial.read());

    switch (cmd)
    {
      case 'F':
        forward();
        break;

      case 'B':
        backward();
        break;

      case 'L':
        slightLeft();
        break;

      case 'R':
        slightRight();
        break;

      case 'S':
        stopMotor();
        break;

      case 'T':
        demoSequence();
        break;

      case 'P':
        potholeAction();
        break;

      default:
        // Ignore CR/LF or unknown characters
        break;
    }
  }
}
