import { useRef, useEffect } from "react";
import { Button } from "./Primitives";
import { AlertTriangle } from "lucide-react";
export function ConfirmAction({
  title,
  action,
  children,
  onConfirm,
  onDismiss,
}: {
  title: string;
  action: string;
  children: React.ReactNode;
  onConfirm: () => void;
  onDismiss: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const node = dialog.current!;
    node.showModal();
    return () => node.close();
  }, []);
  return (
    <dialog
      ref={dialog}
      className="sc-confirm"
      aria-labelledby="confirm-heading"
      aria-describedby="confirm-body"
      onCancel={onDismiss}
    >
      <AlertTriangle size={22} />
      <h2 id="confirm-heading">{title}</h2>
      <p id="confirm-body">{children}</p>
      <div>
        <Button onClick={onDismiss}>Retour</Button>
        <Button variant="danger" onClick={onConfirm}>
          {action}
        </Button>
      </div>
    </dialog>
  );
}
