import { NavLink, Route, Routes } from "react-router-dom";
import AdminPage from "./AdminPage";
import UserPage from "./UserPage";

function App() {
  return (
    <div className="app-shell">
      <div className="page-card">
        <header className="hero">
          <p className="eyebrow">AI-powered insurance recommendation system</p>
          <h1>Best Policy</h1>
          <p className="subtitle">
            Compare recommendations for users and upload new policy PDFs for the backend index.
          </p>
        </header>

        <nav className="navbar">
          <NavLink
            to="/"
            end
            className={({ isActive }) => (isActive ? "nav-link nav-link-active" : "nav-link")}
          >
            User
          </NavLink>
          <NavLink
            to="/admin"
            className={({ isActive }) => (isActive ? "nav-link nav-link-active" : "nav-link")}
          >
            Admin
          </NavLink>
        </nav>

        <main>
          <Routes>
            <Route path="/" element={<UserPage />} />
            <Route path="/admin" element={<AdminPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default App;
