import { api } from "../api/client";
import { SourceItem } from "../components/VerdictPanel";
import { useLoad } from "../hooks";

export function RatesPage() {
  const { data, error } = useLoad(api.rates);
  const topics = Map.groupBy(data?.rules ?? [], (rule) => rule.topic);
  const places = Map.groupBy(data?.rates ?? [], (rate) => rate.title);
  return (
    <>
      <section className="intro">
        <h1>Rates and law</h1>
        <p>
          Every number and rule the engine uses, with the words of its source. After the last
          verified day a rate is no longer trusted, and the engine says so.
        </p>
      </section>
      {error && <p className="notice bad">{error}</p>}
      {data && (
        <>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Who</th>
                  <th className="number">Rate</th>
                  <th>From</th>
                  <th>Verified through</th>
                  <th>Source</th>
                </tr>
              </thead>
              <tbody>
                {[...places].flatMap(([title, rates]) =>
                  rates.map((rate, index) => (
                    <tr key={rate.id}>
                      <td>{index === 0 ? title : ""}</td>
                      <td className="number">${rate.rate}</td>
                      <td className="date">{rate.effective}</td>
                      <td className="date">{rate.known_through ?? "Next rate"}</td>
                      <td>
                        <a href={rate.url} target="_blank" rel="noreferrer">
                          {rate.source}
                        </a>
                      </td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
          {[...topics].map(([topic, rules]) => (
            <section key={topic} className="topic">
              <h2>{topic}</h2>
              <ul className="sources">
                {rules.map((rule) => (
                  <SourceItem key={rule.id} title={rule.conclusion} {...rule} />
                ))}
              </ul>
            </section>
          ))}
        </>
      )}
    </>
  );
}
