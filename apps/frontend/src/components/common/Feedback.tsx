import { useEffect, useState } from "react";
import { Toaster, toast } from "sonner";
import { actions } from "@/services/actionFeedback";
export function Feedback() {
  const [pending, setPending] = useState(0);
  useEffect(() => {
    function update(event: Event) {
      const { label, phase } = (event as CustomEvent).detail;
      setPending((n) => Math.max(0, n + (phase === "start" ? 1 : -1)));
      if (phase === "success") toast.success(label, { id: label });
      if (phase === "error")
        toast.error("Action non confirmée", {
          id: "error-" + label,
          description: "Vérifiez le détail de l’erreur avant de réessayer.",
          duration: 6000,
        });
    }
    actions.addEventListener("action", update);
    return () => actions.removeEventListener("action", update);
  }, []);
  return (
    <>
      {pending > 0 && (
        <div
          className="sc-pending"
          role="progressbar"
          aria-label="Enregistrement en cours"
        />
      )}
      <Toaster
        position="bottom-right"
        closeButton
        visibleToasts={2}
        duration={3200}
        gap={8}
        containerAriaLabel="Retours d’action"
        toastOptions={{
          className: "sc-toast",
          closeButtonAriaLabel: "Fermer la notification",
        }}
      />
    </>
  );
}
