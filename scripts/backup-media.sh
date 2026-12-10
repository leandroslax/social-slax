#!/usr/bin/env bash
# Backup local das mídias (cortes longos, capas e renders) com retenção de 7 dias.
set -euo pipefail
DEST=/opt/slax-social/backups
VOL=$(docker volume inspect slax-social-ohio_media_data --format '{{.Mountpoint}}')
mkdir -p "$DEST"
ts=$(date -u +%Y%m%dT%H%M%SZ)
tar czf "$DEST/media-$ts.tar.gz" -C "$VOL" longcuts covers reshare 2>/dev/null || true
size=$(stat -c%s "$DEST/media-$ts.tar.gz" 2>/dev/null || echo 0)
if [ "$size" -lt 1024 ]; then
  echo "backup vazio: verifique $VOL" >&2
  rm -f "$DEST/media-$ts.tar.gz"
  exit 1
fi
find "$DEST" -name 'media-*.tar.gz' -mtime +7 -delete
ls -1t "$DEST"/media-*.tar.gz 2>/dev/null | tail -n +8 | xargs -r rm -f
echo "backup: $DEST/media-$ts.tar.gz ($size bytes)"
