import { useCallback } from "react";
import { api } from "./api";
import { formatTime } from "./format";
import type { Step } from "./types";
import { usePolling } from "./usePolling";

const TOOL_LABELS: Record<string, string> = {
  get_claim: "Reads the claim",
  get_policy: "Reads the policy",
  get_customer: "Reads the claim history",
  decide_claim: "Records the decision",
  pay_claim: "Pays the claim",
};

function ToolCall({ content }: Readonly<{ content: string }>) {
  const [name = "", ...rest] = content.split(" ");
  const inputs = rest.join(" ");
  return (
    <>
      <span className="step-label">{TOOL_LABELS[name] ?? name}</span>
      {inputs !== "{}" && <code className="step-input">{inputs}</code>}
    </>
  );
}

function Folded({ label, text }: Readonly<{ label: string; text: string }>) {
  return (
    <>
      <span className="step-label">{label}</span>
      <details>
        <summary>Show</summary>
        <pre>{text}</pre>
      </details>
    </>
  );
}

function StepBody({ step }: Readonly<{ step: Step }>) {
  switch (step.kind) {
    case "started":
      return (
        <>
          <span className="step-label">Started work</span>
          <code className="step-input">{step.thread_id}</code>
        </>
      );
    case "thinking":
      return <Folded label="Thinks" text={step.content} />;
    case "tool_call":
      return <ToolCall content={step.content} />;
    case "tool_result":
      return step.content.startsWith("Refused") ? (
        <p className="refusal">{step.content}</p>
      ) : (
        <Folded label="Gets the result" text={step.content} />
      );
    case "reply":
      return (
        <>
          <span className="step-label">Final reply</span>
          <p className="reply">{step.content}</p>
        </>
      );
  }
}

export function StepsPanel({ claimId }: Readonly<{ claimId: string }>) {
  const { data: steps } = usePolling(
    useCallback(() => api.steps(claimId), [claimId]),
  );

  return (
    <section className="panel" aria-label="The agent's work">
      <h2>The agent&apos;s work</h2>
      {steps?.length === 0 && (
        <p className="quiet">The agent hasn&apos;t started on this claim.</p>
      )}
      <ol className="steps">
        {steps?.map((step) => (
          <li key={step.step_id} className={`step step-${step.kind}`}>
            <time className="step-time" dateTime={step.created_at}>
              {formatTime(step.created_at)}
            </time>
            <div>
              <StepBody step={step} />
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
