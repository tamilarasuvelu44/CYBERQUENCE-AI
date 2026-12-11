"use client";

import { ReactNode } from "react";
import { AuthProvider } from "../auth";
import { AssistantDock } from "../components/AssistantDock";

export function Providers({ children }: { children: ReactNode }) {
  return <AuthProvider>{children}<AssistantDock /></AuthProvider>;
}
