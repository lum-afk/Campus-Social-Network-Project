import { BrowserRouter, Route, Routes } from "react-router";

import HomePage from "./HomePage.jsx";
import RegisterPage from "./auth/RegisterPage.jsx";
import VerifyPage from "./auth/VerifyPage.jsx";

/** The app's pages. Each feature adds its pages here, one Route line each. */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify" element={<VerifyPage />} />
      </Routes>
    </BrowserRouter>
  );
}
