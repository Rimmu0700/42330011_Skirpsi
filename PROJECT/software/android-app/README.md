# android-app

Android side of the Usada Bali medicinal plant identification research.
Lives at `PROJECT/software/android-app/` in the SKRIPSI repo.

Kotlin, Android Studio, single Activity with Jetpack Navigation Component.
Takes the `.tflite` models exported by `../model-training/export_tflite.py`
and runs classification entirely on-device, no server, no internet needed
after install.

## Progress log

- **Day 1** — navigation shell: 3 bottom-nav tabs (Pindai, Ensiklopedia,
  Riwayat), each a placeholder fragment. Confirms the project builds and
  runs.
- **Day 2** — Pindai tab is real: CameraX preview, capture, and gallery
  picker, navigating to a Result screen that shows the captured photo.
  Classification itself is still a stub, that's Day 3.
- **Day 3** (not yet) — TFLiteClassifier wrapper, real inference from both
  models, results shown side by side.
- **Day 4** (not yet) — species encyclopedia.
- **Day 5** (not yet) — local detection history.
- **Day 6** (not yet) — wire in the actual exported `.tflite` files from
  `model-training/`, test on a physical device.
- **Day 7** (not yet) — bug fixes, launcher icon, polish.

## Running

Open this folder directly in Android Studio, `File > Open`, point it at
`android-app/`. Gradle sync will pull dependencies automatically. Run on
a physical device over USB debugging, or an emulator if your machine has
the RAM for it.

## Structure

```
app/src/main/java/com/undiknas/usadabali/
  MainActivity.kt
  ui/scan/            ScanFragment (CameraX), ResultFragment
  ui/encyclopedia/     EncyclopediaFragment (stub until Day 4)
  ui/history/          HistoryFragment (stub until Day 5)
app/src/main/res/
  layout/, values/, navigation/, menu/
```
