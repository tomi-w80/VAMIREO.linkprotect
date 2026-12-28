import { PageHead } from "../../ui";
import { AuditLog } from "../AuditLog";

export default function WorkAuditPage() {
  return (
    <>
      <PageHead
        title="Protokoll"
        intro="Fachliche Aktionen zu Links, Freigaben und Regeln. Zieladressen werden nicht protokolliert."
      />
      <AuditLog source="/api/work/audit" />
    </>
  );
}
