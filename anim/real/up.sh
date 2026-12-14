#!/bin/sh
# up.sh FILE SIGNED_URL  -> resumable upload to vidIQ GCS
F="$1"; U="$2"; N=$(wc -c < "$F" | tr -d ' ')
X=$(curl -sS -m 60 -o /dev/null -D - -X POST -H "x-goog-resumable: start" -H "x-upload-content-type: video/mp4" -H "x-upload-content-length: $N" -H "Content-Length: 0" "$U" | tr -d '\r' | grep -i '^location:' | tail -n1 | sed 's/^[^:]*: *//')
[ -n "$X" ] || { echo "no session"; exit 1; }
curl -sS -o /dev/null -w "%{http_code}\n" -X PUT -T "$F" "$X"
