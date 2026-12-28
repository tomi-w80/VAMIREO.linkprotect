import { PageHead } from "../../ui";
import { AuditLog } from "../AuditLog";

export default function SysAuditPage() {
  return (
    <>
      <PageHead
        title="Audit-Protokoll"
        intro="Anmeldungen und Änderungen im Sys-Bereich. Einträge können nicht verändert werden; fachliche Linkdaten erscheinen hier nicht."
      />
      <AuditLog source="/api/sys/audit" />
    </>
  );
}
