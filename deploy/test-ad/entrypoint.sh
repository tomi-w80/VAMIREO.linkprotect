#!/bin/bash
# Ausschließlich synthetische Testkonten. Keine reguläre Bereitstellung.
set -euo pipefail
REALM=TESTAD.VAMIREO.TEST
DOMAIN=TESTAD
ADMINPASS="Only-TestAdmin-2026!"
USERPASS="Only-TestUser-2026!"
CERTS=/var/lib/samba/test-tls
install -d -m 700 "$CERTS"
install -m 600 /certs/server.key "$CERTS/server.key"
install -m 644 /certs/server.crt /certs/ca.crt "$CERTS/"
if [ ! -f /var/lib/samba/private/sam.ldb ]; then
  samba-tool domain provision --server-role=dc --use-rfc2307 --dns-backend=NONE \
    --realm="$REALM" --domain="$DOMAIN" --adminpass="$ADMINPASS" \
    --option="tls enabled = yes" --option="tls keyfile = $CERTS/server.key" \
    --option="tls certfile = $CERTS/server.crt" --option="tls cafile = $CERTS/ca.crt" \
    --option="ldap server require strong auth = yes" --option="server services = -dns" \
    --option="dns update command = /bin/true"
  samba-tool ou add "OU=Testkonten"
  samba-tool group add VAMIREO-linkprotect
  samba-tool group add Linkprotect-Untergruppe
  samba-tool group add Andere-Anwendung
  samba-tool group addmembers VAMIREO-linkprotect Linkprotect-Untergruppe
  for USER in svc-linkprotect direct.test nested.test denied.test disabled.test; do
    samba-tool user create "$USER" "$USERPASS" --use-username-as-cn --userou="OU=Testkonten" --given-name=Synthetic --surname=Account
  done
  samba-tool group addmembers VAMIREO-linkprotect direct.test,disabled.test
  samba-tool group addmembers Linkprotect-Untergruppe nested.test
  samba-tool group addmembers Andere-Anwendung denied.test
  samba-tool user disable disabled.test
  touch /var/lib/samba/.provisioned
fi
exec samba --foreground --no-process-group --debug-stdout -d 1
