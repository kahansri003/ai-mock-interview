import React, { useEffect, useState } from "react";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Interview from "./pages/Interview.jsx";

export default function App() {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("user");
    return raw ? JSON.parse(raw) : null;
  });
  const [page, setPage] = useState("dashboard");

  function onAuth({ token, user }) {
    localStorage.setItem("token", token);
    localStorage.setItem("user", JSON.stringify(user));
    setUser(user);
    setPage("dashboard");
  }

  function logout() {
    localStorage.clear();
    setUser(null);
  }

  useEffect(() => {
    const handleExpired = () => {
      setUser(null);
      setPage("dashboard");
    };
    window.addEventListener("auth:expired", handleExpired);
    return () => window.removeEventListener("auth:expired", handleExpired);
  }, []);

  if (!user) return <Login onAuth={onAuth} />;

  return (
    <div className="shell">
      <header className="topbar">
        <strong className="brand">Mock Interview Room</strong>
        <nav>
          <button className={page === "dashboard" ? "tab on" : "tab"} onClick={() => setPage("dashboard")}>
            Progress
          </button>
          <button className={page === "interview" ? "tab on" : "tab"} onClick={() => setPage("interview")}>
            Practice
          </button>
          <button className="tab" onClick={logout}>Log out ({user.name})</button>
        </nav>
      </header>
      <main>
        {page === "dashboard" ? (
          <Dashboard onStart={() => setPage("interview")} />
        ) : (
          <Interview onDone={() => setPage("dashboard")} />
        )}
      </main>
    </div>
  );
}
