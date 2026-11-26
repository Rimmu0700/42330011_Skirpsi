import 'dart:io';

import 'package:flutter/material.dart';

import '../data/history_entry.dart';
import '../data/history_store.dart';
import '../data/species_repository.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/common.dart';
import 'history_detail_screen.dart';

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

  void _reload() => setState(() => _future = _store.getAll());

  Future<void> _confirmClear() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Hapus riwayat?'),
        content: const Text('Seluruh riwayat scan akan dihapus permanen dari perangkat ini.'),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          TextButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Hapus')),
        ],
      ),
    );
    if (confirmed == true) {
      await _store.clear();
      if (mounted) _reload();
    }
  }

  Future<void> _open(HistoryEntry e) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => HistoryDetailScreen(entry: e)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      bottomNavigationBar: const AppBottomNav(current: AppTab.history),
      body: SafeArea(
        child: Column(
          children: [
            ScreenHeader(
              title: 'Riwayat scan',
              trailing: IconButton(
                tooltip: 'Hapus semua',
                icon: const Icon(Icons.delete_outline, color: AppColors.muted),
                onPressed: _confirmClear,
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
                      padding: EdgeInsets.all(32),
                      child: Center(
                        child: Text(
                          'Belum ada riwayat. Tanaman yang kamu scan akan tersimpan di sini.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: AppColors.muted),
                        ),
                      ),
                    );
                  }
                  return _list(entries);
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _list(List<HistoryEntry> entries) {
    final children = <Widget>[
      const Padding(
        padding: EdgeInsets.only(bottom: 8),
        child: Text('Tanaman yang pernah kamu scan tersimpan di sini.', style: TextStyle(color: AppColors.muted, fontSize: 13)),
      ),
    ];
    String? lastGroup;
    for (final e in entries) {
      final group = dayGroupLabel(e.timestampMillis);
      if (group != lastGroup) {
        children.add(Padding(
          padding: const EdgeInsets.only(top: 12, bottom: 8),
          child: Text(group, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
        ));
        lastGroup = group;
      }
      children.add(_HistoryTile(entry: e, onTap: () => _open(e)));
    }
    children.add(const Padding(
      padding: EdgeInsets.only(top: 16),
      child: Text('Pilih hasil scan untuk membuka detail dan fun fact tanaman.', style: TextStyle(color: AppColors.muted, fontSize: 12)),
    ));
    return ListView(padding: const EdgeInsets.fromLTRB(20, 4, 20, 16), children: children);
  }
}

class _HistoryTile extends StatelessWidget {
  const _HistoryTile({required this.entry, required this.onTap});

  final HistoryEntry entry;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final species = SpeciesRepository.resolve(entry.primaryLabel);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: onTap,
          child: Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(borderRadius: BorderRadius.circular(16), border: Border.all(color: AppColors.border)),
            child: Row(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: Image.file(
                    File(entry.imagePath),
                    width: 64,
                    height: 64,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) => Container(width: 64, height: 64, color: AppColors.greenSoft, child: const Icon(Icons.eco, color: AppColors.green)),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(species.displayName, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                      Text(species.scientificName, style: const TextStyle(fontStyle: FontStyle.italic, fontSize: 12, color: AppColors.muted)),
                      const SizedBox(height: 2),
                      Text('${formatTime(entry.timestampMillis)} • Lihat fun fact', style: const TextStyle(fontSize: 12, color: AppColors.muted)),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: AppColors.muted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
