import 'dart:convert';
import 'dart:io';

import 'package:path_provider/path_provider.dart';

/// Alamat server Docker di laptop. Disimpan pada berkas lokal agar bertahan setelah aplikasi ditutup.
class ServerConfig {
  static const String defaultUrl = 'http://192.168.1.10:7860';
  static String baseUrl = defaultUrl;

  static Future<File> _file() async {
    final dir = await getApplicationDocumentsDirectory();
    return File('${dir.path}/server.json');
  }

  static Future<void> load() async {
    try {
      final f = await _file();
      if (await f.exists()) {
        final data = jsonDecode(await f.readAsString()) as Map<String, dynamic>;
        final url = data['baseUrl'];
        if (url is String && url.isNotEmpty) baseUrl = url;
      }
    } catch (_) {}
  }

  static Future<void> save(String url) async {
    var clean = url.trim();
    while (clean.endsWith('/')) {
      clean = clean.substring(0, clean.length - 1);
    }
    if (!clean.startsWith('http://') && !clean.startsWith('https://')) {
      clean = 'http://$clean';
    }
    baseUrl = clean;
    final f = await _file();
    await f.writeAsString(jsonEncode({'baseUrl': baseUrl}));
  }
}
