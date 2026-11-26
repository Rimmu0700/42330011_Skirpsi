# flutter-app

Aplikasi Android Usada Lens untuk penelitian identifikasi tanaman obat Usada Bali. Ponsel hanya mengambil
atau memilih foto, mengirimnya ke server Docker di laptop lewat WiFi yang sama, lalu menampilkan hasil
MobileNetV3-Small dan EfficientNet-Lite0. Tidak ada model yang berjalan di ponsel. Lokasi:
`PROJECT/software/flutter-app/`. Hanya folder `lib/` yang disimpan di sini, sisanya dihasilkan Flutter.

## Layar

Struktur layar mengikuti wireframe low-fidelity pada proposal (Gambar 4 dan 5, Tabel 8).

| Wireframe | Berkas |
|---|---|
| Beranda | `lib/screens/home_screen.dart` |
| Pemindai | `lib/screens/scanner_screen.dart` |
| Hasil Scan | `lib/screens/result_screen.dart` |
| Riwayat Scan | `lib/screens/history_screen.dart` |
| Detail Riwayat | `lib/screens/history_detail_screen.dart` |

Penambahan di luar wireframe: ikon pengaturan pada layar Scanner untuk alamat server (`server_dialog.dart`),
ikon hapus semua pada Riwayat, dan satu baris keyakinan per model pada kotak "Keyakinan model" karena
penelitian membandingkan dua model. Nama utama pada Hasil Scan berasal dari model dengan keyakinan tertinggi.
Hasil yang diterima server otomatis tersimpan ke riwayat, sesuai teks "Hasil tersimpan di riwayat" pada wireframe.

Warna dan tipografi high-fidelity ada di `lib/theme/app_theme.dart`.

## Set up

    cd PROJECT/software
    flutter create --org com.undiknas --project-name usada_bali_app --platforms=android flutter-app-new
    # salin lib/ dari folder ini ke flutter-app-new/lib, lalu pakai flutter-app-new sebagai proyek
    cd flutter-app-new
    flutter pub add camera image_picker http path_provider
    rm test/widget_test.dart

## Android manifest

Edit `android/app/src/main/AndroidManifest.xml`. Tambahkan dua izin di atas `<application` dan flag cleartext
di dalam tag `<application`. Server memakai http biasa di jaringan lokal, dan Android memblokirnya secara bawaan.

    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:usesCleartextTraffic="true"
        ... biarkan atribut lain ...>

Bila build mengeluh soal minSdk, atur `minSdk = 26` di `android/app/build.gradle.kts`.

## Run

    flutter pub get
    flutter devices
    flutter run

APK rilis: `flutter build apk --release`, hasilnya di `build/app/outputs/flutter-apk/app-release.apk`.

Di ponsel, ketuk ikon pengaturan pada layar Scanner dan isi alamat laptop, misalnya `http://192.168.1.10:7860`.
Tombol "Tes koneksi" memanggil `GET /models/status`. Ponsel dan laptop harus satu WiFi, dan firewall laptop
harus membuka port 7860.

## Kontrak server

`POST {server}/predict` dengan JSON `{"image": "data:image/jpeg;base64,..."}`. Balasan berisi
`global_status.accepted`, `global_status.ood_reason` bila ditolak, dan `models.mobilenet` serta
`models.efficientnet_lite0`, masing-masing dengan `predicted`, `confidence` 0 sampai 1, dan `inference_ms`.

## Belum selesai

- Deskripsi dan fun fact setiap spesies di `lib/data/species_repository.dart` masih penanda `[Belum diverifikasi ...]`
  yang tampil dengan sorotan cyan. Isi dari literatur yang dirujuk pada proposal. Nama umum hanya diisi untuk
  spesies yang namanya sudah lazim, sisanya memakai nama ilmiah.
- Kode belum pernah dikompilasi. Perkirakan perbaikan kecil saat `flutter run` pertama.
