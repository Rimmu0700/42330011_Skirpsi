/// Empty label and confidence -1 mean the model gave no prediction when saved.
class HistoryEntry {
  const HistoryEntry({
    required this.id,
    required this.timestampMillis,
    required this.imagePath,
    required this.mobilenetLabel,
    required this.mobilenetConfidencePercent,
    required this.shufflenetLabel,
    required this.shufflenetConfidencePercent,
  });

  final String id;
  final int timestampMillis;
  final String imagePath;
  final String mobilenetLabel;
  final double mobilenetConfidencePercent;
  final String shufflenetLabel;
  final double shufflenetConfidencePercent;

  Map<String, dynamic> toJson() => {
        'id': id,
        'timestampMillis': timestampMillis,
        'imagePath': imagePath,
        'mobilenetLabel': mobilenetLabel,
        'mobilenetConfidencePercent': mobilenetConfidencePercent,
        'shufflenetLabel': shufflenetLabel,
        'shufflenetConfidencePercent': shufflenetConfidencePercent,
      };

  factory HistoryEntry.fromJson(Map<String, dynamic> json) => HistoryEntry(
        id: json['id'] as String,
        timestampMillis: json['timestampMillis'] as int,
        imagePath: json['imagePath'] as String,
        mobilenetLabel: json['mobilenetLabel'] as String,
        mobilenetConfidencePercent:
            (json['mobilenetConfidencePercent'] as num).toDouble(),
        shufflenetLabel: json['shufflenetLabel'] as String,
        shufflenetConfidencePercent:
            (json['shufflenetConfidencePercent'] as num).toDouble(),
      );
}
