"use client";

import NextLink from "next/link";
import { usePathname, useRouter, useParams as useNextParams } from "next/navigation";
import { ComponentProps, useCallback, useEffect } from "react";

export type LinkProps = Omit<ComponentProps<typeof NextLink>, "href"> & { to: string };

export function Link({ to, ...props }: LinkProps) {
  return <NextLink href={to} {...props} />;
}

type ActiveState = { isActive: boolean; isPending: false };
type NavLinkProps = Omit<LinkProps, "className"> & {
  className?: string | ((state: ActiveState) => string);
  end?: boolean;
};

export function NavLink({ to, className, end = false, ...props }: NavLinkProps) {
  const pathname = usePathname();
  const basePath = to.split("?")[0];
  const isActive = basePath === "/"
    ? pathname === "/"
    : end
      ? pathname === basePath
      : pathname === basePath || pathname.startsWith(`${basePath}/`);
  const resolvedClassName = typeof className === "function"
    ? className({ isActive, isPending: false })
    : className;

  return <NextLink href={to} className={resolvedClassName} aria-current={isActive ? "page" : undefined} {...props} />;
}

export function useNavigate() {
  const router = useRouter();
  return useCallback((to: string | number, options?: { replace?: boolean }) => {
    if (typeof to === "number") {
      if (to === -1) router.back();
      else window.history.go(to);
    } else if (options?.replace) {
      router.replace(to);
    } else {
      router.push(to);
    }
  }, [router]);
}

export function useParams<T extends Record<string, string> = Record<string, string>>() {
  return useNextParams<T>();
}

export function Navigate({ to, replace = false }: { to: string; replace?: boolean }) {
  const router = useRouter();

  useEffect(() => {
    if (replace) router.replace(to);
    else router.push(to);
  }, [replace, router, to]);

  return null;
}
