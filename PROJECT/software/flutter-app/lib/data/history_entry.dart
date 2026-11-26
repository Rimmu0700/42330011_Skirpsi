/// Label kosong dan keyakinan -1 berarti model tidak memberi prediksi saat disimpan.
class HistoryEntry {
  const HistoryEntry({
    required this.id,
    required this.timestampMillis,
    required this.imagePath,
    required this.mobilenetLabel,
    required this.mobilenetConfidencePercent,
    required this.efficientnetLabel,
    required this.efficientnetConfidencePercent,
  });

  final String id;
  final int timestampMillis;
  final String imagePath;
  final String mobilenetLabel;
  final double mobilenetConfidencePercent;
  final String efficientnetLabel;
  final double efficientnetConfidencePercent;

  /// Spesies utama: milik model dengan keyakinan tertinggi.
  String get primaryLabel {
    if (mobilenetLabel.isEmpty) return efficientnetLabel;
    if (efficientnetLabel.isEmpty) return mobilenetLabel;
    return mobilenetConfidencePercent >= efficientnetConfidencePercent ? mobilenetLabel : efficientnetLabel;
  }

  double get primaryConfidencePercent {
    if (mobilenetLabel.isEmpty) return efficientnetConfidencePercent;
    if (efficientnetLabel.isEmpty) return mobilenetConfidencePercent;
    return mobilenetConfidencePercent >= efficientnetConfidencePercent
        ? mobilenetConfidencePercent
        : efficientnetConfidencePercent;
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'timestampMillis': timestampMillis,
        'imagePath': imagePath,
        'mobilenetLabel': mobilenetLabel,
        'mobilenetConfidencePercent': mobilenetConfidencePercent,
        'efficientnetLabel': efficientnetLabel,
        'efficientnetConfidencePercent': efficientnetConfidencePercent,
      };

  factory HistoryEntry.fromJson(Map<String, dynamic> json) => HistoryEntry(
        id: json['id'] as String,
        timestampMillis: json['timestampMillis'] as int,
        imagePath: json['imagePath'] as String,
        mobilenetLabel: (json['mobilenetLabel'] ?? '') as String,
        mobilenetConfidencePercent: ((json['mobilenetConfidencePercent'] ?? -1) as num).toDouble(),
        efficientnetLabel: (json['efficientnetLabel'] ?? '') as String,
        efficientnetConfidencePercent: ((json['efficientnetConfidencePercent'] ?? -1) as num).toDouble(),
      );
}
