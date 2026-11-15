import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../api/server_config.dart';
import '../app_colors.dart';
import '../data/history_entry.dart';
import '../data/history_store.dart';
import '../data/species_repository.dart';
import 'server_dialog.dart';
import 'species_detail_screen.dart';

const Map<String, String> kModelNames = {
  'mobilenet': 'MobileNetV3-Small',
  'shufflenet_v2': 'ShuffleNetV2',
};

class ResultScreen extends StatefulWidget {
  const ResultScreen({super.key, required this.imagePath});

  final String imagePath;

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen> {
  bool _loading = true;
  bool _saving = false;
  bool _saved = false;
  ServerResult? _result;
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
  }

  Future<void> _save() async {
    final result = _result;
    if (_saving || _saved || result == null) return;
    setState(() => _saving = true);
    try {
      final store = HistoryStore();
      final images = await store.imagesDir();
      final id = HistoryStore.newId();
      final target = File('${images.path}/$id.jpg');
      await File(widget.imagePath).copy(target.path);

      final mn = result.models['mobilenet'];
      final sn = result.models['shufflenet_v2'];
      await store.add(
        HistoryEntry(
          id: id,
          timestampMillis: DateTime.now().millisecondsSinceEpoch,
          imagePath: target.path,
          mobilenetLabel: mn?.predictedLabel ?? '',
          mobilenetConfidencePercent: mn?.confidencePercent ?? -1,
          shufflenetLabel: sn?.predictedLabel ?? '',
          shufflenetConfidencePercent: sn?.confidencePercent ?? -1,
        ),
      );
      if (mounted) setState(() => _saved = true);
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Gagal menyimpan gambar. Coba lagi.')),
        );
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  void _openSpecies(String label) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => SpeciesDetailScreen(classLabel: label)),
    );
  }

  Widget _warning(String text) {
    return Container(
      padding: const EdgeInsets.all(12),
      color: AppColors.warningBg,
      child: Text(text),
    );
  }

  @override
  Widget build(BuildContext context) {
    final result = _result;
    final cards = <Widget>[];
    if (result != null) {
      for (final entry in kModelNames.entries) {
        final prediction = result.models[entry.key];
        if (prediction == null) continue;
        if (cards.isNotEmpty) cards.add(const SizedBox(width: 12));
        cards.add(Expanded(
          child: _ModelCard(
            title: entry.value,
            prediction: prediction,
            onViewSpecies: _openSpecies,
          ),
        ));
      }
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Hasil Identifikasi')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: Image.file(
              File(widget.imagePath),
              height: 220,
              width: double.infinity,
              fit: BoxFit.cover,
            ),
          ),
          const SizedBox(height: 16),
          if (_loading)
            const Row(
              children: [
                SizedBox(
                  width: 24,
                  height: 24,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Menunggu hasil dari server...',
                    style: TextStyle(color: AppColors.textMuted),
                  ),
                ),
              ],
            ),
          if (!_loading && _error != null) ...[
            _warning(_error!),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () async {
                      await showServerDialog(context);
                      if (mounted) _analyze();
                    },
                    child: const Text('Atur Alamat Server'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: FilledButton(
                    onPressed: _analyze,
                    child: const Text('Coba Lagi'),
                  ),
                ),
              ],
            ),
          ],
          if (!_loading && result != null && !result.accepted && result.message != null) ...[
            _warning(result.message!),
            const SizedBox(height: 12),
          ],
          if (!_loading && cards.isNotEmpty)
            Row(crossAxisAlignment: CrossAxisAlignment.start, children: cards),
          if (!_loading && result != null) ...[
            const SizedBox(height: 16),
            FilledButton(
              onPressed: (_saving || _saved) ? null : _save,
              child: Text(_saved ? 'Tersimpan ke riwayat' : 'Simpan ke Riwayat'),
            ),
          ],
        ],
      ),
    );
  }
}

class _ModelCard extends StatelessWidget {
  const _ModelCard({
    required this.title,
    required this.prediction,
    required this.onViewSpecies,
  });

  final String title;
  final ModelPrediction prediction;
  final void Function(String label) onViewSpecies;

  @override
  Widget build(BuildContext context) {
    final name = SpeciesRepository.findByLabel(prediction.predictedLabel)
            ?.scientificName ??
        prediction.predictedLabel;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: const TextStyle(
                fontWeight: FontWeight.bold,
                color: AppColors.greenDark,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              name,
              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
            ),
            Text(
              'Keyakinan: ${prediction.confidencePercent.toStringAsFixed(1)}%',
              style: const TextStyle(color: AppColors.textMuted),
            ),
            Text(
              'Waktu di server: ${prediction.inferenceMs.toStringAsFixed(0)} ms',
              style: const TextStyle(color: AppColors.textMuted, fontSize: 12),
            ),
            TextButton(
              onPressed: () => onViewSpecies(prediction.predictedLabel),
              child: const Text('Lihat Detail'),
            ),
          ],
        ),
      ),
    );
  }
}
