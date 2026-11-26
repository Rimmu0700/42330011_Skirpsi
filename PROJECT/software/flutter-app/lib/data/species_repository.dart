/// Penanda teks yang belum diverifikasi. Teks yang diawali "[" ditampilkan dengan sorotan cyan pada aplikasi.
const String kPending = '[Belum diverifikasi, isi dari literatur yang dirujuk pada proposal]';

class Species {
  const Species({
    required this.classLabel,
    required this.scientificName,
    this.commonName,
    this.description = kPending,
    this.funFactTitle = 'Fun fact belum tersedia',
    this.funFact = kPending,
  });

  /// Sama dengan nama folder kelas pada dataset dan nilai "predicted" dari server.
  final String classLabel;
  final String scientificName;
  final String? commonName;
  final String description;
  final String funFactTitle;
  final String funFact;

  /// Nama utama pada layar: nama umum bila ada, bila tidak nama ilmiah.
  String get displayName => commonName ?? scientificName;
}

/// Isi deskripsi dan fun fact HARUS diganti dengan teks dari sumber yang sudah diverifikasi.
/// Nama umum hanya diisi bila yakin, sisanya dibiarkan kosong agar aplikasi memakai nama ilmiah.
class SpeciesRepository {
  static const List<Species> all = [
    Species(classLabel: 'Alpinia_galangaL_willdangiberaceae', scientificName: 'Alpinia galanga', commonName: 'Lengkuas'),
    Species(classLabel: 'Antidesma_bunius_L_Spreng', scientificName: 'Antidesma bunius', commonName: 'Buni'),
    Species(classLabel: 'Blumea_balsamifera_L_DC', scientificName: 'Blumea balsamifera', commonName: 'Sembung'),
    Species(classLabel: 'Cinnamomum_verum_JPresl', scientificName: 'Cinnamomum verum', commonName: 'Kayu manis'),
    Species(classLabel: 'Curcuma_sylvatica_vahl_Zingiberaceae', scientificName: 'Curcuma sylvatica'),
    Species(classLabel: 'Erythrina_hypaphorus_Boerl_ex_Koord', scientificName: 'Erythrina hypaphorus'),
    Species(classLabel: 'Euchresta_horsfieldii_Lesch_Benn', scientificName: 'Euchresta horsfieldii'),
    Species(classLabel: 'Graptophyllum_pictum_L_Griff', scientificName: 'Graptophyllum pictum', commonName: 'Daun ungu'),
    Species(classLabel: 'Justicia_gendarussa_Burmf', scientificName: 'Justicia gendarussa', commonName: 'Gendarusa'),
    Species(classLabel: 'Piper_betle_L', scientificName: 'Piper betle', commonName: 'Sirih'),
    Species(classLabel: 'Symphytum_officinale_Lboraginaceae', scientificName: 'Symphytum officinale', commonName: 'Comfrey'),
    Species(classLabel: 'Tabernaemontana_sp', scientificName: 'Tabernaemontana sp.'),
    Species(classLabel: 'Zingiber_Purpureum_Roxb', scientificName: 'Zingiber purpureum', commonName: 'Bangle'),
    Species(classLabel: 'Zingiber_officinale_Roxb', scientificName: 'Zingiber officinale', commonName: 'Jahe'),
    Species(classLabel: 'amomum_compactum_solex_manton', scientificName: 'Amomum compactum', commonName: 'Kapulaga'),
    Species(classLabel: 'anredera_cordifolia_ten_steenis', scientificName: 'Anredera cordifolia', commonName: 'Binahong'),
    Species(classLabel: 'plantago_major_Lplantaginaceae', scientificName: 'Plantago major', commonName: 'Sendok-sendok'),
  ];

  static Species? findByLabel(String label) {
    for (final s in all) {
      if (s.classLabel == label) return s;
    }
    return null;
  }

  /// Bila label tidak dikenal, tampilkan labelnya apa adanya agar tidak ada nama yang dikarang.
  static Species resolve(String label) =>
      findByLabel(label) ?? Species(classLabel: label, scientificName: label.replaceAll('_', ' '));
}
