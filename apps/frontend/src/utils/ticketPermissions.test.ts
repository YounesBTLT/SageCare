import { describe, expect, it } from "vitest";
import { canAssignTicket, canChangeTicketPriority, canEditTicket, canTakeTicket, transitions } from "./ticketPermissions";
import { getTicketPriorityLabel, getTicketStatusLabel } from "./ticketLabels";
const base:any={public_id:"t",client:{public_id:"c"},assigned_technician:null,status:"open"};const client:any={public_id:"c",role:"client"};const tech:any={public_id:"x",role:"technician"};const admin:any={public_id:"a",role:"admin"};
describe("permissions tickets",()=>{
  it("autorise l'édition client seulement avant affectation",()=>{expect(canEditTicket(client,base)).toBe(true);expect(canEditTicket(client,{...base,assigned_technician:{public_id:"x"}})).toBe(false)});
  it("autorise la prise d'un ticket libre",()=>expect(canTakeTicket(tech,base)).toBe(true));
  it("réserve priorité et affectation aux bons rôles",()=>{expect(canChangeTicketPriority(client,base)).toBe(false);expect(canChangeTicketPriority(tech,base)).toBe(false);expect(canChangeTicketPriority(tech,{...base,assigned_technician:{public_id:"x"}})).toBe(true);expect(canChangeTicketPriority(admin,base)).toBe(true);expect(canAssignTicket(client,base)).toBe(false);expect(canAssignTicket(tech,base)).toBe(false);expect(canAssignTicket(admin,base)).toBe(true)});
  it("limite le client à l'annulation d'un ticket ouvert",()=>expect(transitions(client,base)).toEqual(["cancelled"]));
  it("propose les transitions admin réelles",()=>expect(transitions(admin,{...base,status:"in_progress"})).toEqual(["waiting_client","resolved","cancelled"]));
  it("traduit les badges",()=>{expect(getTicketStatusLabel("waiting_client")).toBe("En attente du client");expect(getTicketPriorityLabel("critical")).toBe("Critique")});
});
