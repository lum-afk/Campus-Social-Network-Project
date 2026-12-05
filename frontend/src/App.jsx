import { BrowserRouter, Route, Routes } from "react-router";

import ModerationPage from "./moderation/ModerationPage.jsx";
import HomePage from "./HomePage.jsx";
import LoginPage from "./auth/LoginPage.jsx";
import RegisterPage from "./auth/RegisterPage.jsx";
import VerifyPage from "./auth/VerifyPage.jsx";
import CommunitiesPage from "./communities/CommunitiesPage.jsx";
import CommunityPage from "./communities/CommunityPage.jsx";
import OfficialRequestsPage from "./communities/OfficialRequestsPage.jsx";
import DraftEditorPage from "./drafts/DraftEditorPage.jsx";
import DraftsPage from "./drafts/DraftsPage.jsx";
import FeedPage from "./posts/FeedPage.jsx";

/** The app's pages. Each feature adds its pages here, one Route line each. */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/moderation" element={<ModerationPage />} />
        <Route path="/feed" element={<FeedPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify" element={<VerifyPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/communities" element={<CommunitiesPage />} />
        <Route path="/communities/:communityId" element={<CommunityPage />} />
        <Route path="/official-requests" element={<OfficialRequestsPage />} />
        <Route path="/drafts" element={<DraftsPage />} />
        <Route path="/drafts/:draftId" element={<DraftEditorPage />} />
      </Routes>
    </BrowserRouter>
  );
}
