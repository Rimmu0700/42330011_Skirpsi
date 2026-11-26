import 'dart:io';

import 'package:flutter/material.dart';

import '../data/history_entry.dart';
import '../data/species_repository.dart';
import '../theme/app_theme.dart';
import '../utils/format.dart';
import '../widgets/common.dart';

/// Detail Riwayat. Juga dibuka dari layar Hasil Scan lewat tombol "Lihat detail & fun fact".
class HistoryDetailScreen extends StatelessWidget {
  const HistoryDetailScreen({super.key, required this.entry});

  final HistoryEntry entry;

  @override
  Widget build(BuildContext context) {
    final species = SpeciesRepository.resolve(entry.primaryLabel);
    return Scaffold(
      bottomNavigationBar: const AppBottomNav(current: AppTab.history),
      body: SafeArea(
        child: Column(
          children: [
            ScreenHeader(title: 'Detail riwayat', onBack: () => Navigator.of(context).pop()),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 8, 20, 16),
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(18),
                    child: AspectRatio(
                      aspectRatio: 4 / 3,
                      child: Image.file(
                        File(entry.imagePath),
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => Container(color: AppColors.greenSoft, child: const Icon(Icons.eco, size: 48, color: AppColors.green)),
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(species.displayName, style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w800)),
                  Text(species.scientificName, style: const TextStyle(fontSize: 15, fontStyle: FontStyle.italic, color: AppColors.muted)),
                  const SizedBox(height: 2),
                  Text('${formatDate(entry.timestampMillis)} • ${formatTime(entry.timestampMillis)}', style: const TextStyle(fontSize: 12, color: AppColors.muted)),
                  const SizedBox(height: 16),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(color: AppColors.greenSoft, borderRadius: BorderRadius.circular(16)),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Fun fact', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: AppColors.green)),
                        const SizedBox(height: 6),
                        Text(species.funFactTitle, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
                        const SizedBox(height: 6),
                        MaybePlaceholderText(species.funFact),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text('Informasi ini untuk edukasi, bukan panduan pengobatan.', style: TextStyle(fontSize: 12, color: AppColors.muted)),
                  const SizedBox(height: 16),
                  OutlinedButton(onPressed: () => goToTab(context, AppTab.scanner), child: const Text('Scan tanaman lain')),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
