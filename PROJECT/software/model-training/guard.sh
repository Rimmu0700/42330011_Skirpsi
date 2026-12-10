# Dipakai oleh run_*.sh dan jalankan_semua.sh. Menolak berjalan bila ada pengukuran lain
# atau container lain menyala, karena keduanya merusak hasil.
if [ -z "${UKUR_LOCK:-}" ]; then
  exec 9>/tmp/usada_ukur.lock
  if ! flock -n 9; then
    echo "GAGAL: pengukuran lain sedang berjalan. Tunggu sampai selesai, atau hentikan dulu."
    exit 1
  fi
  export UKUR_LOCK=1
  lain=$(docker ps --format '{{.Names}}' | grep -v '^usada$')
  if [ -n "$lain" ]; then
    echo "GAGAL: container lain sedang berjalan, hasil akan tercemar:"
    echo "$lain"
    exit 1
  fi
fi
