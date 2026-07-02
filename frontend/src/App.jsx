import { Link, Route, Routes } from "react-router-dom";
import NewRun from "./pages/NewRun";
import LiveRun from "./pages/LiveRun";
import Result from "./pages/Result";
import History from "./pages/History";

export default function App() {
  return (
    <div className="min-h-screen p-6 max-w-4xl mx-auto">
      <header className="mb-8 flex items-center justify-between">
        <Link to="/" className="text-accent text-xl font-mono no-underline">
          DocGenius
        </Link>
        <nav className="flex gap-4 text-sm">
          <Link to="/" className="text-dim hover:text-white transition-colors no-underline">
            New Run
          </Link>
          <Link to="/history" className="text-dim hover:text-white transition-colors no-underline">
            History
          </Link>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<NewRun />} />
        <Route path="/history" element={<History />} />
        <Route path="/runs/:id" element={<LiveRun />} />
        <Route path="/runs/:id/result" element={<Result />} />
      </Routes>
    </div>
  );
}
