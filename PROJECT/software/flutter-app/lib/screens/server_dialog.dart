import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../api/server_config.dart';

/// Dialog alamat server. Dibuka dari ikon pengaturan pada layar Scanner.
Future<void> showServerDialog(BuildContext context) async {
  final controller = TextEditingController(text: ServerConfig.baseUrl);
  String? info;
  bool testing = false;

  await showDialog<void>(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setState) => AlertDialog(
        title: const Text('Alamat server'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Alamat laptop yang menjalankan server Docker, satu WiFi dengan HP. Contoh: http://192.168.1.10:7860', style: TextStyle(fontSize: 13)),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              keyboardType: TextInputType.url,
              decoration: const InputDecoration(border: OutlineInputBorder(), isDense: true),
            ),
            if (info != null) ...[
              const SizedBox(height: 10),
              Text(info!, style: const TextStyle(fontSize: 12)),
            ],
          ],
        ),
        actions: [
          TextButton(
            onPressed: testing
                ? null
                : () async {
                    setState(() {
                      testing = true;
                      info = 'Menguji koneksi...';
                    });
                    try {
                      var url = controller.text.trim();
                      while (url.endsWith('/')) {
                        url = url.substring(0, url.length - 1);
                      }
                      final models = await ApiClient.loadedModels(url);
                      info = models.isEmpty ? 'Terhubung, tetapi belum ada model yang dimuat.' : 'Terhubung. Model dimuat: ${models.join(', ')}.';
                    } catch (_) {
                      info = 'Tidak dapat terhubung. Periksa WiFi, alamat, dan firewall port 7860.';
                    }
                    setState(() => testing = false);
                  },
            child: const Text('Tes koneksi'),
          ),
          TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal')),
          FilledButton(
            style: FilledButton.styleFrom(minimumSize: const Size(80, 40)),
            onPressed: () async {
              await ServerConfig.save(controller.text);
              if (ctx.mounted) Navigator.of(ctx).pop();
            },
            child: const Text('Simpan'),
          ),
        ],
      ),
    ),
  );
  controller.dispose();
}
