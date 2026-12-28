"""Real local TLS sockets, no real AD; reject foreign CA, wrong host, expiry."""

import socket
import ssl
import threading
from datetime import UTC, datetime, timedelta

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from app.authn.directory import Directory, DirectorySettings, DirectoryUnavailable


def cert_pair(tmp_path, host="localhost", expired=False):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic Test CA")])
    date = datetime.now(UTC)
    ca = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(date - timedelta(days=30))
        .not_valid_after(date + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    leaf_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, host)])
    leaf = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(name)
        .public_key(leaf_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(date - timedelta(days=5))
        .not_valid_after(date + timedelta(days=-1 if expired else 2))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        .sign(key, hashes.SHA256())
    )
    certfile = tmp_path / "cert.pem"
    keyfile = tmp_path / "key.pem"
    certfile.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    keyfile.write_bytes(
        leaf_key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    return ca.public_bytes(serialization.Encoding.PEM).decode(), certfile, keyfile


class LocalTls:
    def __init__(self, cert, key):
        self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.ctx.load_cert_chain(cert, key)
        self.sock = socket.create_server(("127.0.0.1", 0))
        self.sock.settimeout(0.2)
        self.port = self.sock.getsockname()[1]
        self.received = False
        self.stop = False
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        while not self.stop:
            try:
                raw, _ = self.sock.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            try:
                raw.settimeout(2)
                with self.ctx.wrap_socket(raw, server_side=True) as tls:
                    self.received = bool(tls.recv(1024))
            except (ssl.SSLError, OSError):
                pass
            finally:
                raw.close()

    def close(self):
        self.stop = True
        self.sock.close()
        self.thread.join(timeout=3)


def client(ca, port):
    return Directory(
        DirectorySettings(
            hosts=("localhost",),
            port=port,
            security="ldaps",
            base_dn="DC=example,DC=test",
            bind_dn="CN=svc,DC=example,DC=test",
            bind_password="synthetic-only",
            user_filter="(objectClass=user)",
            access_group_dn="CN=Test,DC=example,DC=test",
            nested_groups=True,
            mode="active_directory",
            active_filter=None,
            attr_username="sAMAccountName",
            attr_directory_id="objectGUID",
            attr_first_name="givenName",
            attr_last_name="sn",
            attr_email="mail",
            ca_certificates_pem=ca,
            timeout=2,
        )
    )


@pytest.mark.parametrize("case", ["valid", "wrong_host", "expired", "foreign_ca"])
def test_tls_before_bind(tmp_path, case):
    ca, cert, key = cert_pair(
        tmp_path, host="bad.example.test" if case == "wrong_host" else "localhost", expired=case == "expired"
    )
    srv = LocalTls(cert, key)
    try:
        verify_ca = ca
        if case == "foreign_ca":
            other = tmp_path / "other"
            other.mkdir()
            verify_ca, _, _ = cert_pair(other)
        with pytest.raises(DirectoryUnavailable) as exc:
            client(verify_ca, srv.port).test_connection()
        if case == "valid":
            assert exc.value.code != "certificate_error"
        else:
            assert exc.value.code == "certificate_error"
    finally:
        srv.close()
    assert srv.received == (case == "valid")
