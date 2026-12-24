import { fireEvent,render,screen,waitFor } from "@testing-library/react";
import { beforeEach,describe,expect,it,vi } from "vitest";
import { TicketConversationPanel } from "@/components/tickets/TicketConversationPanel";
import { ticketMessageService } from "@/services/ticketMessageService";
import type { TicketMessage } from "@/types/ticketMessage";
vi.mock("@/services/ticketMessageService",()=>({ticketMessageService:{list:vi.fn(),create:vi.fn()}}));
const publicMessage:TicketMessage={public_id:"public-uuid",message_type:"public",content:"Réponse publique",author:{public_id:"author-uuid",first_name:"Jean",last_name:"Client",role:"client"},is_edited:false,edited_at:null,created_at:"2026-07-18T10:00:00Z",updated_at:"2026-07-18T10:00:00Z"};
const internalMessage:TicketMessage={...publicMessage,public_id:"internal-uuid",message_type:"internal_note",content:"Diagnostic interne <script>alert(1)</script>"};
const list=(items:TicketMessage[])=>({items,page:1,page_size:20,total:items.length,total_pages:1});
describe("TicketConversationPanel",()=>{
it("sépare le brouillon public de la note interne",async()=>{
const {container}=render(<TicketConversationPanel ticketId="t" role="technician" status="open" onMessageCreated={vi.fn()}/>);
const change=(value:string)=>fireEvent.change(container.querySelector("textarea")!,{target:{value}});
const toggle=(name:string)=>fireEvent.click(screen.getByRole("button",{name}));
await screen.findByText(/Diagnostic interne/);
change("Bonjour");toggle("Note interne");
expect(container.querySelector("textarea")).toHaveValue("");
change("Privé");toggle("Message public");
expect(container.querySelector("textarea")).toHaveValue("Bonjour");
toggle("Note interne");expect(container.querySelector("textarea")).toHaveValue("Privé");
});
beforeEach(()=>{vi.clearAllMocks();vi.mocked(ticketMessageService.list).mockResolvedValue(list([publicMessage,internalMessage]));vi.mocked(ticketMessageService.create).mockResolvedValue(publicMessage)});
  it("affiche le public mais masque toute note interne au client",async()=>{const{container}=render(<TicketConversationPanel ticketId="t" role="client" status="open" onMessageCreated={vi.fn()}/>);expect(await screen.findByText("Réponse publique")).toBeInTheDocument();expect(screen.queryByText(/Diagnostic interne/)).not.toBeInTheDocument();expect(screen.queryByText("Note interne")).not.toBeInTheDocument();expect(container.querySelector("script")).toBeNull();expect(screen.queryByText("public-uuid")).not.toBeInTheDocument()});
  it.each(["technician","admin"] as const)("affiche les notes internes au rôle %s",async role=>{const{container}=render(<TicketConversationPanel ticketId="t" role={role} status="open" onMessageCreated={vi.fn()}/>);expect(await screen.findByText(/Diagnostic interne/)).toBeInTheDocument();expect(screen.getAllByText("Note interne").length).toBeGreaterThan(0);expect(container.querySelector("script")).toBeNull()});
  it("force le type public côté client et vide après succès",async()=>{render(<TicketConversationPanel ticketId="t" role="client" status="open" onMessageCreated={vi.fn()}/>);const field=await screen.findByLabelText("Ajouter un message public");fireEvent.change(field,{target:{value:" Bonjour "}});fireEvent.submit(field.closest("form")!);await waitFor(()=>expect(ticketMessageService.create).toHaveBeenCalledWith("t",{content:"Bonjour",message_type:"public"}));await waitFor(()=>expect(field).toHaveValue(""));expect(screen.queryByText("Note interne")).not.toBeInTheDocument()});
  it("refuse le vide et désactive pendant l’envoi",async()=>{let release:(value:TicketMessage)=>void=()=>{};vi.mocked(ticketMessageService.create).mockReturnValue(new Promise(resolve=>{release=resolve}));render(<TicketConversationPanel ticketId="t" role="technician" status="open" onMessageCreated={vi.fn()}/>);const button=await screen.findByRole("button",{name:"Envoyer"});expect(button).toBeDisabled();fireEvent.change(screen.getByLabelText("Ajouter un message public"),{target:{value:"Réponse"}});fireEvent.click(button);expect(await screen.findByRole("button",{name:"Envoi…"})).toBeDisabled();release(publicMessage)});
  it("conserve le texte et présente proprement une erreur 403",async()=>{const {ApiError}=await import("@/services/api-client");vi.mocked(ticketMessageService.create).mockRejectedValue(new ApiError(403,"INVALID_MESSAGE_TYPE","trace privée"));render(<TicketConversationPanel ticketId="t" role="technician" status="open" onMessageCreated={vi.fn()}/>);await screen.findByText("Réponse publique");fireEvent.click(screen.getByRole("button",{name:"Note interne"}));const field=screen.getByLabelText("Ajouter une note interne");fireEvent.change(field,{target:{value:"Secret conservé"}});fireEvent.submit(field.closest("form")!);expect(await screen.findByText("La note interne n’a pas pu être ajoutée.")).toBeInTheDocument();expect(field).toHaveValue("Secret conservé")});
  it("bloque le formulaire d’un ticket fermé",async()=>{render(<TicketConversationPanel ticketId="t" role="client" status="closed" onMessageCreated={vi.fn()}/>);expect(await screen.findByText(/Aucun nouveau message/)).toBeInTheDocument();expect(screen.queryByRole("button",{name:"Envoyer"})).not.toBeInTheDocument()});
});
