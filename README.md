# Skullgirls Gesture CV v5 — Camera-First Resizable UI

Project ini adalah starter kit Python untuk mengontrol **Skullgirls 2nd Encore PC** menggunakan **computer vision hand gesture**.

v5 fokus memperbaiki masalah UI v4:

- **Camera preview sekarang jadi area utama**, bukan ketutup panel besar.
- **Window bebas di-resize**. Drag sudut window seperti aplikasi biasa.
- **No stretch camera**: preview selalu letterbox, jadi kamera tidak ketarik/gepeng.
- **Preview lebih smooth**: MediaPipe inference dipindah ke worker thread async, jadi UI tidak freeze saat deteksi tangan.
- **Sidebar debug auto-hide** kalau window terlalu kecil.
- **Mode minimal** untuk presentasi/gameplay: kamera dominan, overlay kecil saja.
- Tetap support custom movement:
  - kelingking / pinky kiri = `Left`
  - jempol / thumb kanan = `Right`
  - telunjuk / index atas = `Up`
  - telunjuk / index bawah = `Down`
- Tetap support **two-hand combo detector** untuk macro, tag, assist, pause.
- Tetap ada setup manual path `Skullgirls.exe`.

> Catatan: ini masih starter kit rule-based. Untuk akurasi final kompetitif, kumpulkan dataset gesture sendiri lalu train classifier kecil di atas MediaPipe landmark.

---

## 1. Install Dependency Final

```bash
pip install -r requirements.txt
```

Dependency utama:

```txt
mediapipe==0.10.35
opencv-python==4.13.0.92
numpy==2.4.5
scikit-learn==1.8.0
scipy==1.17.1
torch==2.12.0
onnxruntime==1.26.0
pydirectinput-rgx==2.1.3
pynput==1.8.2
pandas==3.0.3
matplotlib==3.10.9
mss==10.2.0
```

MediaPipe modern butuh model `.task`. Jalankan:

```bash
python tools/download_models.py
```

File model akan tersimpan ke:

```txt
models/hand_landmarker.task
```

---

## 2. Setup Path EXE Game

```bash
python main.py --setup
```

Program akan meminta:

1. path `Skullgirls.exe`,
2. character profile,
3. apakah input keyboard aktif atau dry-run.

Contoh path Windows:

```txt
D:\SteamLibrary\steamapps\common\Skullgirls\Skullgirls.exe
```

Testing tanpa game:

```bash
python main.py --no-launch --dry-run
```

Jalankan game otomatis dari path config:

```bash
python main.py
```

---

## 3. Cara Menjalankan v5

### Default camera-first UI

```bash
python main.py --no-launch --dry-run
```

Default v5:

- camera: `640x360`
- window: `960x540`
- inference: async worker thread
- inference size: `320x180`
- tracking submit: setiap 2 frame
- guide sidebar: muncul kalau window cukup besar

### Mode minimal biar kamera dominan

```bash
python main.py --no-launch --dry-run --ui minimal
```

### Window ukuran custom

```bash
python main.py --no-launch --dry-run --window 800x450
```

Setelah window muncul, lu juga bisa **drag sudut window** untuk resize manual.

### Kalau laptop masih patah-patah

```bash
python main.py --no-launch --dry-run --fast
```

Atau:

```bash
python main.py --no-launch --dry-run --skip 3 --infer-size 256x144
```

### Kalau kamera salah index

```bash
python main.py --no-launch --dry-run --camera 1
```

---

## 4. Hotkey Saat Program Jalan

| Key | Fungsi |
|---:|---|
| `ESC` | Keluar program |
| `i` | Toggle keyboard injection ON/OFF |
| `g` | Toggle hand landmarks |
| `h` | Toggle guide/sidebar |
| `m` | Toggle minimal / compact UI |

---

## 5. Mapping Keyboard PC → Gesture Mainstream

| Fungsi | Keyboard | Gesture |
|---|---:|---|
| Movement | Arrow Keys | Left custom fingers: pinky=Left, thumb=Right, index=Up/Down |
| Light Punch | A | Right index jab |
| Medium Punch | S | Right peace-sign jab |
| Heavy Punch | D | Right fist punch forward |
| Light Kick | Z | Right thumb flick upward |
| Medium Kick | X | Right shaka flick |
| Heavy Kick | C | Right rock-sign thrust |
| Macro 1 | V | Right finger-gun / two-hand fist shortcut |
| Macro 2 | G | Double finger-gun two-hand shortcut |
| Start/Pause | Enter | Both open hands |
| Select | F | Two-finger salute / utility |

