import 'dart:convert';
import 'dart:io';

import 'package:path_provider/path_provider.dart';

import 'history_entry.dart';

/// Riwayat disimpan pada perangkat sebagai satu berkas JSON, tanpa akun.
class HistoryStore {
  static String newId() => DateTime.now().microsecondsSinceEpoch.toString();

  Future<Directory> _root() => getApplicationDocumentsDirectory();

  Future<Directory> imagesDir() async {
    final dir = Directory('${(await _root()).path}/history_images');
    if (!await dir.exists()) await dir.create(recursive: true);
    return dir;
  }

  Future<File> _file() async => File('${(await _root()).path}/history.json');

  /// Terbaru lebih dulu.
  Future<List<HistoryEntry>> getAll() async {
    try {
      final f = await _file();
      if (!await f.exists()) return [];
      final list = jsonDecode(await f.readAsString()) as List;
      final entries = list.map((e) => HistoryEntry.fromJson(e as Map<String, dynamic>)).toList();
      entries.sort((a, b) => b.timestampMillis.compareTo(a.timestampMillis));
      return entries;
    } catch (_) {
      return [];
    }
  }

  Future<void> add(HistoryEntry entry) async {
    final all = await getAll();
    all.insert(0, entry);
    await (await _file()).writeAsString(jsonEncode(all.map((e) => e.toJson()).toList()));
  }

  Future<void> clear() async {
    final f = await _file();
    if (await f.exists()) await f.delete();
    final dir = await imagesDir();
    if (await dir.exists()) {
      await dir.delete(recursive: true);
    }
  }
}
