// M2 3.4; coordinate all new endpoints with M1. Keep API calls here.
import type {Session,AppSpec,MessageResult} from './contracts';
const base=process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
async function request<T>(path:string,options?:RequestInit):Promise<T>{
 const r=await fetch(base+path,{...options,headers:{'Content-Type':'application/json',...options?.headers}});
 if(!r.ok)throw new Error(`API ${r.status}`);return r.json() as Promise<T>;
}
export const createSession=()=>request<Session>('/sessions',{method:'POST'});
export const getSpec=(id:string)=>request<AppSpec>(`/sessions/${id}/spec`);
export const sendMessage=(id:string,text:string,selected_component_id?:string)=>request<MessageResult>(`/sessions/${id}/messages`,{method:'POST',body:JSON.stringify({text,selected_component_id})});
// TODO(M2/M1): version list, patch/undo, reference confirmation, proposal and company review.
