# Pixel Zones — циферблат для Pixel Watch 4

Піксельний циферблат у форматі **Watch Face Format (WFF) v2** для Wear OS 5+.
Небо, сонце й місяць міняються за часом доби, час набраний власним піксельним
шрифтом, а крізь напівпрозорий міні-годинник просвічує пейзаж.

Жодного рядка Kotlin чи Java — це чистий ресурсний APK (`hasCode="false"`).
Все, що малює циферблат, описано декларативно в одному файлі
[`app/src/main/res/raw/watchface.xml`](app/src/main/res/raw/watchface.xml),
який генерується скриптом, щоб геометрію було легко крутити.

![Обід](docs/screenshots/noon.png)

---

## Зміст

- [Скріншоти](#скріншоти)
- [Можливості](#можливості)
- [Структура проєкту](#структура-проєкту)
- [Швидкий старт](#швидкий-старт)
- [Варіанти для порівняння](#варіанти-для-порівняння)
- [Як це працює](#як-це-працює)
- [Граблі WFF, перевірені на практиці](#граблі-wff-перевірені-на-практиці)
- [Комплікації](#комплікації)
- [Підпис і розповсюдження](#підпис-і-розповсюдження)
- [Вимоги](#вимоги)
- [Що далі](#що-далі)
- [Подяки](#подяки)

---

## Скріншоти

### Режим сну (AOD)

Сцена повністю прихована, лишається тільки піксельний час на чорному —
мінімум пікселів для OLED.

![AOD](docs/screenshots/aod.png)

### Підняв годинник — чотири періоди доби

| Ранок | Обід |
|---|---|
| ![Ранок](docs/screenshots/morning.png) | ![Обід](docs/screenshots/noon.png) |

| Вечір | Ніч |
|---|---|
| ![Вечір](docs/screenshots/evening.png) | ![Ніч](docs/screenshots/night.png) |

---

## Можливості

| Що | Як зроблено |
|---|---|
| Час | `<TimeText>` + власний `BitmapFont` з 11 PNG-гліфів |
| Небо за часом доби | `<Condition>` з виразами по `[HOUR_0_23]`, 4 періоди |
| Сонце / місяць + зорі | окремий `<Condition>`, ніч 21:00–06:00 |
| Піксельні гори | 3 трикутники з прямокутників, окрема палітра для ночі |
| Хмари, що повзуть | `<Transform target="x">` з виразом по `[SECOND]` |
| Піксельна сітка | лінії 1px з `alpha`, приховується в AOD |
| Міні-годинник | `Ellipse` + стрілки на `<Transform target="angle">` |
| AOD | `<Variant mode="AMBIENT" target="alpha" value="0"/>` на групах |
| Комплікації | 2 слоти: кроки й батарея, з `EMPTY`-фолбеком |
| Акцентний колір | `ColorConfiguration` з 4 варіантами |
| Пресети | `Flavors` × 3 (Blue / Sunset / Mint) |

---

## Структура проєкту

```
pixel-wff/
├── app/
│   ├── build.gradle.kts              # flavors, signing, compileSdk 34
│   └── src/
│       ├── main/                     # варіант "auto" — основний
│       │   ├── AndroidManifest.xml    # hasCode=false + format.version=2
│       │   └── res/
│       │       ├── raw/watchface.xml         # ГЕНЕРОВАНИЙ
│       │       ├── xml/watch_face_info.xml   # preview + flavors
│       │       ├── values/strings.xml        # назва, підписи налаштувань
│       │       └── drawable/                 # 11 гліфів + preview.png
│       ├── morning/res/              # заморожений ранок
│       ├── noon/res/                 # заморожений обід
│       ├── evening/res/              # заморожений вечір
│       └── night/res/                # заморожена ніч
├── design/
│   └── pixel-art-reference.html      # оригінальний HTML-дизайн
├── docs/screenshots/                 # скріншоти для README
└── tools/
    ├── gen_watchface.py              # генератор watchface.xml
    ├── gen_pixel_font.py             # генератор PNG-гліфів
    ├── gen_variants.py               # розкладає XML по flavor-ах
    ├── deploy.sh                     # генерація → валідація → build → install
    └── check_watchface.py            # перевіряє, що на екрані саме циферблат
```

---

## Швидкий старт

```bash
# 1. Згенерувати гліфи піксельного шрифту
python3 tools/gen_pixel_font.py

# 2. Розкласти XML по flavor-ах (auto + 4 заморожені періоди)
python3 tools/gen_variants.py

# 3. Зібрати
./gradlew assembleDebug        # 5 APK
./gradlew assembleRelease      # 5 підписаних APK

# 4. Поставити й подивитись
./tools/deploy.sh              # auto на емулятор
./tools/deploy.sh night        # примусово ніч
SERIAL=192.168.1.50:41234 ./tools/deploy.sh   # на реальний годинник
```

`tools/deploy.sh` робить повний цикл: генерація → валідація офіційним
валідатором Google → build → install → скріншот у `tools/out/`. Скріншот
перевіряється через `tools/check_watchface.py` і повторюється, поки не зловить
саме циферблат, а не лаунчер.

### Встановлення на реальний годинник по Wi-Fi

```bash
adb pair <ip>:<pair-port>      # код зі Settings → Developer options → Wireless debugging
adb connect <ip>:<port>        # порт ІНШИЙ, з головного екрана Wireless debugging
adb install -r app/build/outputs/apk/auto/debug/app-auto-debug.apk
```

---

## Варіанти для порівняння

Проєкт збирає п'ять окремих APK з різними `applicationId`, тож усі
встановлюються поруч і видно в пікері циферблатів:

| У пікері | Package | Поведінка |
|---|---|---|
| **Pixel Zones** | `com.pixel.watchface` | справжній: сам перемикає період за годиною |
| **Pixel Morning** | `…​.morning` | заморожений ранок |
| **Pixel Noon** | `…​.noon` | заморожений обід |
| **Pixel Evening** | `…​.evening` | заморожений вечір |
| **Pixel Night** | `…​.night` | заморожена ніч |

Перші чотири не реагують на час — це для порівняння палітр вживу.

> У **публічному релізі** лежить лише один файл — `pixel-zones-auto.apk`.
> Решта flavor-ів існують тільки для локального порівняння й у реліз не потрапляють.

---

## Як це працює

### Умови за часом доби

`<Condition>` не має атрибутів. Вирази живуть в `<Expressions>`, а `<Compare>`
лише посилається на них **за іменем**:

```xml
<Condition>
  <Expressions>
    <Expression name="isMorning"><![CDATA[[HOUR_0_23] >= 6 && [HOUR_0_23] < 12]]></Expression>
  </Expressions>
  <Compare expression="isMorning">
    <!-- небо ранку -->
  </Compare>
  <Default>
    <!-- небо ночі -->
  </Default>
</Condition>
```

CDATA потрібна, щоб не екранувати `<` та `&&`.

### Піксельний шрифт

WFF не має атласів: **один гліф = один PNG**. `<Character name="0">` приймає
рівно один символ, а `resource` — голе ім'я drawable без `@drawable/`:

```xml
<BitmapFonts>
  <BitmapFont name="pixel">
    <Character name="0" resource="glyph0" width="20" height="28" />
    <Character name=":" resource="glyphcolon" width="20" height="28" />
  </BitmapFont>
</BitmapFonts>
```

Гліфи малюються білими з альфою, колір задає `color` на `<TimeText>`.
`tools/gen_pixel_font.py` тримає бітмапи 5×7 і рендерить їх у 20×28.

### Анімація хмар

`<Transform target="x">` на групі, значення — вираз по секундах:

```xml
<Group name="cloud_low" x="0" y="104" width="450" height="40">
  <Transform target="x" value="(([SECOND] * 3) + 60) % 620 - 80" />
  <!-- блоки хмари -->
</Group>
```

### Стрілки міні-годинника

Стрілка — це `<PartDraw>` з прямокутником, що обертається навколо низу:

```xml
<PartDraw x="222" y="292" width="6" height="56" pivotX="0.5" pivotY="1">
  <Transform target="angle" value="[MINUTE] * 6" />
  <Rectangle x="0" y="0" width="6" height="56"><Fill color="#FFFFFF" /></Rectangle>
</PartDraw>
```

`pivotX`/`pivotY` — частки 0..1 від розміру парта, тож `pivotY="1"` = низ.

### AOD

Вся сцена лежить у групі з `alpha 0` в ambient-режимі, а окремий великий
`TimeText` показується тільки там:

```xml
<Group name="scene" x="0" y="0" width="450" height="450">
  <Variant mode="AMBIENT" target="alpha" value="0" />
  …
</Group>
```

Комплікаційні слоти теж отримують власний `<Variant>` — інакше вони
просвічують крізь сплячий екран.

---

## Граблі WFF, перевірені на практиці

Усе нижче зловлено на цьому проєкті — не теорія.

1. **Дробові координати ламають рендер.** `<PartDraw x="205.5">` проходить
   XSD-валідацію (тип `floatDimensionType`), але рендерер Wear OS малює
   елемент у випадковому місці або ховає його. Через це колись зникло ціле
   сонце з 37 блоків і 8 з 12 тіків. **Тільки цілі числа.**
2. **WFF-манифест не містить `<service>`.** Тільки `android:hasCode="false"` і
   `<property android:name="com.google.wear.watchface.format.version" android:value="2"/>`.
   Жодного `BIND_WALLPAPER` — це застаріла AndroidX-бібліотека.
3. **`<Template>` вимагає хоча б один `<Parameter>`** і має лежати всередині
   `<Font>`, не `<Text>`. Для статичного тексту просто пишіть його в `<Font>`
   (mixed content).
4. **`<Stroke>` використовує `thickness`, а не `width`.**
5. **`<Group>` вимагає `name` + `x`, `y`, `width`, `height`.**
6. **Валідатор повертає exit code 0 навіть на невалідному файлі.** Для CI
   обов'язково `--stop-on-fail`.
7. **`ColorConfiguration` вимагає `defaultValue`** — інакше `cvc-complex-type.4`.
8. **Фон комплікації мусить лежати всередині `<Complication>`.** Якщо даних
   немає — не рендериться нічого, разом із фоном. Рішення: окремий
   `<Complication type="EMPTY">` із тим самим фоном.
9. **`Sweep` (плавна секундна) працює лише для `<SecondHand>` з картинками**,
   не для `<Transform>`.
10. **`Category` у `watch_face_info.xml`** — рядок, який визначає виробник;
    єдиного списку немає. Дефолт `empty_category_meta` кладе циферблат у кінець
    пікера. Ми категорію не задаємо.
11. **Сітка з `alpha` < ~40 нечитабельна** на яскравому небі — треба 55–70.
12. **AOD без `<Variant mode="AMBIENT">`** малює той самий яскравий макет.

---

## Комплікації

Два слоти, обидва `SHORT_TEXT` з системним провайдером за замовчуванням:

| slotId | Провайдер | Позиція |
|---|---|---|
| `steps` | `STEP_COUNT` | ліворуч, 100×100 |
| `battery` | `WATCH_BATTERY` | праворуч, 100×100 |

Користувач може замінити їх на будь-які системні через пікер комплікацій
(у нас `isCustomizable="TRUE"`).

Доступні в WFF v2 data source вирази (без слота): `[STEP_COUNT]`,
`[STEP_GOAL]`, `[HEART_RATE]`, `[BATTERY_PERCENT]`, `[BATTERY_CHARGING_STATUS]`,
`[DAY]`, `[DAY_OF_WEEK]`, `[MONTH]`, а також `[WEATHER.TEMPERATURE]`,
`[WEATHER.CONDITION]` (погода — тільки з v2).

---

## Підпис і розповсюдження

Debug-збірки підписані стандартним debug-ключем — цього досить для себе.

Для роздачі створений власний ключ:

```bash
keytool -genkeypair -v -keystore release.keystore -alias pixel \
  -keyalg RSA -keysize 2048 -validity 10000
```

Пароль лежить у `keystore.properties`, обидва файли в `.gitignore`.
**Збережи їх окремо** — без того самого ключа оновлення не встановляться поверх
уже встановленого циферблата.

```bash
./gradlew assembleRelease
# app/build/outputs/apk/<flavor>/release/app-<flavor>-release.apk
```

Варіанти розповсюдження поза кабелем:

| Спосіб | Коли |
|---|---|
| ADB по Wi-Fi | собі, швидко |
| Wear Installer / Bugjaeger з телефона | без комп'ютера, «скинути другу» |
| Play Console → Internal testing | роздача групі тестувальників |
| Watch Face Push API | з companion-застосунку, потребує ревʼю Play |

---

## Вимоги

| | |
|---|---|
| JDK | 17+ (використовується JBR з Android Studio, JDK 21) |
| Android SDK | `compileSdk 34`, build-tools 34+ |
| Gradle | 9.2.1 (кешований у `~/.gradle`) |
| AGP | 9.0.1 |
| AVD | `PixelWatch4` (`wearos_large_round`, Wear OS 5, arm64) |
| Пристрій | Wear OS 5+ (`minSdk 34`) |
| Валідатор | `tools/wff-validator.jar` — [releases](https://github.com/google/watchface/releases/download/release/wff-validator.jar) |

---

## Що далі

- [ ] Погода в комплікації через `[WEATHER.*]`
- [ ] Більше палітр у `Flavors` (захід сонця над горами, зима, монохром)
- [ ] Опційний перемикач сітки через `BooleanConfiguration`
- [ ] Публікація в Play (internal testing) з memory-валідацією
- [ ] Мерехтіння зірок через `[SECOND]`

---

## Подяки

Дизайн виріс з HTML-прототипу [`design/pixel-art-reference.html`](design/pixel-art-reference.html):
три зони неба, квадратне сонце з кільцями, піксельні гори, міні-годинник із
трьома зонами. Тут його перенесено у WFF і розширено — умови за часом
доби, піксельний шрифт, комплікації, AOD і анімація.

Специфікація формату: [google/watchface](https://github.com/google/watchface) ·
Приклади: [android/wear-os-samples](https://github.com/android/wear-os-samples)
