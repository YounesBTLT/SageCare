import { useCallback, useEffect, useState } from "react";
import { MessageSquare, Send } from "lucide-react";
import { Avatar } from "@/components/common/Avatar";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { ApiError, userMessage } from "@/services/api-client";
import { ticketMessageService } from "@/services/ticketMessageService";
import { ticketAttachmentService } from "@/services/ticketAttachmentService";
import type { AuthUserRole } from "@/types/auth";
import type { ApiTicketStatus } from "@/types/ticket";
import type { TicketMessage, TicketMessageType } from "@/types/ticketMessage";
import { getTicketRoleLabel } from "@/utils/ticketLabels";
import {
  ATTACHMENT_ACCEPT,
  formatFileSize,
  validateAttachment,
} from "@/utils/attachmentUtils";

const PAGE_SIZE = 20;
export function TicketConversationPanel({
  ticketId,
  role,
  status,
  onMessageCreated,
  onAttachmentCreated = () => {},
}: {
  ticketId: string;
  role: AuthUserRole;
  status: ApiTicketStatus;
  onMessageCreated: () => void;
  onAttachmentCreated?: () => void;
}) {
  const [items, setItems] = useState<TicketMessage[]>([]),
    [page, setPage] = useState(1),
    [pages, setPages] = useState(0),
    [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null),
    [content, setContent] = useState(""),
    [kind, setKind] = useState<"public" | "internal_note">("public"),
    [sending, setSending] = useState(false),
    [sendError, setSendError] = useState<unknown>(null);
  const [attachment, setAttachment] = useState<File | null>(null),
    [attachmentError, setAttachmentError] = useState<string | null>(null),
    [partialError, setPartialError] = useState<string | null>(null);
  const [attachmentInputKey, setAttachmentInputKey] = useState(0);
  const [drafts, setDrafts] = useState<
    Record<string, { text: string; file: File | null }>
  >({});
  function switchMode(next: "public" | "internal_note") {
    if (next === kind || sending) return;
    setDrafts({ ...drafts, [kind]: { text: content, file: attachment } });
    setKind(next);
    setContent(drafts[next]?.text ?? "");
    const file = drafts[next]?.file ?? null;
    setAttachment(file);
    setAttachmentInputKey((v) => v + 1);
    setAttachmentError(file ? validateAttachment(file) : null);
    setSendError(null);
    setPartialError(null);
  }
  const support = role !== "client",
    locked = status === "closed" || status === "cancelled";
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ticketMessageService.list(ticketId, {
        page,
        page_size: PAGE_SIZE,
        sort_order: "asc",
      });
      setItems(
        role === "client"
          ? data.items.filter((item) => item.message_type === "public")
          : data.items,
      );
      setPages(data.total_pages);
      setTotal(data.total);
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, [ticketId, page, role]);
  useEffect(() => {
    void load();
  }, [load]);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    const clean = content.trim();
    if (!clean || sending || locked) return;
    const validation = attachment ? validateAttachment(attachment) : null;
    if (validation) {
      setAttachmentError(validation);
      return;
    }
    setSending(true);
    setSendError(null);
    setPartialError(null);
    try {
      const message = await ticketMessageService.create(ticketId, {
        content: clean,
        message_type: role === "client" ? "public" : kind,
      });
      setContent("");
      const last = Math.ceil((total + 1) / PAGE_SIZE);
      if (last !== page) setPage(last);
      else await load();
      onMessageCreated();
      if (attachment) {
        try {
          await ticketAttachmentService.upload(
            ticketId,
            attachment,
            role === "client" || kind === "public" ? "public" : "internal",
            message.public_id,
          );
          setAttachment(null);
          setAttachmentError(null);
          setAttachmentInputKey((value) => value + 1);
          onAttachmentCreated();
        } catch {
          setAttachment(null);
          setAttachmentInputKey((value) => value + 1);
          setPartialError(
            "Le message a été envoyé, mais la pièce jointe n’a pas pu être ajoutée. Vous pouvez la réessayer depuis la section Pièces jointes.",
          );
        }
      }
    } catch (reason) {
      setSendError(reason);
    } finally {
      setSending(false);
    }
  };
  const sendMessage =
    sendError instanceof ApiError && sendError.status === 403
      ? kind === "internal_note"
        ? "La note interne n’a pas pu être ajoutée."
        : "Vous n’avez pas accès à cette conversation."
      : sendError instanceof ApiError && sendError.status === 409
        ? "Ce ticket est fermé."
        : userMessage(sendError);
  return (
    <section
      className="bg-white rounded-2xl border border-slate-200 p-5"
      aria-label="Conversation du ticket"
    >
      <h2 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-4 flex items-center gap-2">
        <MessageSquare size={13} />
        Conversation ({total})
      </h2>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message="La conversation est temporairement indisponible."
          onRetry={() => void load()}
        />
      ) : items.length === 0 ? (
        <p className="py-8 text-center text-xs text-slate-500">
          Aucun message n’a encore été ajouté.
        </p>
      ) : (
        <div className="space-y-4 mb-5">
          {items.map((item) => (
            <MessageItem key={item.public_id} item={item} />
          ))}
        </div>
      )}
      {pages > 1 && (
        <nav
          className="flex justify-center gap-3 text-xs mb-4"
          aria-label="Pagination des messages"
        >
          <button disabled={page <= 1} onClick={() => setPage((v) => v - 1)}>
            Précédente
          </button>
          <span>
            Page {page} sur {pages}
          </span>
          <button
            disabled={page >= pages}
            onClick={() => setPage((v) => v + 1)}
          >
            Suivante
          </button>
        </nav>
      )}
      {locked ? (
        <p className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
          Ce ticket est {status === "closed" ? "fermé" : "annulé"}. Aucun
          nouveau message ne peut être ajouté.
        </p>
      ) : (
        <form
          onSubmit={submit}
          className={`border rounded-2xl overflow-hidden ${kind === "internal_note" ? "border-amber-300" : "border-slate-200"}`}
        >
          {support && (
            <div className="flex gap-2 p-3 bg-slate-50">
              <button
                type="button"
                aria-pressed={kind === "public"}
                disabled={sending}
                onClick={() => switchMode("public")}
                className={`px-3 py-1 rounded-full text-xs ${kind === "public" ? "bg-blue-100 text-blue-800" : "text-slate-500"}`}
              >
                Message public
              </button>
              <button
                type="button"
                aria-pressed={kind === "internal_note"}
                disabled={sending}
                onClick={() => switchMode("internal_note")}
                className={`px-3 py-1 rounded-full text-xs ${kind === "internal_note" ? "bg-amber-100 text-amber-800" : "text-slate-500"}`}
              >
                Note interne
              </button>
            </div>
          )}
          {kind === "internal_note" && support && (
            <p className="px-4 pt-3 text-xs font-semibold text-amber-700">
              Note interne — invisible au client
            </p>
          )}
          <label htmlFor="ticket-message" className="sr-only">
            {kind === "internal_note"
              ? "Ajouter une note interne"
              : "Ajouter un message public"}
          </label>
          <textarea
            disabled={sending}
            id="ticket-message"
            maxLength={10000}
            value={content}
            onChange={(event) => setContent(event.target.value)}
            rows={3}
            placeholder={
              kind === "internal_note"
                ? "Ajouter une note interne…"
                : "Ajouter un message…"
            }
            className="w-full px-4 py-3 text-xs resize-none focus:outline-none whitespace-pre-wrap"
          />
          {role !== "technician" && (
            <div className="px-4 pb-3">
              <label
                htmlFor="message-attachment"
                className="text-[11px] text-slate-600"
              >
                Joindre un fichier au message
              </label>
              <input
                key={attachmentInputKey}
                disabled={sending}
                id="message-attachment"
                type="file"
                accept={ATTACHMENT_ACCEPT}
                onChange={(event) => {
                  const chosen = event.target.files?.[0] || null;
                  setAttachment(chosen);
                  setAttachmentError(
                    chosen ? validateAttachment(chosen) : null,
                  );
                }}
                className="block mt-1 text-xs"
              />
              {attachment && (
                <p className="text-[11px] text-slate-500 mt-1">
                  {attachment.name} · {formatFileSize(attachment.size)}{" "}
                  <button
                    disabled={sending}
                    className="tk-link"
                    type="button"
                    onClick={() => {
                      setAttachment(null);
                      setAttachmentError(null);
                      setAttachmentInputKey((v) => v + 1);
                    }}
                  >
                    Retirer
                  </button>
                </p>
              )}
              {attachmentError && (
                <p role="alert" className="text-xs text-red-700">
                  {attachmentError}
                </p>
              )}
            </div>
          )}
          {!!sendError && (
            <div className="px-4 pb-2 text-xs text-red-700" role="alert">
              {sendMessage}
            </div>
          )}
          {partialError && (
            <div className="px-4 pb-2 text-xs text-amber-700" role="alert">
              {partialError}
            </div>
          )}
          <div className="flex justify-end px-4 py-3 bg-slate-50 border-t">
            <button
              type="submit"
              disabled={!content.trim() || sending || !!attachmentError}
              className="bg-[#1B4F8A] text-white px-4 py-2 rounded-xl text-xs font-semibold disabled:opacity-50 flex items-center gap-1.5"
            >
              <Send size={12} />
              {sending ? "Envoi…" : "Envoyer"}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
function MessageItem({ item }: { item: TicketMessage }) {
  const internal = item.message_type === "internal_note",
    system = item.message_type === "system",
    name = `${item.author.first_name} ${item.author.last_name}`;
  if (system)
    return (
      <article className="text-center text-xs text-slate-500 border-y py-2">
        {item.content} · {new Date(item.created_at).toLocaleString("fr-FR")}
      </article>
    );
  return (
    <article className="flex gap-3">
      <Avatar name={name} className="w-8 h-8 text-xs" shape="rounded-full" />
      <div
        className={`flex-1 rounded-2xl p-4 border ${internal ? "bg-amber-50 border-amber-200" : "bg-slate-50 border-slate-100"}`}
      >
        <div className="flex justify-between gap-2 flex-wrap mb-2">
          <span className="text-xs font-semibold">
            {name}{" "}
            <span className="font-normal text-slate-500">
              · {getTicketRoleLabel(item.author.role)}
            </span>
          </span>
          <span className="text-[11px] text-slate-400">
            {new Date(item.created_at).toLocaleString("fr-FR")}
            {item.is_edited ? " · modifié" : ""}
          </span>
        </div>
        {internal && (
          <span className="inline-block mb-2 text-[10px] bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
            Note interne
          </span>
        )}
        <p className="text-xs text-slate-700 whitespace-pre-wrap break-words">
          {item.content}
        </p>
      </div>
    </article>
  );
}
