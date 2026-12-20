import { beforeEach, describe, expect, it, vi } from "vitest";
import { authService } from "./auth.service";
import { sessionStore } from "./api-client";

const user={public_id:"11111111-1111-1111-1111-111111111111",email:"client@test.local",first_name:"Alex",last_name:"Martin",role:"client",is_active:true,is_verified:true,last_login_at:null,created_at:"2026-01-01T00:00:00Z",updated_at:"2026-01-01T00:00:00Z"};
const response={access_token:"access-secret",refresh_token:"refresh-secret",token_type:"bearer",expires_in:900,user};

describe("authService",()=>{
  beforeEach(()=>vi.stubGlobal("fetch",vi.fn()));
  it("envoie uniquement email et password au login",async()=>{
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify(response),{status:200,headers:{"Content-Type":"application/json"}}));
    await authService.login({email:"client@test.local",password:"Password123"});
    const [,init]=vi.mocked(fetch).mock.calls[0];
    expect(JSON.parse(String(init?.body))).toEqual({email:"client@test.local",password:"Password123"});
    expect(new Headers(init?.headers).has("Authorization")).toBe(false);
  });
  it("ne stocke jamais le mot de passe",()=>{
    sessionStore.save(response,false);
    expect(sessionStorage.getItem("sagecare_access_token")).toBe("access-secret");
    expect(JSON.stringify({...localStorage,...sessionStorage})).not.toContain("Password123");
  });
  it("nettoie tous les tokens",()=>{
    sessionStore.save(response,true); sessionStore.clear();
    expect(sessionStore.accessToken()).toBeNull(); expect(sessionStore.refreshToken()).toBeNull();
  });
});
