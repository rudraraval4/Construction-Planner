import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";
import { me } from "@/api/auth";

export default function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, setUser, clear } = useAuthStore();
  // Validate the cookie session on mount. If we already have a cached user we
  // render immediately and validate in the background; otherwise we block.
  const [status, setStatus] = useState<"checking" | "authed" | "anon">(
    user ? "authed" : "checking",
  );

  useEffect(() => {
    let active = true;
    me()
      .then((u) => {
        if (!active) return;
        setUser(u);
        setStatus("authed");
      })
      .catch(() => {
        if (!active) return;
        clear();
        setStatus("anon");
      });
    return () => {
      active = false;
    };
    // run once on mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (status === "anon") return <Navigate to="/login" replace />;
  if (status === "checking") {
    return <div className="flex h-screen items-center justify-center text-slate-500">Loading…</div>;
  }
  return <>{children}</>;
}
