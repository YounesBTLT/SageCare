import {
  forwardRef,
  type ComponentPropsWithoutRef,
  type ReactNode,
} from "react";
import { CheckCircle2, AlertTriangle, Info } from "lucide-react";

type ButtonProps = ComponentPropsWithoutRef<"button"> & {
  variant?: "primary" | "secondary" | "danger" | "quiet";
  busy?: boolean;
};
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      type = "button",
      variant = "secondary",
      busy = false,
      disabled,
      className = "",
      children,
      ...rest
    },
    ref,
  ) {
    return (
      <button
        ref={ref}
        type={type}
        {...rest}
        className={`ds-button ${className}`}
        data-variant={variant}
        disabled={busy || disabled}
        aria-busy={busy || undefined}
      >
        {busy && <span className="ds-busy" aria-hidden="true" />}
        {children}
      </button>
    );
  },
);
export const Input = forwardRef<
  HTMLInputElement,
  ComponentPropsWithoutRef<"input">
>(function Input({ className = "", ...props }, ref) {
  return <input ref={ref} {...props} className={`ds-field ${className}`} />;
});
export function Card({
  className = "",
  ...props
}: ComponentPropsWithoutRef<"article">) {
  return <article {...props} className={`ds-card ${className}`} />;
}
export function Notice({
  tone = "info",
  children,
  action,
}: {
  tone?: "error" | "success" | "info" | "warning";
  children: ReactNode;
  action?: ReactNode;
}) {
  const Icon =
    tone === "success" ? CheckCircle2 : tone === "info" ? Info : AlertTriangle;
  return (
    <div
      className="ds-notice"
      role={tone === "error" ? "alert" : "status"}
      data-tone={tone}
    >
      <Icon aria-hidden="true" size={18} />
      <div>{children}</div>
      {action}
    </div>
  );
}
