
import { useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  Outlet,
} from "react-router-dom";

import "./App.css";

import Landing from "./pages/Landing";
import TryNow from "./pages/TryNow";
import Home from "./pages/Home";
import LawChatbot from "./pages/LawChatbot";
import Complaints from "./pages/Complaints";
import Status from "./pages/Status";
import Navbar from "./components/Navbar";

function AppLayout({ onLogout }) {
  return (
    <div className="authenticated-layout">
      <Navbar onLogout={onLogout} />
      <main className="authenticated-content">
        <Outlet />
      </main>
    </div>
  );
}

function App() {
  const [loggedIn, setLoggedIn] = useState(false);

  function handleLogin() {
    setLoggedIn(true);
  }

  function handleLogout() {
    setLoggedIn(false);
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            loggedIn ? (
              <Navigate to="/home" replace />
            ) : (
              <Landing onLogin={handleLogin} />
            )
          }
        />

        <Route path="/try-now" element={<TryNow />} />

        <Route element={<AppLayout onLogout={handleLogout} />}>
          <Route
            path="/home"
            element={
              loggedIn ? (
                <Home />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />

          <Route
            path="/law-chatbot"
            element={
              loggedIn ? (
                <LawChatbot />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />

          <Route
            path="/complaints"
            element={
              loggedIn ? (
                <Complaints />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />

          <Route
            path="/status"
            element={
              loggedIn ? (
                <Status />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
