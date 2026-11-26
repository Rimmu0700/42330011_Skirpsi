import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../api/server_config.dart';
import '../data/history_entry.dart';
import '../data/history_store.dart';
import '../data/species_repository.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';
import 'history_detail_screen.dart';
import 'server_dialog.dart';

class ResultScreen extends StatefulWidget {
  const ResultScreen({super.key, required this.imagePath});

  final String imagePath;

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen> {
  bool _loading = true;
  bool _saved = false;
  ServerResult? _result;
  HistoryEntry? _entry;
  String? _error;

  @override
  void initState() {
    super.initState();
    _analyze();
  }

  Future<void> _analyze() async {
    setState(() {
      _loading = true;
      _error = null;
      _saved = false;
      _entry = null;
    });
    ServerResult? result;
    String? error;
    try {
      result = await ApiClient.predict(widget.imagePath);
    } on TimeoutException {
      error = 'Server tidak menjawab dalam waktu yang wajar. Periksa apakah container Docker berjalan.';
    } on SocketException {
      error = 'Tidak dapat terhubung ke ${ServerConfig.baseUrl}. Pastikan HP dan laptop satu WiFi, server berjalan, dan alamatnya benar.';
    } catch (e) {
      error = 'Gagal memproses gambar: $e';
    }
    if (!mounted) return;
    setState(() {
      _result = result;
      _error = error;
      _loading = false;
    });
    // Sesuai wireframe, hasil yang diterima langsung tersimpan ke riwayat.
    if (result != null && result.accepted && result.best != null) {
      await _save(result);
    }
  }

  Future<void> _save(ServerResult result) async {
    final mn = result.models['mobilenet'];
    final en = result.models['efficientnet_lite0'];
    final id = HistoryStore.newId();
    var imagePath = widget.imagePath;
    var saved = false;
    try {
      final store = HistoryStore();
      final images = await store.imagesDir();
      final target = File('${images.path}/$id.jpg');
      await File(widget.imagePath).copy(target.path);
      imagePath = target.path;
      final entry = HistoryEntry(
        id: id,
        timestampMillis: DateTime.now().millisecondsSinceEpoch,
        imagePath: imagePath,
        mobilenetLabel: mn?.predictedLabel ?? '',
        mobilenetConfidencePercent: mn?.confidencePercent ?? -1,
        efficientnetLabel: en?.predictedLabel ?? '',
        efficientnetConfidencePercent: en?.confidencePercent ?? -1,
      );
      await store.add(entry);
      saved = true;
      if (mounted) setState(() => _entry = entry);
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal menyimpan ke riwayat.')));
      }
    }
    if (mounted) {
      setState(() {
        _saved = saved;
        _entry ??= HistoryEntry(
          id: id,
          timestampMillis: DateTime.now().millisecondsSinceEpoch,
          imagePath: imagePath,
          mobilenetLabel: mn?.predictedLabel ?? '',
          mobilenetConfidencePercent: mn?.confidencePercent ?? -1,
          efficientnetLabel: en?.predictedLabel ?? '',
          efficientnetConfidencePercent: en?.confidencePercent ?? -1,
        );
      });
    }
  }

