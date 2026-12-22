#include <LiquidCrystal.h>

// Inland / DFRobot 16x2 LCD Keypad Shield pinout
LiquidCrystal lcd(8, 9, 4, 5, 6, 7);

// Double-wide (10x8) Winter Penguin — used in both rows so it never changes shape
byte pengL[8] = {
  B00011, B00111, B00111, B01110,
  B11100, B01100, B00111, B00100
};
byte pengR[8] = {
  B11000, B10100, B11110, B01100,
  B01100, B01100, B11000, B01000
};

// Bottom-row obstacle: jagged iceberg
byte iceberg[8] = {
  B00100, B00110, B01110, B01111,
  B11111, B11111, B11111, B11111
};

// Top-row obstacle: winter snowflake
byte snowFlake[8] = {
  B00100, B10101, B01110, B11111,
  B01110, B10101, B00100, B00000
};

// Bonus collectible: fish (+5 points)
byte fish[8] = {
  B00000, B00110, B10111, B11101,
  B10111, B00110, B00000, B00000
};

enum Btn { BTN_NONE, BTN_RIGHT, BTN_UP, BTN_DOWN, BTN_LEFT, BTN_SELECT };

Btn readButton() {
  int v = analogRead(A0);
  if (v < 60)  return BTN_RIGHT;
  if (v < 200) return BTN_UP;
  if (v < 400) return BTN_DOWN;
  if (v < 600) return BTN_LEFT;
  if (v < 800) return BTN_SELECT;
  return BTN_NONE;
}

const int COLS = 16;
const int PENG_COL = 1; // occupies columns 1 and 2 (double-wide)

// Difficulty settings: change these to make the game easier or harder
const int WIN_SCORE = 100;               // points needed to win
const unsigned long START_STEP_MS = 420; // time per step at the start (higher = slower)
const unsigned long MIN_STEP_MS = 300;   // fastest the game ever gets
const int MIN_GAP = 6;                   // fewest empty steps after an obstacle
const int MAX_GAP = 8;                   // most empty steps after an obstacle
const int FISH_CHANCE = 75;              // % chance of a bonus fish between obstacles

const int TITLE_PAGES = 5;               // title + how-to-play pages
const unsigned long PAGE_MS = 2500;      // how long each page stays up

enum GameState { STATE_TITLE, STATE_PLAYING, STATE_GAMEOVER, STATE_WIN };

// 0 = empty, 1 = obstacle (iceberg on row 1 / snowflake on row 0), 2 = fish (+5)
byte lane[2][COLS];
int playerRow = 1;
int score = 0;
int highScore = 0;
GameState gameState = STATE_TITLE;
int cooldown = 0;
int fishAt = -1; // cooldown value at which the next bonus fish appears (-1 = none)
int titlePage = 0;
unsigned long pageStart = 0;
unsigned long lastTick = 0;
Btn lastBtn = BTN_NONE;

void clearLanes() {
  for (int r = 0; r < 2; r++) {
    for (int c = 0; c < COLS; c++) {
      lane[r][c] = 0;
    }
  }
}

// Title and how-to-play pages, shown in rotation until a game starts
void showTitlePage(int page) {
  titlePage = page;
  pageStart = millis();
  lcd.clear();
  lcd.setCursor(0, 0);
  if (page == 0) {
    lcd.write(byte(0));
    lcd.write(byte(1));
    lcd.print(" PENGUIN RUN ");
    lcd.write(byte(6));
    lcd.setCursor(0, 1);
    lcd.print("UP/SEL to play!");
  } else if (page == 1) {
    lcd.print("UP:   hop up");
    lcd.setCursor(0, 1);
    lcd.print("DOWN: drop down");
  } else if (page == 2) {
    lcd.write(byte(4));
    lcd.print(" Iceberg: AVOID");
    lcd.setCursor(0, 1);
    lcd.write(byte(5));
    lcd.print(" Snow:    AVOID");
  } else if (page == 3) {
    lcd.write(byte(6));
    lcd.print(" Fish: EAT IT!");
    lcd.setCursor(0, 1);
    lcd.print("  +5 points");
  } else {
    lcd.print("Get ");
    lcd.print(WIN_SCORE);
    lcd.print(" points");
    lcd.setCursor(0, 1);
    lcd.print("to WIN!");
  }
}

void showCountdown() {
  lcd.clear();
  lcd.setCursor(PENG_COL, 1);
  lcd.write(byte(0));
  lcd.write(byte(1));
  // Icon reminder beside the penguin: what to avoid and what to eat
  lcd.setCursor(4, 1);
  lcd.print("NO:");
  lcd.write(byte(4));
  lcd.write(byte(5));
  lcd.print("  YES:");
  lcd.write(byte(6));
  for (int i = 3; i >= 1; i--) {
    lcd.setCursor(0, 0);
    lcd.print("Get Ready!   ");
    lcd.print(i);
    lcd.print("  ");
    delay(1000);
  }
  lcd.setCursor(0, 0);
  lcd.print("      GO!       ");
  delay(350);
  lcd.clear();
}

void startGame() {
  clearLanes();
  playerRow = 1;
  score = 0;
  cooldown = 2;
  fishAt = -1;
  showCountdown();
  gameState = STATE_PLAYING;
  lastTick = millis();
  lastBtn = readButton();
}

