import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";
import { me } from "@/api/auth";

export default function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { token, user, setUser, logout } = useAuthStore();
  const [checking, setChecking] = useState(!user && !!token);

  useEffect(() => {
    if (token && !user) {
      me()
        .then(setUser)
        .catch(() => logout())
        .finally(() => setChecking(false));
    }
  }, [token, user, setUser, logout]);

  if (!token) return <Navigate to="/login" replace />;
  if (checking) {
    return (
      <div className="flex h-screen items-center justify-center text-slate-500">
        Loading…
      </div>
    );
  }
  return <>{children}</>;
}
