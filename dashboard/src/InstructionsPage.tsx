import { api } from "./api";
import { usePolling } from "./usePolling";

export function InstructionsPage() {
  const { data } = usePolling(api.instructions);

  return (
    <>
      <h1>Agent instructions</h1>
      <p className="quiet">
        Read only. This is exactly what the agent reads at the start of each
        claim: its instructions, followed by the policy wording.
      </p>
      {data ? (
        <pre className="panel instructions">{data.text}</pre>
      ) : (
        <p className="quiet">Loading the instructions…</p>
      )}
    </>
  );
}
