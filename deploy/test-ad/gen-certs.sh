#!/bin/bash
# Frische, nur für die CI verwendete Zertifikate, nicht einchecken.
set -euo pipefail
umask 077
OUT="${1:-$(dirname "$0")/certs}"
mkdir -p "$OUT"
cd "$OUT"
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=VAMIREO Linkprotect Synthetic Test CA" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -addext "subjectKeyIdentifier=hash" -keyout ca.key -out ca.crt 2>/dev/null
openssl req -newkey rsa:2048 -nodes -subj "/CN=dc.testad.vamireo.test" -keyout server.key -out server.csr 2>/dev/null
printf '%s\n' 'subjectAltName=DNS:dc.testad.vamireo.test' 'extendedKeyUsage=serverAuth' \
   'keyUsage=critical,digitalSignature,keyEncipherment' 'basicConstraints=CA:FALSE' \
   'authorityKeyIdentifier=keyid' 'subjectKeyIdentifier=hash' > ext.cnf
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 2 \
  -extfile ext.cnf -out server.crt 2>/dev/null
rm -f server.csr ext.cnf ca.srl
