const _months = [
  'Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun',
  'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des',
];

String two(int n) => n.toString().padLeft(2, '0');

/// Contoh: 12 Nov 2026
String formatDate(int millis) {
  final d = DateTime.fromMillisecondsSinceEpoch(millis);
  return '${d.day} ${_months[d.month - 1]} ${d.year}';
}

/// Contoh: 10.24
String formatTime(int millis) {
  final d = DateTime.fromMillisecondsSinceEpoch(millis);
  return '${two(d.hour)}.${two(d.minute)}';
}

/// Label kelompok pada layar Riwayat: Hari ini, Kemarin, atau tanggal.
String dayGroupLabel(int millis) {
  final now = DateTime.now();
  final today = DateTime(now.year, now.month, now.day);
  final d = DateTime.fromMillisecondsSinceEpoch(millis);
  final day = DateTime(d.year, d.month, d.day);
  final diff = today.difference(day).inDays;
  if (diff == 0) return 'Hari ini';
  if (diff == 1) return 'Kemarin';
  return formatDate(millis);
}