// Wait for any held gameplay button to be released before accepting restart
void waitForRelease() {
  while (readButton() != BTN_NONE) {
    delay(20);
  }
  lastBtn = BTN_NONE;
}

void showGameOver() {
  gameState = STATE_GAMEOVER;
  if (score > highScore) highScore = score;
  delay(250);
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("GAME OVER  S:");
  lcd.print(score);
  lcd.setCursor(0, 1);
  lcd.print("HI:");
  lcd.print(highScore);
  lcd.setCursor(7, 1);
  lcd.print("SEL:Retry");
  waitForRelease();
}

void showWin() {
  gameState = STATE_WIN;
  if (score > highScore) highScore = score;
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.write(byte(0));
  lcd.write(byte(1));
  lcd.print("  YOU WIN!  ");
  lcd.write(byte(6));
  lcd.setCursor(0, 1);
  lcd.print("S:");
  lcd.print(score);
  lcd.setCursor(7, 1);
  lcd.print("SEL:Again");
  waitForRelease();
}

void drawGame() {
  for (int r = 0; r < 2; r++) {
    lcd.setCursor(0, r);
    for (int c = 0; c < COLS; c++) {
      if (r == 0 && c >= 12) continue;

      if (r == playerRow && c == PENG_COL) {
        lcd.write(byte(0));
      } else if (r == playerRow && c == PENG_COL + 1) {
        lcd.write(byte(1));
      } else if (lane[r][c] == 1) {
        lcd.write(r == 1 ? byte(4) : byte(5));
      } else if (lane[r][c] == 2) {
        lcd.write(byte(6));
      } else {
        lcd.print(' ');
      }
    }
  }
  lcd.setCursor(12, 0);
  if (score < 1000) lcd.print(' ');
  if (score < 100)  lcd.print(' ');
  if (score < 10)   lcd.print(' ');
  lcd.print(score);
}

// Returns true when the run has ended (crash or win)
bool checkCollisions() {
  // Check both cells of the double-wide penguin (PENG_COL and PENG_COL + 1)
  for (int offset = 0; offset <= 1; offset++) {
    int col = PENG_COL + offset;
    if (lane[playerRow][col] == 1) {
      showGameOver();
      return true;
    }
    if (lane[playerRow][col] == 2) {
      score += 5;
      lane[playerRow][col] = 0;
    }
  }
  if (score >= WIN_SCORE) {
    showWin();
    return true;
  }
  return false;
}

void stepWorld() {
  for (int r = 0; r < 2; r++) {
    for (int c = 0; c < COLS - 1; c++) {
      lane[r][c] = lane[r][c + 1];
    }
    lane[r][COLS - 1] = 0;
  }

  if (cooldown > 0) {
    cooldown--;
    if (cooldown == fishAt) {
      lane[random(0, 2)][COLS - 1] = 2;
      fishAt = -1;
    }
  } else {
    int roll = random(0, 10);
    if (roll < 5) {
      int obsRow = random(0, 2);
      lane[obsRow][COLS - 1] = 1;
      cooldown = random(MIN_GAP, MAX_GAP + 1);
      // Fish sit mid-gap so there is time to grab one and still dodge
      fishAt = (random(0, 100) < FISH_CHANCE) ? cooldown - 3 : -1;
    } else if (roll == 5) {
      int fishRow = random(0, 2);
      lane[fishRow][COLS - 1] = 2;
      cooldown = 2;
    }
  }

  score++;
  if (checkCollisions()) return;
  drawGame();
}

void setup() {
  lcd.begin(16, 2);
  lcd.createChar(0, pengL);
  lcd.createChar(1, pengR);
  lcd.createChar(4, iceberg);
  lcd.createChar(5, snowFlake);
  lcd.createChar(6, fish);
  randomSeed(analogRead(A5));
  showTitlePage(0);
}

void loop() {
  Btn b = readButton();

  if (gameState == STATE_TITLE) {
    if ((b == BTN_UP || b == BTN_SELECT) && lastBtn == BTN_NONE) {
      startGame();
      drawGame();
    } else if (millis() - pageStart >= PAGE_MS) {
      showTitlePage((titlePage + 1) % TITLE_PAGES);
    }
    lastBtn = b;
    delay(25);
    return;
  }

  if (gameState == STATE_GAMEOVER || gameState == STATE_WIN) {
    if (b == BTN_SELECT && lastBtn == BTN_NONE) {
      startGame();
      drawGame();
    }
    lastBtn = b;
    delay(25);
    return;
  }

  if (b == BTN_UP) {
    playerRow = 0;
  } else if (b == BTN_DOWN) {
    playerRow = 1;
  } else if (b == BTN_SELECT && lastBtn == BTN_NONE) {
    playerRow = 1 - playerRow;
  }
  lastBtn = b;

  if (checkCollisions()) {
    delay(250);
    return;
  }

  unsigned long speedMs = max(MIN_STEP_MS, START_STEP_MS - (unsigned long)score);
  if (millis() - lastTick >= speedMs) {
    lastTick = millis();
    stepWorld();
  } else {
    drawGame();
  }
  delay(20);
}
