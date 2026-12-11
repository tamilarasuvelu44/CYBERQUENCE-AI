"use client";

import { ReactNode, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "../auth";

export function ProtectedPage({ children }: { children: ReactNode }) {
  return <ProtectedContent>{children}</ProtectedContent>;
}

function ProtectedContent({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  if (loading || !user) {
    return <main className="p-10 text-slate-400" role="status">Restoring your session…</main>;
  }

  return children;
}
