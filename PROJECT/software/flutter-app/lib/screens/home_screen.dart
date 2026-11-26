import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/app_theme.dart';
import '../widgets/common.dart';

/// Beranda. Tidak memakai navigasi bawah, sesuai wireframe.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: const [
                  Icon(Icons.eco, color: AppColors.green),
                  SizedBox(width: 8),
                  Text('Usada Lens', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: AppColors.green)),
                ],
              ),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Container(
                      height: 200,
                      width: double.infinity,
                      decoration: BoxDecoration(color: AppColors.greenSoft, borderRadius: BorderRadius.circular(24)),
                      child: CustomPaint(painter: _LeafPainter()),
                    ),
                    const SizedBox(height: 28),
                    const Text(
                      'Kenali tanaman\ndi sekitarmu',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 30, fontWeight: FontWeight.w800, height: 1.15),
                    ),
                    const SizedBox(height: 10),
                    const Text(
                      'Pindai tanaman obat dan temukan\nfakta menarik tentang Usada Bali.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: AppColors.muted, fontSize: 14, height: 1.45),
                    ),
                    const SizedBox(height: 28),
                    FilledButton(onPressed: () => goToTab(context, AppTab.scanner), child: const Text('Mulai scan')),
                    const SizedBox(height: 10),
                    OutlinedButton(onPressed: () => goToTab(context, AppTab.history), child: const Text('Lihat riwayat')),
                  ],
                ),
              ),
              const Text(
                'Tanpa akun • Riwayat di perangkat',
                textAlign: TextAlign.center,
                style: TextStyle(color: AppColors.muted, fontSize: 12),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Ilustrasi daun sederhana sebagai pengganti kotak "Ilustrasi tanaman" pada wireframe.
class _LeafPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height * 0.88);
    final stem = Paint()
      ..color = AppColors.green
      ..strokeWidth = 4
      ..strokeCap = StrokeCap.round;
    canvas.drawLine(c, Offset(c.dx, size.height * 0.28), stem);
    final fills = [AppColors.green, AppColors.greenMid];
    for (var i = 0; i < 4; i++) {
      final y = c.dy - (i + 1) * size.height * 0.15;
      for (final dir in [-1.0, 1.0]) {
        canvas.save();
        canvas.translate(c.dx, y);
        canvas.rotate(dir * math.pi / 3.2);
        final p = Path()
          ..moveTo(0, 0)
          ..quadraticBezierTo(dir * 28, -16, dir * 58, 0)
          ..quadraticBezierTo(dir * 28, 16, 0, 0);
        canvas.drawPath(p, Paint()..color = fills[(i + (dir > 0 ? 1 : 0)) % 2]);
        canvas.restore();
      }
    }
    final top = Path()
      ..moveTo(c.dx, size.height * 0.1)
      ..quadraticBezierTo(c.dx + 24, size.height * 0.25, c.dx, size.height * 0.36)
      ..quadraticBezierTo(c.dx - 24, size.height * 0.25, c.dx, size.height * 0.1);
    canvas.drawPath(top, Paint()..color = AppColors.green);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
