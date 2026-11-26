import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../theme/app_theme.dart';
import '../widgets/common.dart';
import 'result_screen.dart';
import 'server_dialog.dart';

class ScannerScreen extends StatefulWidget {
  const ScannerScreen({super.key});

  @override
  State<ScannerScreen> createState() => _ScannerScreenState();
}

class _ScannerScreenState extends State<ScannerScreen> {
  CameraController? _controller;
  String? _cameraError;
  bool _flashOn = false;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _initCamera();
  }

  Future<void> _initCamera() async {
    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) {
        setState(() => _cameraError = 'Kamera tidak ditemukan. Gunakan tombol Galeri.');
        return;
      }
      final back = cameras.firstWhere((c) => c.lensDirection == CameraLensDirection.back, orElse: () => cameras.first);
      final ctrl = CameraController(back, ResolutionPreset.medium, enableAudio: false);
      await ctrl.initialize();
      await ctrl.setFlashMode(FlashMode.off);
      if (!mounted) {
        await ctrl.dispose();
        return;
      }
      setState(() => _controller = ctrl);
    } catch (_) {
      if (mounted) setState(() => _cameraError = 'Kamera tidak dapat dibuka. Periksa izin kamera atau gunakan tombol Galeri.');
    }
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }

  Future<void> _toggleFlash() async {
    final ctrl = _controller;
    if (ctrl == null) return;
    final next = !_flashOn;
    try {
      await ctrl.setFlashMode(next ? FlashMode.torch : FlashMode.off);
      setState(() => _flashOn = next);
    } catch (_) {}
  }

  Future<void> _capture() async {
    final ctrl = _controller;
    if (ctrl == null || _busy || ctrl.value.isTakingPicture) return;
    setState(() => _busy = true);
    try {
      final file = await ctrl.takePicture();
      if (mounted) _openResult(file.path);
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal mengambil foto. Coba lagi.')));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _pickGallery() async {
    final file = await ImagePicker().pickImage(source: ImageSource.gallery, maxWidth: 1600, imageQuality: 90);
    if (file != null && mounted) _openResult(file.path);
  }

  void _openResult(String path) {
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => ResultScreen(imagePath: path)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      bottomNavigationBar: const AppBottomNav(current: AppTab.scanner),
      body: SafeArea(
        child: Column(
          children: [
            ScreenHeader(
              title: 'Scanner',
              trailing: IconButton(
                tooltip: 'Alamat server',
                icon: const Icon(Icons.settings_outlined, color: AppColors.muted),
                onPressed: () => showServerDialog(context),
              ),
            ),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Arahkan kamera ke tanaman', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
                    const SizedBox(height: 4),
                    const Text('Pastikan daun terlihat jelas dan pencahayaan cukup.', style: TextStyle(color: AppColors.muted, fontSize: 13)),
                    const SizedBox(height: 16),
                    _preview(),
                    const SizedBox(height: 20),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        _SideButton(icon: Icons.photo_library_outlined, label: 'Galeri', onTap: _pickGallery),
                        _Shutter(busy: _busy, enabled: _controller != null, onTap: _capture),
                        _SideButton(icon: _flashOn ? Icons.flash_on : Icons.flash_off, label: 'Flash', onTap: _controller == null ? null : _toggleFlash),
                      ],
                    ),
                    const SizedBox(height: 16),
                    const Center(child: Text('Posisikan satu tanaman di dalam bingkai.', style: TextStyle(color: AppColors.muted, fontSize: 12))),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _preview() {
    final ctrl = _controller;
    Widget inner;
    if (ctrl != null && ctrl.value.isInitialized) {
      final size = ctrl.value.previewSize;
      inner = size == null
          ? CameraPreview(ctrl)
          : FittedBox(
              fit: BoxFit.cover,
              child: SizedBox(width: size.height, height: size.width, child: CameraPreview(ctrl)),
            );
    } else {
      inner = Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: _cameraError == null
              ? const CircularProgressIndicator(color: Colors.white)
              : Text(_cameraError!, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white70, fontSize: 13)),
        ),
      );
    }
    return AspectRatio(
      aspectRatio: 1,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(20),
        child: Stack(
          fit: StackFit.expand,
          children: [
            Container(color: const Color(0xFF14201A)),
            inner,
            const Padding(padding: EdgeInsets.all(36), child: CustomPaint(painter: _FramePainter())),
          ],
        ),
      ),
    );
  }
}

class _SideButton extends StatelessWidget {
  const _SideButton({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(12),
      child: SizedBox(
        width: 64,
        child: Column(
          children: [
            Icon(icon, color: onTap == null ? AppColors.border : AppColors.green, size: 28),
            const SizedBox(height: 4),
            Text(label, style: const TextStyle(fontSize: 12, color: AppColors.muted)),
          ],
        ),
      ),
    );
  }
}

class _Shutter extends StatelessWidget {
  const _Shutter({required this.busy, required this.enabled, required this.onTap});

  final bool busy;
  final bool enabled;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: enabled ? onTap : null,
      child: Container(
        width: 76,
        height: 76,
        padding: const EdgeInsets.all(5),
        decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: enabled ? AppColors.green : AppColors.border, width: 3)),
        child: Container(
          decoration: BoxDecoration(shape: BoxShape.circle, color: enabled ? AppColors.green : AppColors.border),
          child: busy ? const Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator(strokeWidth: 2.5, color: Colors.white)) : const Icon(Icons.photo_camera, color: Colors.white, size: 28),
        ),
      ),
    );
  }
}

/// Bingkai putus-putus pada pratinjau kamera.
class _FramePainter extends CustomPainter {
  const _FramePainter();

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;
    final rrect = RRect.fromRectAndRadius(Offset.zero & size, const Radius.circular(16));
    final path = Path()..addRRect(rrect);
    for (final metric in path.computeMetrics()) {
      double d = 0;
      while (d < metric.length) {
        canvas.drawPath(metric.extractPath(d, d + 10), paint);
        d += 18;
      }
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
