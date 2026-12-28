import { PageHead } from "../../ui";
import { releases } from "./docs";
import { Markdown } from "./Markdown";

const RELEASES = releases();

export default function ChangelogPage() {
  return (
    <>
      <PageHead title="Changelog" intro="Änderungen je Version, die neueste zuerst." />
      {RELEASES.map((r, i) => (
        <details className="card release" key={r.version} open={i === 0}>
          <summary>
            <h2>Version {r.version}</h2>
            <span className="muted">
              {r.date}
              {r.version === __APP_VERSION__ && " · installiert"}
            </span>
          </summary>
          <Markdown source={r.body} />
        </details>
      ))}
    </>
  );
}
