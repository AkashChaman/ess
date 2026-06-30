"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/contexts/AuthContext";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && user && user.role !== "HR_ADMIN") {
      router.replace("/403");
    }
  }, [isLoading, user, router]);

  if (isLoading || user?.role !== "HR_ADMIN") {
    return null;
  }

  return <>{children}</>;
}
