'use client';
// M2 3.2/3.5: fixed registry only. Add all 10 planned components and safe mock actions.
import type {Component} from '../lib/contracts';
export function RenderComponent({component,onAction}:{component:Component;onAction:(a:Record<string,unknown>)=>void}){
 const label=typeof component.props?.label==='string'?component.props.label:'';
 switch(component.type){
 case 'AppBar':return <h2>{label}</h2>;
 case 'Banner':return <p className="panel">{label}</p>;
 case 'PrimaryButton':return <button onClick={()=>component.action&&onAction(component.action)}>{label}</button>;
 default:return <p>Unsupported component: {component.type}</p>;
 }
 // No eval, generated React, dangerouslySetInnerHTML, arbitrary URL or code execution.
}
