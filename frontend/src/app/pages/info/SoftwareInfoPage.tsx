import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { BrandLogo } from "../../../shared/branding";
import { api } from "../../client";
import { fmtDay } from "../../format";
import { ErrorBox, PageHead } from "../../ui";
import { APP_VERSION } from "./docs";

type Info = {
  name: string;
  version: string;
  released: string | null;
  status: string;
  license: string;
  schema: string | null;
  helpdesk: string;
};

export default function SoftwareInfoPage() {
  const { data, error } = useQuery({ queryKey: ["info"], queryFn: () => api.get<Info>("/api/info") });
  return (
    <>
      <PageHead title="Software-Info" />
      <section className="card">
        <BrandLogo product className="info-logo" />
        <ErrorBox error={error} />
        {data && data.version !== APP_VERSION && (
          <p className="alert" role="alert">
            Oberfläche und Server haben unterschiedliche Versionen. Bitte laden Sie die Seite neu. Bleibt der
            Hinweis bestehen, ist die Aktualisierung unvollständig.
          </p>
        )}
        {data && (
          <dl className="facts">
            <dt>Anwendung</dt>
            <dd>{data.name}</dd>
            <dt>Version</dt>
            <dd>{data.version}</dd>
            <dt>Stand</dt>
            <dd>{data.released ? fmtDay(data.released) : "–"}</dd>
            <dt>Status</dt>
            <dd>{data.status}</dd>
            <dt>Version der Oberfläche</dt>
            <dd>{APP_VERSION}</dd>
            <dt>Datenbankschema</dt>
            <dd>{data.schema ?? "–"}</dd>
            <dt>Hersteller</dt>
            <dd>VAMIREO</dd>
            <dt>Lizenz</dt>
            <dd>{data.license}</dd>
            <dt>Hilfe und Kontakt</dt>
            <dd>{data.helpdesk || "Nicht hinterlegt. Bitte wenden Sie sich an Ihre IT-Abteilung."}</dd>
          </dl>
        )}
        <div className="button-row">
          <Link className="button secondary" to="/sys/changelog">
            Changelog
          </Link>
          <Link className="button secondary" to="/sys/handbuch">
            Handbuch
          </Link>
        </div>
      </section>
    </>
  );
}
