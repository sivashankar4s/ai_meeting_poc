import { JoinPage } from "./pages/JoinPage";
import { ReportPage } from "./pages/ReportPage";

export function App() {
  const report = /^\/report\/([0-9a-f-]{36})$/i.exec(location.pathname)?.[1];
  return (
    <main>
      <h1>AI Mock Interview</h1>
      {report ? <ReportPage sessionId={report} /> : <JoinPage />}
    </main>
  );
}
