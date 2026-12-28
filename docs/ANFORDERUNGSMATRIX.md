# Anforderungsmatrix

Stand 28.12.2026, Version 0.4.6. **Kein Abnahmenachweis.** Die Anforderungen stehen ausschließlich in [VAMIREO.sys](https://github.com/tomi-w80/VAMIREO.sys/blob/main/TECHNISCHE_ANFORDERUNGEN_VAMIREO.md), geprüft gegen Fassung 1.3.

- **Umgesetzt:** vorhanden und durch die genannten automatischen Tests oder den Stack-Durchlauf belegt. Die Abnahme durch den Auftraggeber steht aus.
- **Teilweise / Offen:** der fehlende Teil ist genannt.
- **Entfällt:** nicht anwendbar oder KANN ohne Bedarf im Pflichtenheft.

Backend-Tests (`test_…`) liegen in `backend/tests`, Browser-Tests (`*.spec.ts`) in `frontend/e2e`, übrige in `frontend/src`. Browser-Tests arbeiten mit simulierten API-Antworten.

Umgesetzt: 114, Teilweise: 17, Offen: 13, Entfällt: 13, Entscheidung: 12.

## Fachanforderungen

| ID | Stand | Nachweis und offene Punkte |
|---|---|---|
| LP-01 | Teilweise | `test_gateway_registers_all_links_of_a_mail`, `pmg/t/`; mit PMG-Quellcode geprüft. **Pilot auf dem echten Gateway offen** |
| LP-02 | Umgesetzt | `portal.spec.ts`, `test_no_open_redirect_or_sensitive_error` |
| LP-03 | Umgesetzt | `test_request_decide_notify`, `test_expired_allow_locks_again_and_expired_deny_no_longer_counts` |
| LP-04 | Umgesetzt | `test_precedence`, `test_plain_http_and_blocked_domain_cannot_be_approved`, `test_rules` |
| LP-05 | Umgesetzt | Keine Abrufe; lokale Sperrlisten per Import; `test_rules`. Automatische Aktualisierung offen (LP-OE06) |
| LP-06 | Umgesetzt | `test_url_and_signature`, `test_tampering_expiry_and_exact_domain`, `test_request_log_has_no_personal_data` |
| LP-07 | Umgesetzt | `pages.spec.ts`, `work.spec.ts` |
| LP-08 | Umgesetzt | `test_logo_validation_fail_closed`, Stack-Durchlauf |
| LP-09 | Umgesetzt | `test_request_decide_notify`, `test_queue_delivery_and_preferences`, `test_review_mail_to_shared_address`; Mailpit (Simulation) |
| LP-10 | Teilweise | Skripte im Stack getestet; Gateway: `install.t` (Installation, Update, Rückweg), Testmodus `linkprotect-check`. Lauf auf dem echten Gateway offen |
| LP-11 | Teilweise | Trennung umgesetzt; zentrale SSO und Abnahme im echten AD offen |
| LP-12 | Teilweise | `test_purge_removes_request_with_link`, `test_cleanup_honours_retention`; Fristen nicht freigegeben, Konten noch nicht löschbar |

## Technische Anforderungen

| TA-ID | Stand | Nachweis und offene Punkte |
|---|---|---|
| TA-G01 | Umgesetzt | `compose.yaml`; `scripts/test-stack.sh` |
| TA-G02 | Umgesetzt | Alle Dateien aus dem eigenen Image, CSP `default-src 'self'`; Durchlauf im echten Stack ohne CSP-Meldung |
| TA-G03 | Umgesetzt | Eigenes Repository; Verweise sind reine Links |
| TA-G04 | Teilweise | Eigener Projektname, Netze, Volumes, Port wählbar; Parallelbetrieb mit einer zweiten VAMIREO-Anwendung nicht getestet |
| TA-G05 | Umgesetzt | Oberfläche, Fehlermeldungen und Dokumentation deutsch, Code englisch |
| TA-G06 | Umgesetzt | UTC in der Datenbank, Anzeige und Tageszählung in Europe/Berlin; `format.ts`, `service.count` |
| TA-G07 | Umgesetzt | `test_request_log_has_no_personal_data`, `test_sys_log_contains_no_link_data`, `test_statistics_without_personal_data` |
| TA-G08 | Teilweise | axe auf allen 22 Seiten hell, dunkel und 360 px (`pages.spec.ts`); Prüfung mit Screenreader steht aus |
| TA-G09 | Umgesetzt | Keine sichtbaren Punkte ohne Funktion; `nav.test.ts` |
| TA-G10 | Umgesetzt | Geheimnisse nur in `.env` und `secrets/`; API gibt nur „gesetzt“ zurück; `test_configuration_and_test_mail` |
| TA-G11 | Teilweise | GPL-3.0-or-later, Hinweis in Software-Info; Lizenzprüfung aller Pakete steht aus |
| TA-B01 | Umgesetzt | Nur `proxy` veröffentlicht einen Port; `compose.yaml` |
| TA-B02 | Umgesetzt | Bilder liegen in der Datenbank, Abruf nur über die API; keine Dateiablage |
| TA-B03 | Umgesetzt | `.env.example`, `scripts/install.sh` erzeugt Schlüssel |
| TA-B04 | Umgesetzt | Healthcheck für alle sieben Dienste, Startreihenfolge; Stack-Test |
| TA-B05 | Umgesetzt | `scripts/install.sh`, `update.sh`, `backup.sh`, `restore.sh`, `uninstall.sh`; alle im Stack ausgeführt |
| TA-B06 | Umgesetzt | AES-256 mit gpg; Wiederherstellung auf leerem System mit gleicher Prüfsumme in 29 Sekunden (kleiner Testbestand) |
| TA-B07 | Teilweise | Python- und npm-Pakete fest, Systempakete werden beim Bau aktualisiert, Trivy in der CI; Basis-Images nicht per Digest festgelegt |
| TA-B08 | Umgesetzt | Fernet, Schlüssel nur in `.env`; `test_configuration_and_test_mail`, `test_ad_config_and_first_login` |
| TA-V01 | Umgesetzt | `VERSION`; Test `info.test.ts` prüft den Gleichstand |
| TA-V02 | Umgesetzt | `CHANGELOG.md`; `info.test.ts` |
| TA-V03 | Teilweise | Arbeitszweig; Pull Request und Tag erst nach Freigabe |
| TA-V04 | Teilweise | CI-Ergebnis je Commit auf GitHub; siehe TESTREPORT |
| TA-V05 | Offen | Keine Produktionsfreigabe |
| TA-K01 | Umgesetzt | `Topbar.tsx`; `pages.spec.ts`, `shell.spec.ts` |
| TA-K02 | Umgesetzt | `Topbar.tsx`; `shell.spec.ts` |
| TA-K03 | Umgesetzt | `shell.spec.ts` (Glocke), `test_notifications_are_private`; Abruf alle 60 Sekunden und bei Seitenwechsel |
| TA-K04 | Umgesetzt | `AccountPage.tsx`; `test_own_second_factor_renewal`, `test_avatar`, `sys.spec.ts` |
| TA-K05 | Umgesetzt | `shell.spec.ts` (Profilmenü) |
| TA-K06 | Umgesetzt | Kopfzeile `#20252b` |
| TA-N01 | Umgesetzt | `shell.spec.ts`; Reiter erscheinen nach Rechten. Da ein Konto nur einem Bereich angehört, sieht es neben seinem Bereich höchstens „Info“ |
| TA-N02 | Umgesetzt | `shell.spec.ts` (Gruppen und Einklappen) |
| TA-N03 | Umgesetzt | `nav.test.ts`, `shell.spec.ts` (nur Sys) |
| TA-N04 | Umgesetzt | `shell.spec.ts` (Schublade) |
| TA-N05 | Umgesetzt | `aria-current`, Tastatur; `shell.spec.ts` |
| TA-N06 | Umgesetzt | `shell/nav.ts`; `nav.test.ts` |
| TA-F01 | Teilweise | Violett `#51416f`; Bestätigung offen (LP-OE02) |
| TA-F02 | Umgesetzt | `tokens.test.ts` prüft alle Farbpaare hell und dunkel |
| TA-F03 | Umgesetzt | `tokens.css`; `tokens.test.ts` findet feste Farbwerte |
| TA-F04 | Umgesetzt | ARCHITEKTUR, Abschnitt 7 |
| TA-Q01 | Umgesetzt | `shell.spec.ts` |
| TA-Q02 | Umgesetzt | Sys → Einstellungen; `test_settings_apply_and_are_logged` |
| TA-Q03 | Umgesetzt | `settings_store.AppLink`; `test_settings_apply_and_are_logged` |
| TA-Q04 | Umgesetzt | `shell.spec.ts` |
| TA-D01 | Umgesetzt | `theme-init.js`; `shell.spec.ts` (Farbschema vor dem Zeichnen) |
| TA-D02 | Umgesetzt | `pages.spec.ts` (360 px ohne Überlauf, 44 px) |
| TA-D03 | Umgesetzt | Systemschriften |
| TA-S01 | Umgesetzt | `test_info_for_everyone`, `shell.spec.ts` |
| TA-S02 | Umgesetzt | `test_every_endpoint_declares_exactly_one_right`, `test_fine_grained_rights` |
| TA-S03 | Umgesetzt | `test_settings_apply_and_are_logged`, `test_custom_role_lifecycle` |
| TA-O01 | Umgesetzt | Kopfzeile, Portal, E-Mails; PDF-Dokumente erzeugt die Anwendung nicht |
| TA-O02 | Umgesetzt | `test_logo_validation_fail_closed`; mit echtem ClamAV im Stack |
| TA-O03 | Umgesetzt | Kopfzeile, Anmeldung, Portal; E-Mails sind reiner Text ohne Logo |
| TA-O04 | Umgesetzt | `test_logo_validation_fail_closed` |
| TA-O05 | Umgesetzt | Anmeldeseite, Software-Info, Handbuch, App-Symbol |
| TA-O06 | Entfällt | KANN; vom Pflichtenheft nicht verlangt |
| TA-A01 | Umgesetzt | `test_forced_change_totp_and_separation`, `test_ad_config_and_first_login` |
| TA-A02 | Umgesetzt | Ein Formular; `test_ad_config_and_first_login` |
| TA-A03 | Umgesetzt | `test_reviewer_and_new_user`, `test_ad_config_and_first_login` |
| TA-A04 | Umgesetzt | `test_no_escalation_by_limited_admin`, `test_guards_reject_anonymous_and_wrong_role` |
| TA-A05 | Umgesetzt | `test_ad_import_copy_and_explicit_conversion` |
| TA-L01 | Teilweise | Gegen Samba-Test-AD (Simulation) bestanden; Abnahme im echten AD offen |
| TA-L02 | Umgesetzt | `test_tls_before_bind` (falscher Host, fremde CA, abgelaufen), `test_samba_ad_end_to_end` |
| TA-L03 | Umgesetzt | Nur Leseoperationen; Rechte des Dienstkontos legt die AD-Administration fest |
| TA-L04 | Umgesetzt | `test_samba_ad_end_to_end` (verschachtelt, nicht in Gruppe) |
| TA-L05 | Umgesetzt | `test_ad_config_and_first_login` |
| TA-L06 | Umgesetzt | `test_ad_import_copy_and_explicit_conversion` |
| TA-L07 | Umgesetzt | `test_ad_unavailable_on_revalidation`, `test_background_polling_does_not_extend_session` |
| TA-L08 | Umgesetzt | `test_ad_unavailable_on_revalidation` |
| TA-L09 | Umgesetzt | `sys.spec.ts` (Verzeichnisdienst testen), `test_samba_ad_end_to_end` |
| TA-P01 | Umgesetzt | `test_directory_account_never_gets_sys_rights` |
| TA-P01a | Umgesetzt | Ein Konto gehört genau einem Bereich an |
| TA-P02 | Umgesetzt | `test_forced_change_totp_and_separation` |
| TA-P03 | Umgesetzt | `test_forced_change_totp_and_separation`; keine Einstellung zum Abschalten |
| TA-P04 | Umgesetzt | `scripts/install.sh`; im Stack ausgeführt |
| TA-P05 | Umgesetzt | `test_password_and_mfa_reset`, `test_command_line`; ADMINISTRATION 6.4 |
| TA-P06 | Umgesetzt | `test_forced_change_totp_and_separation` |
| TA-P07 | Entfällt | KANN; strenger umgesetzt: Zwei-Faktor ist für alle lokalen Konten Pflicht |
| TA-R01 | Umgesetzt | `test_every_change_needs_origin_and_csrf`, `test_session_expiry_and_throttle`, `test_settings_apply_and_are_logged` |
| TA-R02 | Umgesetzt | `test_session_expiry_and_throttle`, `test_real_ip_only_when_configured` |
| TA-R03 | Umgesetzt | `test_every_endpoint_declares_exactly_one_right`, `test_catalogue_is_enforced_somewhere` |
| TA-R04 | Umgesetzt | `test_audit_is_append_only_except_retention`, `test_custom_role_lifecycle` |
| TA-SSO01 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO02 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO03 | Offen | Lokale Anmeldung ist unabhängig vorhanden; Anbindung an den Anmeldedienst fehlt; laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO04 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO05 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO06 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO07 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO08 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO09 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO10 | Offen | Zentraler Anmeldedienst existiert noch nicht (TA-OE-11); laut Auftraggeber derzeit nicht notwendig (A-01) |
| TA-SSO11 | Umgesetzt | Direkte LDAP-Anmeldung arbeitet ohne Anmeldedienst |
| TA-SSO12 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO13 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO14 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO15 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO16 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO17 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO18 | Entfällt | Betrifft den zentralen Anmeldedienst, nicht diese Anwendung |
| TA-SSO19 | Teilweise | `test_samba_kerberos_end_to_end` gegen Test-AD (Simulation); Terminalserver offen |
| TA-SSO20 | Umgesetzt | `test_keytab_parser`, `test_windows_config_replay_access_and_revocation` |
| TA-SSO21 | Umgesetzt | `test_samba_kerberos_end_to_end` |
| TA-SSO22 | Umgesetzt | `test_windows_config_replay_access_and_revocation` |
| TA-SSO23 | Umgesetzt | `test_directory_account_never_gets_sys_rights` |
| TA-SSO24 | Umgesetzt | Sys → Windows-Anmeldung, eigener Menüpunkt; `test_windows_config_replay_access_and_revocation` |
| TA-SSO25 | Umgesetzt | `sys.spec.ts` (Windows-Anmeldung) |
| TA-SSO26 | Umgesetzt | `test_windows_config_replay_access_and_revocation` |
| TA-SSO27 | Teilweise | ADMINISTRATION 4.2; Verteilung in der Zielumgebung offen |
| TA-I01 | Umgesetzt | `test_avatar` |
| TA-I02 | Umgesetzt | `test_avatar` |
| TA-M01 | Umgesetzt | `test_configuration_and_test_mail`; STARTTLS mit eigener CA gegen Mailpit (Simulation). Internes Relay ohne Verschlüsselung: `test_internal_relay_needs_confirmation_and_never_logs_in` (Abweichung A-04, freigegeben) |
| TA-M02 | Umgesetzt | `test_configuration_and_test_mail` |
| TA-M03 | Umgesetzt | `test_retry_then_failed_with_hint_to_admin`, `test_interrupted_delivery_is_resumed` |
| TA-M04 | Umgesetzt | `mail/outbox.queue_mail` |
| TA-M05 | Umgesetzt | `test_templates`, `test_placeholder_values_are_neutralised` |
| TA-M06 | Umgesetzt | `test_queue_delivery_and_preferences` |
| TA-M07 | Umgesetzt | `test_update_notice_once_per_version` |
| TA-M08 | Teilweise | Je Art abschaltbar, `test_queue_delivery_and_preferences`; Basisadresse steht in `.env` statt in Sys (Abweichung A-02, vorerst akzeptiert) |
| TA-M09 | Umgesetzt | Mailpit im Stack-Durchlauf, im Testreport gekennzeichnet |
| TA-M10 | Entfällt | KANN; vom Pflichtenheft nicht verlangt |
| TA-SI01 | Umgesetzt | `test_info_for_everyone`, `pages.spec.ts` |
| TA-SI02 | Umgesetzt | `shell.spec.ts` (abweichende Serverversion) |
| TA-C01 | Umgesetzt | `info.test.ts`, `pages.spec.ts` |
| TA-C02 | Umgesetzt | `docs.ts`, `test_update_notice_once_per_version` |
| TA-C03 | Umgesetzt | `test_update_notice_once_per_version` |
| TA-H01 | Umgesetzt | `docs/BENUTZERHANDBUCH.md`, `docs/ADMINISTRATION.md` |
| TA-H02 | Umgesetzt | Beim Bauen eingebettet, Version und Stand im Kopf; `info.test.ts` |
| TA-H03 | Umgesetzt | CI-Job `handbook` gibt im Pull Request einen Hinweis |
| TA-H04 | Umgesetzt | `shell.spec.ts` (Handbuchsuche), `info.test.ts` |
| TA-H05 | Umgesetzt | `info.test.ts` |
| TA-H06 | Umgesetzt | `shell.spec.ts` (Druck); PDF aus Chromium angesehen. Seitenzahlen hängen vom Browser ab |
| TA-H07 | Umgesetzt | `help.ts`; `help.test.ts`, `shell.spec.ts` |
| TA-H08 | Offen | SOLL; Handbuch enthält keine Bildschirmfotos (ARCHITEKTUR, Abschnitt 8) |
| TA-H09 | Umgesetzt | `shell.spec.ts` (Administrationshandbuch nur mit Sys-Rechten) |
| TA-W01 | Umgesetzt | `shell.spec.ts` (Manifest) |
| TA-W02 | Umgesetzt | `shell.spec.ts` (Service Worker) |
| TA-W03 | Umgesetzt | `sw.js`, Hinweis in der Oberfläche; `shell.spec.ts` (abweichende Serverversion) |
| TA-W04 | Offen | Anleitung vorhanden; Test auf echten Geräten steht aus |
| TA-W05 | Teilweise | Gleiche Adresse und gleiches Cookie; Test auf echten Geräten steht aus |
| TA-W06 | Entfällt | KANN; vom Pflichtenheft nicht verlangt |
| TA-W07 | Entfällt | KANN; vom Pflichtenheft nicht verlangt |
| TA-BN01 | Umgesetzt | `test_request_decide_notify` |
| TA-BN02 | Umgesetzt | Text enthält nur die Domain; `test_notifications_are_private` |
| TA-BN03 | Umgesetzt | `test_cleanup_honours_retention` |
| TA-BN04 | Umgesetzt | Kein Web Push |
| TA-X01 | Teilweise | `deploy/nginx.conf.template`, im Stack geprüft; HSTS wirkt erst mit HTTPS-Proxy, ZAP offen |
| TA-X02 | Teilweise | `test_logo_validation_fail_closed`, echter ClamAV; bei Befund Abweisung statt Quarantäne (Abweichung A-03, vorerst akzeptiert) |
| TA-X03 | Entfällt | Es gibt keine HTML-Editoren; Eingaben sind reiner Text |
| TA-X04 | Umgesetzt | Datenbank-Trigger; `test_audit_is_append_only_except_retention` |
| TA-X05 | Umgesetzt | `test_request_log_has_no_personal_data`, `test_exception_text_is_not_logged` |
| TA-X06 | Teilweise | `docs/DATENSCHUTZ.md` als Entwurf; Freigabe durch den Verantwortlichen offen |
| TA-X07 | Teilweise | Rechte je Endpunkt geprüft; ZAP nicht ausgeführt |
| TA-T01 | Umgesetzt | `.github/workflows/ci.yml` |
| TA-T02 | Umgesetzt | Alle genannten Pflichttests vorhanden, siehe TESTREPORT |
| TA-T03 | Umgesetzt | TESTREPORT |
| TA-Z01 | Teilweise | Anmeldung, AD-Client, Kerberos, Symbole und Gestaltung aus recruiting übernommen; Rückfluss in die Vorlage offen |
| TA-OE-01 | Entscheidung | Eingehalten, siehe TA-P01 |
| TA-OE-02 | Entscheidung | Eingehalten, siehe TA-P03 |
| TA-OE-03 | Entscheidung | Eingehalten, siehe TA-K01 und TA-O05 |
| TA-OE-04 | Entscheidung | Anbindung offen, siehe TA-SSO01 |
| TA-OE-05 | Entscheidung | Eingehalten, siehe TA-G03 |
| TA-OE-06 | Entscheidung | Vorschlag übernommen, siehe TA-H06 |
| TA-OE-07 | Entscheidung | Vorschlag übernommen, Farbe ist fest |
| TA-OE-08 | Entscheidung | Eingehalten, siehe TA-G11 |
| TA-OE-09 | Entscheidung | Eingehalten, siehe ARCHITEKTUR |
| TA-OE-10 | Entscheidung | Eingehalten, siehe TA-BN04 |
| TA-OE-11 | Entscheidung | Offen beim Auftraggeber |
| TA-OE-12 | Entscheidung | Umgesetzt, Abnahme offen, siehe TA-SSO19 |
