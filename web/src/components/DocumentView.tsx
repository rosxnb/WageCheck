import { useMemo } from "react";
import type { Evidence } from "../api/client";
import { type FactName, labelOf, segments } from "../facts";

type Props = {
  text: string;
  evidence: readonly Evidence[];
  active: FactName | null;
  onPick: (fact: FactName) => void;
};

/** The document, with every passage a fact was taken from marked like a highlighter pen. */
export function DocumentView({ text, evidence, active, onPick }: Props) {
  const parts = useMemo(() => segments(text, evidence), [text, evidence]);
  return (
    <div className="paper" tabIndex={0} role="region" aria-label="Document">
      {parts.map((part, index) => {
        const [first] = part.facts;
        if (!first) return <span key={index}>{part.text}</span>;
        return (
          <mark
            key={index}
            className={active && part.facts.includes(active) ? "active" : undefined}
            title={part.facts.map(labelOf).join(", ")}
            onClick={() => onPick(first)}
          >
            {part.text}
          </mark>
        );
      })}
    </div>
  );
}
