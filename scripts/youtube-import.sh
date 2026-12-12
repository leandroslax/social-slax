#!/usr/bin/env bash
# Importa um vídeo do YouTube para os Cortes de vídeos longos.
# Uso: ./scripts/youtube-import.sh "https://www.youtube.com/watch?v=..."
# Token: ~/.slax-import-token (lido da EC2) ou variável SLAX_IMPORT_TOKEN.
set -euo pipefail
URL=${1:?uso: youtube-import.sh URL}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
YTDLP="$ROOT/.venv/bin/yt-dlp"; [ -x "$YTDLP" ] || YTDLP=$(command -v yt-dlp)
TOKEN=${SLAX_IMPORT_TOKEN:-$(cat "$HOME/.slax-import-token")}
command -v ffmpeg >/dev/null || { echo "ffmpeg ausente: brew install ffmpeg" >&2; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
"$YTDLP" --no-playlist -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]" --merge-output-format mp4 \
  -o "$TMP/%(title).80s.%(ext)s" "$URL"
FILE=$(ls "$TMP"/*.mp4 2>/dev/null | head -1)
[ -n "$FILE" ] || { echo "download falhou" >&2; exit 1; }
TITLE=$(basename "$FILE" .mp4)
SAFE="$TMP/import.mp4"; mv "$FILE" "$SAFE"; FILE="$SAFE"
curl -sS --fail-with-body \
  -F "file=@$FILE" -F "title=$TITLE" -F "source_url=$URL" \
  -H "Origin: https://social.slax.com.br" -H "X-Slax-Request: 1" \
  -H "X-Import-Token: $TOKEN" \
  https://social.slax.com.br/api/longcuts/import
