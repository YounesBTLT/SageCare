import type { EditableUserRole, UserRole } from "@/types/user";

export const USER_ROLE_LABELS: Record<UserRole, string> = {
  client: "Client",
  technician: "Technicien",
  admin: "Administrateur",
};

export const CREATABLE_USER_ROLES: readonly UserRole[] = [
  "client",
  "technician",
  "admin",
];

export const EDITABLE_USER_ROLES: readonly EditableUserRole[] = [
  "technician",
  "admin",
];
