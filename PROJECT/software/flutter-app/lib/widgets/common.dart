import 'package:flutter/material.dart';

import '../screens/history_screen.dart';
import '../screens/scanner_screen.dart';
import '../theme/app_theme.dart';

enum AppTab { scanner, history }

/// Pindah antar tab dan menyisakan Beranda di dasar tumpukan layar.
void goToTab(BuildContext context, AppTab tab) {
  final page = tab == AppTab.scanner ? const ScannerScreen() : const HistoryScreen();
  Navigator.of(context).pushAndRemoveUntil(
    PageRouteBuilder(
      pageBuilder: (_, __, ___) => page,
      transitionDuration: const Duration(milliseconds: 150),
      transitionsBuilder: (_, a, __, child) => FadeTransition(opacity: a, child: child),
    ),
    (route) => route.isFirst,
  );
}

/// Navigasi bawah dua tab sesuai wireframe: Scanner dan Riwayat.
class AppBottomNav extends StatelessWidget {
  const AppBottomNav({super.key, required this.current});

  final AppTab current;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        color: AppColors.surface,
        border: Border(top: BorderSide(color: AppColors.border)),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: Row(
            children: [
              Expanded(child: _Item(icon: Icons.center_focus_strong_outlined, label: 'Scanner', selected: current == AppTab.scanner, onTap: () => _tap(context, AppTab.scanner))),
              const SizedBox(width: 12),
              Expanded(child: _Item(icon: Icons.history, label: 'Riwayat', selected: current == AppTab.history, onTap: () => _tap(context, AppTab.history))),
            ],
          ),
        ),
      ),
    );
  }

  void _tap(BuildContext context, AppTab tab) {
    if (tab != current) goToTab(context, tab);
  }
}

class _Item extends StatelessWidget {
  const _Item({required this.icon, required this.label, required this.selected, required this.onTap});

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = selected ? AppColors.green : AppColors.muted;
    return InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 8),
        decoration: BoxDecoration(
          color: selected ? AppColors.greenSoft : Colors.transparent,
          borderRadius: BorderRadius.circular(14),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, color: color, size: 24),
            const SizedBox(height: 2),
            Text(label, style: TextStyle(color: color, fontSize: 12, fontWeight: selected ? FontWeight.w700 : FontWeight.w500)),
          ],
        ),
      ),
    );
  }
}

/// Judul layar. Tombol kembali muncul bila [onBack] diisi.
class ScreenHeader extends StatelessWidget {
  const ScreenHeader({super.key, required this.title, this.onBack, this.trailing});

  final String title;
  final VoidCallback? onBack;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(8, 8, 8, 4),
      child: Row(
        children: [
          if (onBack != null)
            IconButton(onPressed: onBack, icon: const Icon(Icons.arrow_back), color: AppColors.ink)
          else
            const SizedBox(width: 12),
          Expanded(child: Text(title, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700))),
          if (trailing != null) trailing!,
        ],
      ),
    );
  }
}

/// Teks yang diawali "[" dianggap penanda data belum diverifikasi dan disorot cyan.
class MaybePlaceholderText extends StatelessWidget {
  const MaybePlaceholderText(this.text, {super.key, this.style});

  final String text;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    final base = style ?? const TextStyle(fontSize: 14, height: 1.45);
    if (!text.startsWith('[')) return Text(text, style: base);
    return Text(text, style: base.copyWith(backgroundColor: AppColors.cyan));
  }
}

class WarningBox extends StatelessWidget {
  const WarningBox(this.text, {super.key, this.error = false});

  final String text;
  final bool error;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: error ? AppColors.errorBg : AppColors.warnBg,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(error ? Icons.error_outline : Icons.info_outline, size: 20, color: error ? AppColors.errorInk : AppColors.warnInk),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: TextStyle(fontSize: 13, height: 1.4, color: error ? AppColors.errorInk : AppColors.warnInk))),
        ],
      ),
    );
  }
}
