#!/bin/sh
# Bindet VAMIREO.linkprotect in die vorhandene Defang-Aktion eines Proxmox Mail Gateway ein.
#   sh pmg/install.sh              installieren oder aktualisieren
#   sh pmg/install.sh --entfernen  urspruengliche Defang.pm wiederherstellen
# Bestehende Regeln arbeiten danach unveraendert weiter. Erst eine Regel mit dem Modus
# "linkprotect" oder "inert" nutzt die neue Funktion.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=${LINKPROTECT_ROOT:-} # nur fuer Tests
perl_dir=$root/usr/share/perl5
defang=$perl_dir/PMG/RuleDB/Defang.pm
own=$perl_dir/PMG/LinkProtect
original=$own/DefangOriginal.pm
config=$root/etc/pmg/linkprotect.json
backup=$root/var/backups/linkprotect
services="pmg-smtp-filter pmgdaemon pmgproxy"

die() { echo "Fehler: $*" >&2; exit 1; }
is_ours() { grep -q '^require PMG::LinkProtect::DefangOriginal;' "$1"; }
restart() {
  [ -z "$root" ] || return 0
  # shellcheck disable=SC2086 # Liste von Diensten
  systemctl restart $services
  sleep 3
  # shellcheck disable=SC2086
  systemctl is-active --quiet $services
}
# Ersetzt in einem Schritt, damit nie eine halbe Datei gelesen wird.
put() { install -m 0644 "$1" "$2.neu"; mv -f "$2.neu" "$2"; }

[ -n "$root" ] || [ "$(id -u)" = 0 ] || die "Bitte als root ausfuehren."
[ -f "$defang" ] || die "Keine Defang-Aktion gefunden ($defang). Dieses Paket erweitert eine vorhandene."

if [ "${1:-}" = --entfernen ]; then
  is_ours "$defang" || die "linkprotect ist nicht eingebunden."
  if [ -z "$root" ]; then
    echo "Voraussetzung: Keine Aktion nutzt noch die Modi linkprotect oder inert."
    printf 'Zum Fortfahren ENTFERNEN eingeben: '
    read -r answer
    [ "$answer" = ENTFERNEN ] || die "Abgebrochen."
  fi
  put "$original" "$defang"
  restart || die "Dienste pruefen: systemctl status $services"
  rm -rf "$own" "$perl_dir/PMG/LinkProtect.pm"
  echo "Urspruengliche Defang.pm ist wieder aktiv. $config und $backup bleiben erhalten."
  exit 0
fi
[ $# -eq 0 ] || die "Unbekannte Option: $1"

# 1. Alles in einem Pruefverzeichnis zusammenstellen und mit den Modulen des Gateways laden.
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT INT TERM
cp -R "$here/lib/PMG" "$stage/"
if is_ours "$defang"; then current=$original; else current=$defang; fi
[ -f "$current" ] || die "Die urspruengliche Defang.pm fehlt ($current)."
cp "$current" "$stage/PMG/LinkProtect/DefangOriginal.pm"
perl -I"$stage" ${root:+-I"$perl_dir"} -e '
  use strict; use warnings;
  use PMG::RuleDB; use IO::Socket::SSL; # PMG::RuleDB first: the action does not load on its own
  my $modes = PMG::RuleDB::Defang->properties->{"defang-mode"}{enum};
  die "Modus fehlt\n" if 2 != grep { /^(?:linkprotect|inert)$/ } @$modes;
  my $mail = MIME::Entity->build(Type => "text/html", Data => q{<a href="https://example.org/">x</a>});
  PMG::LinkProtect::protect($mail, 1);
  die "Selbsttest fehlgeschlagen\n" if $mail->as_string =~ m{https?://};
' || die "Selbsttest fehlgeschlagen. Es wurde nichts veraendert."
echo "Selbsttest bestanden."

# 2. Zugang zum Portal
if [ ! -f "$config" ]; then
  printf 'Adresse des Portals (https://...): '
  read -r url
  printf 'GATEWAY_KEY aus der .env des Linkprotect-Servers (Eingabe unsichtbar): '
  if [ -t 0 ]; then stty -echo; read -r key; stty echo; echo; else read -r key; fi
  (umask 077; printf '{"public_url": "%s", "gateway_key": "%s"}\n' "$url" "$key" >"$stage/config")
  perl -I"$here/lib" -MPMG::LinkProtect -e 'PMG::LinkProtect::config($ARGV[0])' "$stage/config" ||
    die "Angaben ungueltig. Es wurde nichts veraendert."
  # Der Mailfilter laeuft nicht als root und muss die Datei lesen.
  if [ -n "$root" ]; then install -m 0640 "$stage/config" "$config"
  else install -m 0640 -o root -g pmg-smtp-filter "$stage/config" "$config"; fi
fi

# 3. Sichern und aktivieren
mkdir -p "$own" "$backup"
if ! is_ours "$defang"; then cp -p "$defang" "$backup/Defang.pm.$(date +%Y%m%d-%H%M%S)"; fi
[ "$current" = "$original" ] || put "$current" "$original"
put "$stage/PMG/LinkProtect/Rewrite.pm" "$own/Rewrite.pm"
put "$stage/PMG/LinkProtect.pm" "$perl_dir/PMG/LinkProtect.pm"
put "$stage/PMG/RuleDB/Defang.pm" "$defang"
if ! restart; then
  put "$original" "$defang"
  restart || true
  die "Ein Dienst startete nicht. Die urspruengliche Defang.pm ist wieder aktiv. Protokoll: journalctl -u pmg-smtp-filter"
fi
echo "Installiert. Bestehende Regeln sind unveraendert."
[ -n "$root" ] || perl "$here/linkprotect-check" || echo "Das Portal ist noch nicht erreichbar; bitte vor dem Pilotbetrieb beheben."
