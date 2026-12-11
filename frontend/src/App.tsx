import { Link, Route, Routes } from "react-router-dom";
import RunList from "./pages/RunList";
import RunDetailPage from "./pages/RunDetailPage";

export default function App() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark" aria-hidden>▲</span> Running Diary
        </Link>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<RunList />} />
          <Route path="/runs/:id" element={<RunDetailPage />} />
          <Route path="*" element={<p className="muted">Página no encontrada.</p>} />
        </Routes>
      </main>
    </>
  );
}
