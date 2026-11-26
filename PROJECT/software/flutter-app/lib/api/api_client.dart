import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import 'server_config.dart';

/// Nama model pada respons server dan nama tampilannya.
const Map<String, String> kModelNames = {
  'mobilenet': 'MobileNetV3-Small',
  'efficientnet_lite0': 'EfficientNet-Lite0',
};

class ModelPrediction {
  const ModelPrediction({
    required this.predictedLabel,
    required this.confidence,
    required this.inferenceMs,
  });

  final String predictedLabel;

  /// Nilai 0 sampai 1 dari server.
  final double confidence;
  final double inferenceMs;

  double get confidencePercent => confidence * 100;

  factory ModelPrediction.fromJson(Map<String, dynamic> j) => ModelPrediction(
        predictedLabel: (j['predicted'] ?? '') as String,
        confidence: ((j['confidence'] ?? 0) as num).toDouble(),
        inferenceMs: ((j['inference_ms'] ?? 0) as num).toDouble(),
      );
}

class ServerResult {
  const ServerResult({
    required this.accepted,
    required this.message,
    required this.models,
  });

  final bool accepted;
  final String? message;
  final Map<String, ModelPrediction> models;

  /// Hasil dengan keyakinan tertinggi dipakai sebagai nama utama pada layar Hasil Scan.
  ModelPrediction? get best {
    ModelPrediction? top;
    for (final p in models.values) {
      if (p.predictedLabel.isEmpty) continue;
      if (top == null || p.confidence > top.confidence) top = p;
    }
    return top;
  }

  /// True bila kedua model menghasilkan spesies yang berbeda.
  bool get modelsDisagree {
    final labels = models.values.map((p) => p.predictedLabel).where((l) => l.isNotEmpty).toSet();
    return labels.length > 1;
  }
}

class ApiClient {
  static const Duration _timeout = Duration(seconds: 30);

  static Future<ServerResult> predict(String imagePath) async {
    final bytes = await File(imagePath).readAsBytes();
    final body = jsonEncode({'image': 'data:image/jpeg;base64,${base64Encode(bytes)}'});
    final res = await http
        .post(
          Uri.parse('${ServerConfig.baseUrl}/predict'),
          headers: {'Content-Type': 'application/json'},
          body: body,
        )
        .timeout(_timeout);
    if (res.statusCode != 200) {
      throw HttpException('Server menjawab dengan kode ${res.statusCode}.');
    }
    final json = jsonDecode(res.body) as Map<String, dynamic>;
    final status = (json['global_status'] ?? {}) as Map<String, dynamic>;
    final models = <String, ModelPrediction>{};
    final raw = (json['models'] ?? {}) as Map<String, dynamic>;
    for (final e in raw.entries) {
      models[e.key] = ModelPrediction.fromJson(e.value as Map<String, dynamic>);
    }
    return ServerResult(
      accepted: status['accepted'] == true,
      message: status['ood_reason'] as String?,
      models: models,
    );
  }

  /// Dipakai tombol "Tes koneksi" pada pengaturan server.
  static Future<List<String>> loadedModels(String baseUrl) async {
    final res = await http.get(Uri.parse('$baseUrl/models/status')).timeout(const Duration(seconds: 8));
    final json = jsonDecode(res.body) as Map<String, dynamic>;
    return ((json['loaded_models'] ?? []) as List).map((e) => e.toString()).toList();
  }
}
