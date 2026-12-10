import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { roleMatches, useAuth } from "../context/AuthContext";
import { Loader } from "./Loader";
import type { Role } from "../types";

export function ProtectedRoute({
  children,
  roles,
}: {
  children: ReactNode;
  roles?: Role[];
}) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="center-page">
        <Loader text="Проверяем авторизацию..." />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (roles && !roleMatches(user.role, roles)) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}
