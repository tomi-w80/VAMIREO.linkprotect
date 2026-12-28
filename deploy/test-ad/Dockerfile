# Fiktive Samba-Testdomäne – ausschließlich CI und lokale Entwicklung.
# Angepasst aus VAMIREO.recruiting/deploy/test-ad.
FROM ubuntu:24.04
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      samba samba-ad-dc samba-ad-provision samba-dsdb-modules samba-vfs-modules ldb-tools \
      krb5-user winbind ca-certificates \
 && rm -rf /var/lib/apt/lists/* /etc/samba/smb.conf
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 389 636 88/tcp 88/udp
HEALTHCHECK --interval=5s --timeout=5s --retries=60 CMD test -f /var/lib/samba/.provisioned && bash -c "</dev/tcp/127.0.0.1/636" || exit 1
ENTRYPOINT ["/entrypoint.sh"]
