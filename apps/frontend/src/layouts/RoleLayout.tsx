import { useState, useRef, useEffect } from "react";
import { Outlet, useLocation } from "react-router";
import { Sidebar } from "@/components/layout/Sidebar";
import { Topbar } from "@/components/layout/Topbar";
import type { UserRole } from "@/types/user";

export function RoleLayout({ role }: { role: UserRole }) {
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem("sagecare.rail") === "compact";
    } catch {
      return false;
    }
  });
  const { pathname } = useLocation();
  const content = useRef<HTMLElement>(null);
  useEffect(() => {
    const node = content.current;
    if (
      !node ||
      !node.animate ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      return;
    const animation = node.animate([{ opacity: 0.75 }, { opacity: 1 }], {
      duration: 150,
      easing: "ease-out",
    });
    return () => animation.cancel();
  }, [pathname]);
  const drawer = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const close = () => {
      if (window.innerWidth >= 1024) drawer.current?.close();
    };
    window.addEventListener("resize", close);
    return () => window.removeEventListener("resize", close);
  }, []);
  function toggle() {
    setCollapsed(!collapsed);
    try {
      localStorage.setItem("sagecare.rail", collapsed ? "full" : "compact");
    } catch {}
  }
  return (
    <div className="sc-app flex h-dvh max-w-full overflow-hidden">
      <a className="sc-skip" href="#main-content">
        Aller au contenu
      </a>
      <div className="hidden lg:block">
        <Sidebar role={role} collapsed={collapsed} onToggle={toggle} />
      </div>
      <dialog
        className="sc-drawer"
        aria-label="Navigation"
        ref={drawer}
        onClick={(e) => {
          if (e.target === drawer.current) drawer.current.close();
        }}
      >
        <Sidebar
          mobile
          role={role}
          collapsed={false}
          onToggle={toggle}
          onClose={() => drawer.current?.close()}
        />
      </dialog>
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Topbar role={role} onOpenMenu={() => drawer.current?.showModal()} />
        <main
          ref={content}
          id="main-content"
          tabIndex={-1}
          className="flex-1 min-w-0 overflow-y-auto overflow-x-hidden"
        >
          <Outlet />
        </main>
      </div>
    </div>
  );
}
