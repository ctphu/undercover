import { ClaimPage } from "./ClaimPage";
import { InstructionsPage } from "./InstructionsPage";
import { QueuePage } from "./QueuePage";
import { api } from "./api";
import { useHashRoute } from "./useHashRoute";
import { usePolling } from "./usePolling";

export function App() {
  const route = useHashRoute();
  const health = usePolling(api.health);
  const onInstructions = route.page === "instructions";

  return (
    <div className="app">
      <header className="masthead">
        <a className="brand" href="#/">
          <span className="wordmark">UnderCover</span>
          <span className="tagline">Claims desk</span>
        </a>
        <nav aria-label="Main">
          <a href="#/" aria-current={onInstructions ? undefined : "page"}>
            Queue
          </a>
          <a
            href="#/instructions"
            aria-current={onInstructions ? "page" : undefined}
          >
            Agent instructions
          </a>
        </nav>
      </header>
      {health.failed && (
        <p className="notice" role="alert">
          The backend isn&apos;t responding. Start it with npm run dev.
        </p>
      )}
      <main>
        {route.page === "queue" && <QueuePage />}
        {route.page === "instructions" && <InstructionsPage />}
        {route.page === "claim" && (
          <ClaimPage key={route.claimId} claimId={route.claimId} />
        )}
      </main>
    </div>
  );
}