  String _friendlyReason(String? raw) {
    final r = (raw ?? '').toLowerCase();
    if (r.contains('green')) return 'Gambar ditolak karena area objek kurang hijau. Arahkan kamera ke daun dengan pencahayaan cukup.';
    if (r.contains('confidence')) return 'Tanaman tidak dikenali. Keyakinan kedua model terlalu rendah, coba foto daun dari jarak lebih dekat dan jelas.';
    return raw == null || raw.isEmpty ? 'Gambar tidak dapat diproses.' : raw;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      bottomNavigationBar: const AppBottomNav(current: AppTab.scanner),
      body: SafeArea(
        child: Column(
          children: [
            ScreenHeader(title: 'Hasil scan', onBack: () => Navigator.of(context).pop()),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 16),
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(18),
                    child: AspectRatio(aspectRatio: 4 / 3, child: Image.file(File(widget.imagePath), fit: BoxFit.cover)),
                  ),
                  const SizedBox(height: 16),
                  ..._content(),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _content() {
    if (_loading) {
      return const [
        SizedBox(height: 24),
        Center(child: CircularProgressIndicator()),
        SizedBox(height: 14),
        Center(child: Text('Menunggu hasil dari server...', style: TextStyle(color: AppColors.muted))),
      ];
    }
    if (_error != null) {
      return [
        WarningBox(_error!, error: true),
        const SizedBox(height: 14),
        FilledButton(onPressed: _analyze, child: const Text('Coba lagi')),
        const SizedBox(height: 10),
        OutlinedButton(
          onPressed: () async {
            await showServerDialog(context);
            if (mounted) _analyze();
          },
          child: const Text('Atur alamat server'),
        ),
      ];
    }
    final result = _result!;
    final best = result.best;
    if (!result.accepted || best == null) {
      return [
        WarningBox(_friendlyReason(result.message)),
        const SizedBox(height: 14),
        FilledButton(onPressed: () => goToTab(context, AppTab.scanner), child: const Text('Scan lagi')),
      ];
    }
    final species = SpeciesRepository.resolve(best.predictedLabel);
    return [
      const Text('Tanaman teridentifikasi', style: TextStyle(color: AppColors.muted, fontSize: 12)),
      const SizedBox(height: 2),
      Text(species.displayName, style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w800)),
      Text(species.scientificName, style: const TextStyle(fontSize: 15, fontStyle: FontStyle.italic, color: AppColors.muted)),
      const SizedBox(height: 12),
      _ConfidenceBox(result: result),
      if (result.modelsDisagree) ...[
        const SizedBox(height: 10),
        const WarningBox('Kedua model memberi spesies berbeda. Nama di atas berasal dari model dengan keyakinan tertinggi.'),
      ],
      const SizedBox(height: 12),
      MaybePlaceholderText(species.description),
      const SizedBox(height: 14),
      if (_saved) ...[
        const Text('Hasil tersimpan di riwayat.', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
        const Text('Buka detail untuk membaca fun fact tanaman.', style: TextStyle(fontSize: 12, color: AppColors.muted)),
        const SizedBox(height: 14),
      ],
      FilledButton(
        onPressed: _entry == null
            ? null
            : () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => HistoryDetailScreen(entry: _entry!))),
        child: const Text('Lihat detail & fun fact'),
      ),
      const SizedBox(height: 10),
      OutlinedButton(onPressed: () => goToTab(context, AppTab.scanner), child: const Text('Scan lagi')),
      const SizedBox(height: 14),
      const Center(child: Text('Hasil identifikasi bukan saran medis.', style: TextStyle(fontSize: 12, color: AppColors.muted))),
    ];
  }
}

/// Kotak keyakinan. Wireframe menampilkan satu baris, di sini satu baris per model agar perbandingan tetap terlihat.
class _ConfidenceBox extends StatelessWidget {
  const _ConfidenceBox({required this.result});

  final ServerResult result;

  @override
  Widget build(BuildContext context) {
    final rows = <Widget>[];
    for (final e in kModelNames.entries) {
      final p = result.models[e.key];
      if (p == null || p.predictedLabel.isEmpty) continue;
      final name = SpeciesRepository.resolve(p.predictedLabel).displayName;
      if (rows.isNotEmpty) rows.add(const SizedBox(height: 8));
      rows.add(
        Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(e.value, style: const TextStyle(fontSize: 12, color: AppColors.muted)),
                  Text(name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                ],
              ),
            ),
            Text('${p.confidencePercent.toStringAsFixed(0)}%', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: AppColors.green)),
          ],
        ),
      );
    }
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: AppColors.greenSoft, borderRadius: BorderRadius.circular(14)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Keyakinan model', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          ...rows,
        ],
      ),
    );
  }
}
