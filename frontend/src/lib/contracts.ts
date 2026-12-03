// M2 supports M1 (0.3): mirror contracts/app_spec.schema.json. Do not fork the schema.
export interface Component { id:string; type:string; props?:Record<string,unknown>; action?:Record<string,unknown>|null }
export interface Screen { id:string; template:string; components?:Component[] }
export interface Feature { id:string; catalog_id?:string|null; priority?:'must'|'should'|'could'; status?:'included'|'excluded'|'needs_review'; source?:'client'|'dependency'|'suggested'; variant?:string|null; requires?:string[] }
export interface AppSpec { spec_version:number; meta:Record<string,unknown>; constraints:Record<string,unknown>; theme:Record<string,unknown>; features:Feature[]; screens:Screen[]; navigation:Record<string,unknown>; assumptions?:string[] }
export interface Session {id:string;state:string;spec:AppSpec;mode:'fixture'|'live'}
export interface MessageResult extends Session {reply:string;route:string}
