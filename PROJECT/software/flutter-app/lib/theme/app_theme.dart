import 'package:flutter/material.dart';

/// Token warna high-fidelity Usada Lens. Struktur layar mengikuti wireframe low-fidelity.
class AppColors {
  static const green = Color(0xFF1F5C3A);
  static const greenMid = Color(0xFF3F8F5A);
  static const greenSoft = Color(0xFFE4F0E6);
  static const bg = Color(0xFFF6F4EE);
  static const surface = Color(0xFFFFFFFF);
  static const ink = Color(0xFF1B2B22);
  static const muted = Color(0xFF66756B);
  static const border = Color(0xFFE0DED3);
  static const warnBg = Color(0xFFFFF3D6);
  static const warnInk = Color(0xFF7A5200);
  static const errorBg = Color(0xFFFCE8E6);
  static const errorInk = Color(0xFF8A1F17);
  static const cyan = Color(0xFFB8F1F7);
}

ThemeData buildAppTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: AppColors.green,
    primary: AppColors.green,
    surface: AppColors.surface,
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: AppColors.bg,
    textTheme: ThemeData.light().textTheme.apply(
          bodyColor: AppColors.ink,
          displayColor: AppColors.ink,
        ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: AppColors.green,
        foregroundColor: Colors.white,
        minimumSize: const Size.fromHeight(52),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: AppColors.green,
        minimumSize: const Size.fromHeight(52),
        side: const BorderSide(color: AppColors.green, width: 1.2),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
      ),
    ),
  );
}
