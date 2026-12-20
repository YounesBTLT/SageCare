export type UserRole = "client" | "technician" | "admin";
export type EditableUserRole = Exclude<UserRole, "client">;
export interface UserListItem { public_id:string; email:string; first_name:string; last_name:string; role:UserRole; is_active:boolean; is_verified:boolean; last_login_at:string|null; created_at:string; updated_at:string }
export type UserDetail = UserListItem;
export interface UserListResponse { items:UserListItem[]; page:number; page_size:number; total:number; total_pages:number }
export interface UserQueryParams { page?:number; page_size?:number; role?:UserRole; is_active?:boolean; search?:string; sort_by?:"created_at"|"updated_at"|"email"|"last_name"; sort_order?:"asc"|"desc" }
export interface UserCreateRequest { email:string; first_name:string; last_name:string; role:UserRole; password:string }
export interface UserUpdateRequest { first_name?:string; last_name?:string; role?:EditableUserRole; is_active?:boolean; is_verified?:boolean }
export interface UserRoleUpdateRequest { role:EditableUserRole }
export interface CurrentUserProfileUpdateRequest { first_name:string; last_name:string; email:string }
export interface CurrentUserPasswordUpdateRequest { current_password:string; new_password:string }
