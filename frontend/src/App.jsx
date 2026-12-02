import { BrowserRouter, Route, Routes } from "react-router";

import HomePage from "./HomePage.jsx";

/** The app's pages. Each feature adds its pages here, one Route line each. */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
      </Routes>
    </BrowserRouter>
  );
}
