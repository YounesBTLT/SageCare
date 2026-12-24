import { Bot, Plus } from "lucide-react";
import { Link } from "react-router";
import { useAuth } from "@/features/auth/auth-context";
export function ClientDashboardHeader({
  activeCount,
}: {
  activeCount: number;
}) {
  const { user } = useAuth();
  return (
    <div className="sc-welcome">
      <div className="flex flex-wrap justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold mb-1">
            Bonjour, {user?.first_name || "Client"}
          </h1>
          <p className="text-slate-500 text-sm">
            {activeCount
              ? `Vous avez ${activeCount} ticket${activeCount > 1 ? "s" : ""} actif${activeCount > 1 ? "s" : ""}.`
              : "Vous n’avez actuellement aucun ticket actif."}
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/client/tickets/new"
            className="bg-[#1B4F8A] text-white px-4 py-2 rounded-xl text-xs font-semibold flex gap-1"
          >
            <Plus size={14} />
            Créer un ticket
          </Link>
          <Link
            to="/client/chat"
            className="bg-white border px-4 py-2 rounded-xl text-xs font-semibold flex gap-1"
          >
            <Bot size={14} />
            Assistant IA
          </Link>
        </div>
      </div>
    </div>
  );
}
