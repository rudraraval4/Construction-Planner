import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import Dashboard from "@/pages/Dashboard";
import ProjectWizard from "@/pages/ProjectWizard";
import ReportView from "@/pages/ReportView";
import AdminRates from "@/pages/AdminRates";
import ProtectedRoute from "@/components/ProtectedRoute";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/projects/:id"
          element={
            <ProtectedRoute>
              <ProjectWizard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/projects/:id/report"
          element={
            <ProtectedRoute>
              <ReportView />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/rates"
          element={
            <ProtectedRoute>
              <AdminRates />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