---

## 6. Custom Left-Hand Movement

| Arah | Gesture Left Hand | Output Keyboard |
|---|---|---:|
| Neutral | tangan rileks / tidak ada gesture jelas | none |
| Left | kelingking / pinky menunjuk kiri | hold `Left` |
| Right | jempol / thumb menunjuk kanan | hold `Right` |
| Up | telunjuk / index menunjuk atas | hold `Up` |
| Down | telunjuk / index menunjuk bawah | hold `Down` |
| Down-Left | kelingking kiri + telunjuk bawah | hold `Down + Left` |
| Down-Right | jempol kanan + telunjuk bawah | hold `Down + Right` |
| Up-Left | kelingking kiri + telunjuk atas | hold `Up + Left` |
| Up-Right | jempol kanan + telunjuk atas | hold `Up + Right` |

Lihat D-pad kecil di kiri bawah camera preview. Kalau `LT/RT/UP/DN` nyala, berarti tombol itu sedang aktif.

---

## 7. Two-Hand Combo / Skill Chords

| Gesture Dua Tangan | Output | Key |
|---|---|---:|
| left fist + right fist | Macro 1 | `V` |
| left finger gun + right finger gun | Macro 2 | `G` |
| left peace + right fist | Tag Character 2 | `S + X` |
| left three-finger + right fist | Tag Character 3 | `D + C` |
| left rock + right fist | Assist Character 2 | `A + X` |
| left shaka + right fist | Assist Character 3 | `S + C` |
| left open hand + right open hand | Start/Pause | `Enter` |

File rule ada di:

```txt
skullgesture/gesture_rules.py
```

---

## 8. Universal Movement

| Movement | Input Game | Gesture v5 |
|---|---:|---|
| Walk Back / Standing Block | `Left` / back | kelingking kiri |
| Walk Forward | `Right` / forward | jempol kanan |
| Crouch | `Down` | telunjuk bawah |
| Jump | `Up` | telunjuk atas |
| Crouch Block | `Down + Back` | kelingking kiri + telunjuk bawah |
| Jump Back | `Up + Back` | kelingking kiri + telunjuk atas |
| Jump Forward | `Up + Forward` | jempol kanan + telunjuk atas |
| Dash / Backdash | belum default runtime | bisa ditambah dengan double gesture / two-hand chord |
| Super Jump | belum default runtime | nanti bisa sequence `Down → Up` |

> Untuk game fighting, forward/back relatif posisi karakter. Saat ini `Left/Right` masih literal keyboard. Upgrade berikutnya bisa baca posisi karakter dari layar atau pakai manual side toggle.

---

## 9. Character Movement Profiles

Data profil tiap karakter ada di:

```txt
skullgesture/mappings.py
```

| Character | Archetype | Movement Note | Gesture Priority |
|---|---|---|---|
| Filia | rushdown | dash-heavy approach, air pressure | finger-gun dash + two-finger air swipe |
| Cerebella | grappler | slower ground, command grab threat | claw grab + strong fist punch |
| Peacock | zoner | keepaway, projectile setup | finger-gun projectile + circle summon |
| Parasoul | charge/midrange | charge-aware spacing | slingshot charge + salute command |
| Ms. Fortune | agile mixup | head-on/headless movement | mode toggle + cat-claw gesture |
| Painwheel | flight pressure | hover/fly routes | two-finger glide + wing swipe |
| Valentine | ninja mobility | fast aerial approach | quick slash + salute utility |
| Double | morph utility | flexible movement | morph swirl + heavy gesture |
| Squigly | stance/charge | stance charge planning | hold-pose charge + finger direction |
| Big Band | big body/parry | heavy movement, parry identity | big fist + X-sign parry/block |
| Eliza | stance/resource | Sekhmet mode priority | two-hand mode switch + elegant slash |
| Beowulf | wrestler | chair/hype routes | wrestling grab + chair-pose toggle |
| Robo-Fortune | robot zoner | beam/head drone spacing | robot laser finger-gun + drone circle |
| Annie | balanced/sword | strong aerial routing | sword-slash + up-forward flick |
| Umbrella | variable pressure | hunger state affects style | bite/claw + hunger indicator |
| Black Dahlia | gun/trap | ammo/reload/trap identity | finger-gun + reload gesture |
| Marie | summon/zoner | summon spacing | summon circle + finger direction |

---

## 10. Struktur Project

