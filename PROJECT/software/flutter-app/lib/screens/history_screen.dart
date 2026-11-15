import 'dart:io';

import 'package:flutter/material.dart';

import '../app_colors.dart';
import '../data/history_entry.dart';
import '../data/history_store.dart';
import '../data/species_repository.dart';
import 'species_detail_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  final HistoryStore _store = HistoryStore();
  late Future<List<HistoryEntry>> _future;

  @override
  void initState() {
    super.initState();
    _future = _store.getAll();
  }

  void _reload() {
    setState(() {
      _future = _store.getAll();
    });
  }

  Future<void> _confirmClear() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Hapus Riwayat?'),
        content: const Text(
          'Seluruh riwayat deteksi akan dihapus permanen dari perangkat ini.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Batal'),
          ),
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await _store.clear();
      if (mounted) _reload();
    }
  }

  String _formatDate(int millis) {
    const months = [
      'Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun',
      'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des',
    ];
    final d = DateTime.fromMillisecondsSinceEpoch(millis);
    final hh = d.hour.toString().padLeft(2, '0');
    final mm = d.minute.toString().padLeft(2, '0');
    return '${d.day} ${months[d.month - 1]} ${d.year}, $hh:$mm';
  }

  String _modelLine(String model, String label, double confidence) {
    if (label.isEmpty) return '$model: tidak tersedia';
    final name = SpeciesRepository.findByLabel(label)?.scientificName ?? label;
    return '$model: $name, ${confidence.toStringAsFixed(1)}%';
  }

  void _openDetail(HistoryEntry entry) {
    final label = entry.mobilenetLabel.isNotEmpty
        ? entry.mobilenetLabel
        : entry.shufflenetLabel;
    if (label.isEmpty) return;
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => SpeciesDetailScreen(classLabel: label)),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              const Expanded(
                child: Text(
                  'Riwayat Deteksi',
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: AppColors.greenDark,
                  ),
                ),
              ),
              TextButton(onPressed: _confirmClear, child: const Text('Hapus Semua')),
            ],
          ),
        ),
        Expanded(
          child: FutureBuilder<List<HistoryEntry>>(
            future: _future,
            builder: (context, snapshot) {
              if (snapshot.connectionState != ConnectionState.done) {
                return const Center(child: CircularProgressIndicator());
              }
              final entries = snapshot.data ?? [];
              if (entries.isEmpty) {
                return const Padding(
                  padding: EdgeInsets.all(24),
                  child: Text(
                    'Belum ada riwayat deteksi. Hasil yang disimpan dari halaman Pindai akan muncul di sini.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: AppColors.textMuted),
                  ),
                );
              }
              return ListView.builder(
                padding: const EdgeInsets.only(bottom: 16),
                itemCount: entries.length,
                itemBuilder: (context, i) {
                  final e = entries[i];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                    child: InkWell(
                      onTap: () => _openDetail(e),
                      child: Padding(
                        padding: const EdgeInsets.all(10),
                        child: Row(
                          children: [
                            ClipRRect(
                              borderRadius: BorderRadius.circular(6),
                              child: Image.file(
                                File(e.imagePath),
                                width: 64,
                                height: 64,
                                fit: BoxFit.cover,
                                errorBuilder: (_, __, ___) => Container(
                                  width: 64,
                                  height: 64,
                                  color: const Color(0xFFEEEEEE),
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    _formatDate(e.timestampMillis),
                                    style: const TextStyle(
                                      color: AppColors.textMuted,
                                      fontSize: 12,
                                    ),
                                  ),
                                  Text(_modelLine('MobileNetV3-Small', e.mobilenetLabel, e.mobilenetConfidencePercent)),
                                  Text(_modelLine('ShuffleNetV2', e.shufflenetLabel, e.shufflenetConfidencePercent)),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              );
            },
          ),
        ),
      ],
    );
  }
}
