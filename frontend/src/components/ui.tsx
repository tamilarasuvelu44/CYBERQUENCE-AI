"use client";

import { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from "react";
import { Link, LinkProps } from "../routerCompat";

type ButtonVariant = "primary" | "secondary" | "subtle";
type ButtonSize = "sm" | "md";

interface ButtonStyleProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  className?: string;
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement>, ButtonStyleProps {}

function buttonClass(variant: ButtonVariant, size: ButtonSize, className = "") {
  return `ui-button ui-button--${variant} ui-button--${size}${className ? ` ${className}` : ""}`;
}

export function Button({
  variant = "primary",
  size = "md",
  className,
  type = "button",
  ...props
}: ButtonProps) {
  return <button type={type} className={buttonClass(variant, size, className)} {...props} />;
}

interface ButtonLinkProps extends Omit<LinkProps, "className">, ButtonStyleProps {}

export function ButtonLink({
  variant = "primary",
  size = "md",
  className,
  ...props
}: ButtonLinkProps) {
  return <Link className={buttonClass(variant, size, className)} {...props} />;
}

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

export function Card({ className = "", children, ...props }: CardProps) {
  return <div className={`cq-card${className ? ` ${className}` : ""}`} {...props}>{children}</div>;
}

interface PageHeaderProps {
  title: string;
  description?: string;
  actions?: ReactNode;
  className?: string;
}

export function PageHeader({ title, description, actions, className = "" }: PageHeaderProps) {
  return (
    <header className={`page-header${className ? ` ${className}` : ""}`}>
      <div>
        <h1 className="page-title">{title}</h1>
        {description && <p className="page-description">{description}</p>}
      </div>
      {actions && <div className="cluster">{actions}</div>}
    </header>
  );
}

type StatusVariant = "success" | "warning" | "critical" | "neutral";

interface StatusBadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: StatusVariant;
  children: ReactNode;
}

export function StatusBadge({ variant = "neutral", className = "", children, ...props }: StatusBadgeProps) {
  return (
    <span className={`status-badge status-badge--${variant}${className ? ` ${className}` : ""}`} {...props}>
      {children}
    </span>
  );
}
