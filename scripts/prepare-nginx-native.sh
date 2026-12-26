#!/usr/bin/env bash
# Reuse the authorized image without starting an Nginx container.
source "$(dirname "$0")/common.sh"
if command -v nginx >/dev/null; then exit 0; fi
DEST="$ROOT/.runtime/nginx-native"
mkdir -p "$DEST/lib"
NAME=rikkei-ss12-bai04-nginx-extract
docker inspect "$NAME" >/dev/null 2>&1 && { echo "Extraction name already exists; refusing overwrite" >&2; exit 1; }
docker create --name "$NAME" nginx:1.30.9-alpine >/dev/null
trap 'docker rm "$NAME" >/dev/null' EXIT
docker cp "$NAME:/usr/sbin/nginx" "$DEST/nginx"
docker cp "$NAME:/etc/ssl/openssl.cnf" "$DEST/openssl.cnf"
docker cp -L "$NAME:/lib/ld-musl-x86_64.so.1" "$DEST/lib/"
for lib in libpcre2-8.so.0 libssl.so.3 libcrypto.so.3 libz.so.1; do
  docker cp -L "$NAME:/usr/lib/$lib" "$DEST/lib/"
done
OPENSSL_CONF="$DEST/openssl.cnf" "$DEST/lib/ld-musl-x86_64.so.1" --library-path "$DEST/lib" "$DEST/nginx" -v
