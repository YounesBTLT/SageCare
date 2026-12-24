import { useEffect, useRef, useState } from "react";
import { ArrowRight, X } from "lucide-react";
import { Link } from "react-router";
import { ticketService } from "@/services/ticketService";
import { userMessage } from "@/services/api-client";
import {
  canTakeTicket,
  canAssignTicket,
  canChangeTicketPriority,
  transitions,
  transitionLabel,
} from "@/utils/ticketPermissions";
import { ticketPriorityLabels } from "@/utils/ticketLabels";
import { TicketState } from "../common/Design";
import { AdminTicketAssignment } from "./AdminTicketAssignment";
import type { AuthUser } from "@/types/auth";
import type {
  TicketListItem,
  ApiTicketStatus,
  ApiTicketPriority,
} from "@/types/ticket";

export type QueueSelection = {
  ticket: TicketListItem;
  target?: ApiTicketStatus;
  assign?: boolean;
};
export function QueueActions({
  selection,
  user,
  close,
  done,
  back,
}: {
  selection: QueueSelection;
  user: AuthUser;
  close: () => void;
  done: (message: string) => void;
  back: string;
}) {
  const { ticket: t } = selection;
  const ref = useRef<HTMLDialogElement>(null);
  const [target, setTarget] = useState(selection.target);
  const [summary, setSummary] = useState("");
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState("");
  const options = transitions(user, t);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  const save = async (request: () => Promise<unknown>, message: string) => {
    if (busy) return;
    setBusy(true);
    setFailure("");
    try {
      await request();
      done(t.reference + " · " + message);
    } catch (e) {
      setFailure(userMessage(e));
      setBusy(false);
    }
  };
  function change(next: ApiTicketStatus) {
    if (!options.includes(next)) return;
    if (["cancelled", "closed", "resolved"].includes(next) && target !== next) {
      setTarget(next);
      return;
    }
    if (next === "resolved" && summary.trim().length < 3) {
      setFailure("Décrivez la résolution en au moins 3 caractères.");
      return;
    }
    void save(
      () =>
        next === "resolved"
          ? ticketService.resolve(t.public_id, summary.trim())
          : next === "closed"
            ? ticketService.close(t.public_id)
            : ticketService.status(t.public_id, next),
      "Statut mis à jour",
    );
  }
  return (
    <dialog
      ref={ref}
      aria-labelledby="qa-label"
      className="tk-dialog"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
      onClick={(e) => {
        if (e.target === ref.current && !busy) close();
      }}
    >
      <div>
        <div className="tk-line">
          <span className="tk-id">{t.reference}</span>
          <button
            className="sc-icon"
            disabled={busy}
            onClick={close}
            aria-label="Fermer"
          >
            <X size={18} />
          </button>
        </div>
        <h2 id="qa-label">{t.title}</h2>
        <div className="tk-row">
          <TicketState status={t.status} />
          {target && (
            <>
              <ArrowRight size={16} />
              <TicketState status={target} />
            </>
          )}
        </div>
        {failure && <p role="alert">{failure}</p>}
        {target ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              change(target);
            }}
          >
            {target === "resolved" && (
              <label>
                Résumé de résolution
                <textarea
                  required
                  minLength={3}
                  maxLength={10000}
                  rows={4}
                  className="border"
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                />
              </label>
            )}
            {["closed", "cancelled"].includes(target) && (
              <p>Vous ne pourrez plus envoyer de message sur ce ticket.</p>
            )}
            <div className="tk-row">
              <button
                className="tk-btn"
                type="button"
                disabled={busy}
                onClick={close}
              >
                Retour
              </button>
              <button
                className="tk-btn tk-primary"
                disabled={busy || !options.includes(target)}
              >
                {busy
                  ? "Enregistrement…"
                  : "Confirmer · " + transitionLabel(t.status, target)}
              </button>
            </div>
          </form>
        ) : (
          <>
            {canAssignTicket(user, t) && (
              <AdminTicketAssignment
                ticket={t}
                busy={busy}
                onAssign={async (id) => {
                  setBusy(true);
                  try {
                    await ticketService.assign(t.public_id, id);
                    done(t.reference + " · Affectation enregistrée");
                  } finally {
                    setBusy(false);
                  }
                }}
              />
            )}
            {!selection.assign && (
              <>
                {canTakeTicket(user, t) && (
                  <button
                    className="tk-btn tk-primary"
                    disabled={busy}
                    onClick={() =>
                      void save(
                        () => ticketService.take(t.public_id),
                        "Pris en charge",
                      )
                    }
                  >
                    Prendre en charge
                  </button>
                )}
                {canChangeTicketPriority(user, t) && (
                  <label className="tk-line">
                    Priorité
                    <select
                      className="border"
                      disabled={busy}
                      value={t.priority}
                      onChange={(e) => {
                        const value = e.target.value as ApiTicketPriority;
                        void save(
                          () => ticketService.priority(t.public_id, value),
                          "Priorité mise à jour",
                        );
                      }}
                    >
                      {Object.entries(ticketPriorityLabels).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                {!!options.length && (
                  <div className="tk-row">
                    {options.map((next) => (
                      <button
                        className="tk-btn"
                        key={next}
                        disabled={busy}
                        onClick={() => change(next)}
                      >
                        {transitionLabel(t.status, next)}
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}
            {!busy && (
              <Link
                className="tk-link"
                to={`/${user.role}/tickets/${t.public_id}`}
                state={{ back }}
              >
                Ouvrir la fiche <ArrowRight size={15} />
              </Link>
            )}
          </>
        )}
      </div>
    </dialog>
  );
}