```txt
skullgirls_gesture_cv/
├─ main.py
├─ requirements.txt
├─ requirements_legacy_mediapipe.txt
├─ config/
│  └─ default_mapping.json
├─ models/
│  └─ README.md
├─ skullgesture/
│  ├─ app.py                 # main loop + resizable camera-first dashboard
│  ├─ async_tracker.py       # MediaPipe inference worker thread supaya preview smooth
│  ├─ camera.py              # threaded low-latency camera capture
│  ├─ config.py              # load/save config and setup prompt
│  ├─ event_smoother.py      # cooldown anti-spam
│  ├─ features.py            # landmark feature extraction + custom movement
│  ├─ gesture_rules.py       # movement, attack, two-hand combo rules
│  ├─ hand_tracker.py        # MediaPipe legacy/tasks backend
│  ├─ input_sender.py        # keyboard injection via pydirectinput
│  ├─ launcher.py            # launch Skullgirls.exe
│  ├─ mappings.py            # 6 tables + character profiles
│  └─ overlay.py             # camera-first no-stretch UI
└─ tools/
   ├─ download_models.py
   ├─ collect_static_gestures.py
   └─ train_static_classifier.py
```

---

## 11. Kenapa v4 Kameranya Ketutup dan Patah-Patah?

Penyebabnya:

1. overlay digambar langsung di atas frame kamera, jadi kamera ketutup panel besar;
2. window fixed kecil, tapi panel debug terlalu besar;
3. MediaPipe inference jalan di main loop, jadi UI ikut freeze saat inference berat;
4. resize OpenCV bisa bikin kamera stretch kalau canvas tidak mengikuti ukuran window.

Fix v5:

- UI dibuat **camera-first dashboard**;
- panel debug dipindah ke sidebar;
- sidebar auto-hide kalau window kecil;
- camera preview pakai **letterbox no-stretch**;
- inference jalan di **async worker thread**;
- canvas render mengikuti ukuran window via `cv2.getWindowImageRect()`.

---

## 12. Known Limitations

- Finger-state masih rule-based, jadi lighting dan angle tangan berpengaruh.
- `thumb right` bisa ambigu kalau tangan terlalu miring.
- `index down` lebih sulit daripada index up karena landmark bisa terlihat seperti folded finger.
- Diagonal butuh dua jari jelas sekaligus.
- Game input kadang perlu window Skullgirls aktif/focused.
- Untuk competitive gameplay, perlu classifier khusus dari dataset gesture sendiri.

---

## 13. Next Upgrade

1. Calibration screen: user tunjuk left/right/up/down selama 2 detik.
2. Threshold per user disimpan ke config.
3. Manual facing toggle atau screen CV agar forward/back relatif karakter.
4. Sequence skill untuk QCF/QCB/DP.
5. Train `scikit-learn` classifier dari CSV landmark.
6. Character-specific runtime behavior: Parasoul charge, Ms. Fortune head mode, Painwheel flight, dll.

## v6 Finger Movement Fix

v6 fixes a false DOWN trigger that can happen when the user uses **thumb-right** or **pinky-left** while the other fingers are clenched. In v5, a folded index finger could still produce a downward landmark vector, so the program interpreted it as `Down`.

Fix applied:

- `Down` now requires the index finger to be **straight/extended**, not merely pointing down by folded geometry.
- Non-thumb fingers now use a reach-ratio + joint-angle check.
- Pinky keeps a slightly lower extension threshold because it is naturally shorter and often smaller in the camera view.

If your real index-down gesture becomes too strict, adjust these values in `skullgesture/features.py`:

```python
_finger_is_straight_enough(... min_reach=0.66, min_pip_angle=128.0, min_dip_angle=135.0)
```

For more sensitivity, lower `min_reach` to `0.62`. For fewer false triggers, raise it to `0.70`.


## v7 Fix: Both Open Hands Tidak Lagi Auto Pause

Di versi sebelumnya, gesture `open_hand + open_hand` langsung mengirim `Enter`, jadi game bisa pause berkali-kali ketika dua tangan terlihat santai di kamera. Di v7, gesture pause ini **OFF by default**.

- Two-hand combo masih aktif untuk macro/tag/assist.
- Semua two-hand combo sekarang punya **hold debounce**: harus stabil sebentar, keluar sekali, lalu wajib release/change sebelum bisa keluar lagi.
- Kalau benar-benar mau memakai both-open-hands sebagai pause, jalankan:

```bash
python main.py --enable-pause-gesture
```

Atau saat program berjalan tekan tombol `p` untuk toggle pause gesture.

Rekomendasi demo/gameplay: biarkan pause gesture OFF. Untuk pause manual, pakai keyboard `Enter` saja agar tidak mengganggu gameplay.
