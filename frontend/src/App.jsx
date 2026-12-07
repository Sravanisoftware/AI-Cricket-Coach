import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import ProtectedRoute from "./components/layout/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import CoachChatPage from "./pages/CoachChatPage";
import DashboardPage from "./pages/DashboardPage";
import KnowledgeAdminPage from "./pages/KnowledgeAdminPage";
import LoginPage from "./pages/LoginPage";
import PerformancePage from "./pages/PerformancePage";
import ProfilePage from "./pages/ProfilePage";
import QuizzesPage from "./pages/QuizzesPage";
import RegisterPage from "./pages/RegisterPage";
import TrainingPlansPage from "./pages/TrainingPlansPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<AppShell />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/coach" element={<CoachChatPage />} />
              <Route path="/training" element={<TrainingPlansPage />} />
              <Route path="/performance" element={<PerformancePage />} />
              <Route path="/quizzes" element={<QuizzesPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/knowledge" element={<KnowledgeAdminPage />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
