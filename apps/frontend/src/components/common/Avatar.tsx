const colors = ["bg-blue-500", "bg-violet-500", "bg-emerald-500", "bg-orange-500", "bg-rose-500", "bg-cyan-600"];
export function Avatar({ name, className = "w-8 h-8 text-[11px]", shape = "rounded-xl" }: { name: string; className?: string; shape?: "rounded-xl" | "rounded-full" }) {
  const initials = name.split(" ").map(part => part[0]).join("").slice(0, 2).toUpperCase();
  const color = colors[name.charCodeAt(0) % colors.length];
  return <div aria-hidden="true" className={`${className} ${color} ${shape} text-white font-semibold flex items-center justify-center flex-shrink-0`}>{initials}</div>;
}
