export type AuthUserRole = "client" | "technician" | "admin";
export interface AuthUser { public_id: string; email: string; first_name: string; last_name: string; role: AuthUserRole; is_active: boolean; is_verified: boolean; last_login_at: string|null; created_at: string; updated_at: string; }
export interface LoginRequest { email: string; password: string; }
export interface LoginResponse { access_token: string; refresh_token: string; token_type: "bearer"; expires_in: number; user: AuthUser; }
export type RefreshResponse = LoginResponse;
