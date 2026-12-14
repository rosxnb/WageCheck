import { useEffect } from "react";
import { useRoute } from "./hooks";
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
        {page === "" && <CheckPage />}
        {page === "audit" && <AuditPage />}
        {page === "decisions" && (id ? <DecisionPage id={id} /> : <DecisionsPage />)}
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
