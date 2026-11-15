# flutter-app

Android client for the Usada Bali plant identification study. The phone only
takes or picks a photo, sends it to the Docker server on a laptop over the same
WiFi, and shows the answer from both models side by side. No model runs on the
phone. Lives at `PROJECT/software/flutter-app/`.

Only `lib/` is stored here. The rest of the Flutter project is generated.

## Set up

    cd PROJECT/software
    flutter create --org com.undiknas --project-name usada_bali_app --platforms=android flutter-app-new
    # copy lib/ from this folder over flutter-app-new/lib, then use flutter-app-new as the project
    cd flutter-app-new
    flutter pub add camera image_picker http path_provider
    rm test/widget_test.dart

Or, if you keep this folder as the project: run `flutter create --platforms=android .`
inside it. It leaves the existing `lib/` files alone except `lib/main.dart`, so
check that `main.dart` is still this one afterwards.

## Android manifest

Edit `android/app/src/main/AndroidManifest.xml`. Add the two permissions above
`<application` and the cleartext flag inside the `<application` tag. The server
speaks plain http on the local network, and Android blocks that by default.

    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:usesCleartextTraffic="true"
        ... keep the other attributes ...>

If the build complains about minSdk, set `minSdk = 26` in `android/app/build.gradle.kts`.

## Run

    flutter pub get
    flutter devices
    flutter run

Build the installable file with `flutter build apk --release`. The result is
`build/app/outputs/flutter-apk/app-release.apk`.

On the phone, tap the settings icon on the Pindai screen and enter the laptop
address, for example `http://192.168.1.10:7860`. Find the laptop address with
`ip a`. Phone and laptop must share the same WiFi, and the laptop firewall must
allow port 7860.

## Server contract

`POST {server}/predict` with JSON `{"image": "data:image/jpeg;base64,..."}`.
The reply holds `global_status.accepted`, an optional `global_status.ood_reason`,
and `models.mobilenet` and `models.shufflenet_v2`, each with `predicted`,
`confidence` between 0 and 1, and `inference_ms`.

## Not done

- The Usada Bali use text for every species is a marked placeholder. Fill
  `usadaUse` in `lib/data/species_repository.dart` from a validated source.
- Never compiled by the author of this code. Expect to fix small errors.
