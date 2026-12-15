import { useEffect } from "react";
import { api } from "./api/client";
import { useLoad, useRoute } from "./hooks";
import { AuditPage } from "./pages/AuditPage";
import { CheckPage } from "./pages/CheckPage";
import { DecisionPage, DecisionsPage } from "./pages/DecisionsPage";
import { RatesPage } from "./pages/RatesPage";

const PAGES = [
  ["", "Check pay"],
  ["audit", "Payroll audit"],
  ["decisions", "Past decisions"],
  ["rates", "Rates and law"],
] as const;

export function App() {
  const [page = "", id] = useRoute();
  const title = PAGES.find(([path]) => path === page)?.[1] ?? "Page not found";
  const deployment = useLoad(api.deployment).data;
  const demo = deployment?.public ?? false;

  useEffect(() => {
    document.title = `${title} · WageCheck`;
    window.scrollTo(0, 0);
  }, [title, id]);

  return (
    <>
      <header className="top">
        <a className="brand" href="#/">
          <mark>Wage</mark>Check
        </a>
        <nav aria-label="Pages">
          {PAGES.map(([path, label]) => (
            <a key={path} href={`#/${path}`} aria-current={path === page ? "page" : undefined}>
              {label}
            </a>
          ))}
        </nav>
      </header>
      <main>
        {deployment?.public && (
          <p className="notice demo" role="note">
            Public demo. The samples need no model and are not limited. Reading your own document
            uses a free model, so it is limited to {deployment.reads_per_visitor} a day for each
            visitor. Checks are kept in memory only and are lost when the server restarts. Please
            use made-up documents, not real pay records.
          </p>
        )}
        {page === "" && <CheckPage />}
        {page === "audit" && <AuditPage />}
        {page === "decisions" && (id ? <DecisionPage id={id} /> : <DecisionsPage demo={demo} />)}
        {page === "rates" && <RatesPage />}
        {!PAGES.some(([path]) => path === page) && (
          <p className="notice">
            There is no page here. <a href="#/">Check some pay</a>
          </p>
        )}
      </main>
      <footer>An engineering project, not legal advice.</footer>
    </>
  );
}
