# Sources for the architecture figure

Every claim in `smart_door_arch.png` maps to a line in `src/`. If the firmware
changes, re-check this table and re-run `smart_door_arch.py --check`.

`L:` = `src/leader/leader.ino`, `F:` = `src/follower/follower.ino`.

## Leader panel

| Figure text | Source |
| --- | --- |
| 2 tasks, priority 1 | `L:326`, `L:329` — both created with priority `1` |
| `loop()` empty | `L:340` |
| Serial task · `taskSerialInput` · core 0 | `L:326` — last arg `0` |
| polls Serial @ 20 ms | `L:234` `vTaskDelay(pdMS_TO_TICKS(20))` |
| `xQueueSend(.., 10 ticks)` | `L:225` `xQueueSend(xSystemQueue, &msg, 10)` |
| BLE write callback · `MyCallbacks::onWrite` | `L:160` |
| runs in BLE host task | `L:171` uses `xQueueSend`, not the FromISR variant; `BLECharacteristicCallbacks` are dispatched from the BLE stack's task |
| `xQueueSend(.., no wait)` | `L:171` — timeout `0` |
| Auto-lock timer ISR · `onDoorTimerExpire` · `IRAM_ATTR` | `L:189` |
| one-shot, 20 s | `L:40` `UNLOCK_TIME_US 20000000` @ `L:302` 1 MHz tick; `L:304` autoreload `false` |
| `xQueueSendFromISR + yield` | `L:195`, `L:198` `portYIELD_FROM_ISR()` |
| `xSystemQueue` · 10 × `MessageForQueue` | `L:307` |
| `{ text[20], source tag }` | `L:63-66`; tags `L:49-54` |
| Manager task · `taskSystemManager` · core 1 | `L:329` — last arg `1` |
| `xQueueReceive(portMAX_DELAY)` | `L:259` |
| `S_SERIAL / S_BLE → strcmp vs "12345"` | `L:266`, `L:35` |
| ok → LCD, I²C 1, start 20 s timer | `L:117-125` `passwd_correct()` |
| bad → error, block 3 s, show LOCKED | `L:269-271` |
| `S_LOCK_TIMER` → I²C 0, LCD, stop timer | `L:260-262`, `L:142-147` `lock_door()` |
| LCD 16×2 · `0x27` · same I²C bus | `L:77`; shares the `Wire` bus opened at `L:300` |
| Auto-lock timer · hw timer, 1 MHz · 20 s one-shot | `L:302-305` |

## Inter-board link

| Figure text | Source |
| --- | --- |
| leader is master | `L:300` `Wire.begin(I2C_SDA, I2C_SCL)` (no address = master) |
| follower is slave `0x08` | `F:235` `Wire.begin(ADDR, ...)`, `F:27` `ADDR 8`; leader targets `L:29` `FOLLOWER_ADDR 8` |
| one byte: 1 = unlock, 0 = lock | `L:120` `Wire.write(1)`, `L:144` `Wire.write(0)` |

## Follower panel

| Figure text | Source |
| --- | --- |
| 2 tasks, priority 1 | `F:265`, `F:267` |
| `loop()` empty | `F:276` |
| 2 hardware ISRs | `F:82` `onTimerDebounce`, `F:94` `onPIRChange` — both `IRAM_ATTR`. `onReceive` (`F:110`) is not, hence "library callback" |
| I²C receive callback · `Wire.onReceive` | `F:110`, registered `F:234` |
| `xQueueSendFromISR(&command)` | `F:113` |
| `xI2cQueue` · 10 × `int` | `F:251` |
| PIR edge ISR · `onPIRChange` · GPIO 4, CHANGE | `F:94`; `F:260` `attachInterrupt(..., CHANGE)`; `F:26` `PIR_PIN 4` |
| arms 50 ms timer | `F:95-96` `timerWrite(0)` + `timerStart`; `F:259` alarm `50000` µs @ `F:256` 1 MHz |
| Debounce ISR · `onTimerDebounce` · samples GPIO 4 into `pirState` | `F:82-85` |
| `pirState` · `volatile bool` | `F:50` |
| Controller task · `TaskController` · core 0 | `F:265` — last arg `0` |
| never blocks: 0-tick wait, every 8 ms | `F:170` `xQueueReceive(..., 0)`; `F:211` `vTaskDelay(pdMS_TO_TICKS(8))` |
| unlocked + motion → servo 0°, stays open until the next lock command | `F:181-184` sets `open`; only cleared in the locked branch `F:194` |
| locked → servo 180° | `F:192-193` |
| one alarm per motion episode | `F:199-208` — `alarmTriggered` latch, reset when `pirState` goes low (`F:207`) |
| `xBuzzerQueue` · 5 × `int` | `F:252` |
| Buzzer task · `TaskBuzzer` · core 1 · blocks on the queue | `F:267`; `F:133` `portMAX_DELAY` |
| GPIO 6: 500 Hz, 3 s | `F:28` `BUZZER_PIN 6`; `F:136` `MEDIUM_FREQ` = `F:31` `500`; `F:137` `vTaskDelay(3000 ...)` |
| Servo · GPIO 5 · 0° = open, 180° = closed | `F:25` `SERVO_PIN 5`; `F:181`, `F:192` |

## Deliberately left out

- `PRESCALER` (`L:39`), `HIGH_FREQ` (`F:32`) — defined but never used.
- Stack sizes — `xTaskCreatePinnedToCore` takes bytes on ESP-IDF, not words; easy
  to state wrongly and not worth the space.
- I²C clock rate — only the follower sets it explicitly (`F:235`, 100 kHz); the
  leader relies on the Wire default, so the figure doesn't claim a number.
- The 500 ms settle delays after each servo move (`F:183`, `F:195`).
- `ledcWrite(BUZZER_PIN, DUTY_CYCLE)` at `F:135` sets ~50% duty before
  `ledcWriteTone` retunes the frequency; the figure says "500 Hz, 3 s" rather
  than claiming a specific duty cycle.
