<div align="center">

# 🩸 Kaneki Ken — Dota 2 Custom Skin (Bex & Bogg)

**Полноценная клиентская модификация для Dota 2, заменяющая героя Bex & Bogg на Канеки Кена (*Tokyo Ghoul*)**  
*Модель, 4 анимированных кагуне, клубок многоножек в ульте, 315 красных эффектов скиллов и студийная японская озвучка.*

[![Dota 2](https://img.shields.io/badge/Dota%202-Source%202-c23c2a?style=for-the-badge&logo=dota2&logoColor=white)](https://www.dota2.com/)
[![Format](https://img.shields.io/badge/Format-.VPK%20(~22.8%20MB)-8b0000?style=for-the-badge)](https://github.com/Shindaqwe/dota2-kaneki-bex-skin/raw/main/build/kaneki_bex.vpk)
[![Install](https://img.shields.io/badge/Install-Dota%202%20Mod%20Manager-222222?style=for-the-badge)](https://dota2modmanager.com/)
[![Telegram](https://img.shields.io/badge/Telegram-@shindaqwe-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/shindaqwe)

---

<!-- Превью -->
![Kaneki Ken Loadout](docs/preview_loadout.jpg)

</div>

## ✨ Что входит в мод

| Элемент | Описание |
| :--- | :--- |
| **🧍 Модель героя** | Канеки Кен (версия после пыток Ямори, белые волосы) + **4 анимированных щупальца кагуне (Ринкаку)** со свечением. |
| **🎬 9+ кастомных анимаций** | Фирменная стойка с **хрустом пальца**, спринт, **бег на кагуне** при ускорении (*Haste*), дальняя атака ударом кагуне, каст, анимация появления, смерти (с отрывом кагуне и кровью). |
| **🐛 Ультимейт (Howling Mass)** | Вместо стандартного шара — **катящийся клубок из 3 бронированных ало-чёрных многоножек (Какуджа)** с собственным хитбоксом. (Требует доработки) |
| **🕷️ Сущности 1-го скилла (Q)** | Заменены на ползающих и кусающихся **мини-многоножек кагуне**. |
| **🔥 315 перекрашенных эффектов** | Нативно перекрашены все частицы скиллов (**Q, W, E, R**, автоатака, амбиент кагуне и **счётчик безумия над врагами**) в кроваво-чёрную палитру *Tokyo Ghoul* с сохранением всех радиусов и маркеров. |
| **🖼️ Интерфейс и портрет** | 3D-портрет в HUD на тёмно-багровом фоне, карточка выбора героя (3D-рендер модели) и кастомные иконки всех 9 способностей. |
| **🎙️ Озвучка (1 076 слотов)** | Студийная японская озвучка Канеки Кена (*Нацуки Ханаэ*: *«Я... гуль»*, *«Сколько будет 1000 минус 7?»*, крик на 3-й скилл и хук *Unravel*). |

---

## 📦 Установка (за 1 минуту)

Для установки нужен **только один файл `kaneki_bex.vpk`** — Blender и Workshop Tools не требуются.

1. Скачай **`kaneki_bex.vpk`** — во вкладке **[Releases](https://github.com/Shindaqwe/dota2-kaneki-bex-skin/releases)** или напрямую **[отсюда (kaneki_bex.vpk)](https://github.com/Shindaqwe/dota2-kaneki-bex-skin/raw/main/build/kaneki_bex.vpk)**.
2. Установи и открой **[Dota 2 Mod Manager](https://dota2modmanager.com/)**.
3. Перетащи файл `kaneki_bex.vpk` в окно менеджера (или нажми **Add Mod** → выбери `kaneki_bex.vpk`).
4. Активируй мод и перезапусти **Dota 2**.

> **Важно:** мод является **клиентским** — его видишь и слышишь только ты.  
> *Примечание:* Dota 2 Mod Manager по умолчанию фильтрует файлы локализации (`resource/localization/`), поэтому в клиенте может оставаться оригинальное название `Bex & Bogg`, но все модели, анимации, эффекты, иконки и озвучка работают на 100%.

---

## 🎥 Скриншоты

<p align="center">
  <img src="docs/preview_portrait.jpg" width="46%" alt="3D HUD Portrait" />
  <img src="docs/preview_render.png" width="46%" alt="Kaneki 3D Render" />
</p>

---

## 👤 Автор

Модификацию создал **Shindaqwe**.  
Обновления, новые моды и бэкстейджи — в Telegram-канале: **👉 [t.me/shindaqwe](https://t.me/shindaqwe)**

---

## 🛠️ Сборка из исходников (для разработчиков)

- **3D & Анимации:** Blender 5.3 + Python (`blender/build_native_kaneki_anims.py`, `blender/build_centipede_tangle_ult.py`, `blender/build_kaneki_bloblet.py`)
- **Нативная перекраска частиц:** Source 2 `resourceinfo.exe` (`format:vpcf66`) + `scripts/recolor_bex_particles.py`
- **Компиляция и упаковка VPK:** Dota 2 Workshop Tools (`resourcecompiler.exe`) + `scripts/build_dota_mod.py`

---

## ⚠️ Дисклеймер

Это некоммерческий фанатский мод. Персонаж **Kaneki Ken** принадлежит Sui Ishida / *Tokyo Ghoul*, игра **Dota 2** — Valve Corporation. Использование сторонних модификаций осуществляется на ваш страх и риск.
