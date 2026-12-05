'use client';
import {useState} from 'react';
import type {Action,AppSpec} from '../lib/contracts';
import {RenderComponent} from './ComponentLibrary';
// M2 3.2: shared fixture; TODO theme tokens, component selection, real iframe messaging and RTL toggle.
export default function Prototype({spec}:{spec:AppSpec}){
 const [screen,setScreen]=useState(spec.navigation.initial_screen_id??spec.screens[0]?.id??'');
 const current=spec.screens.find(s=>s.id===screen)??spec.screens[0];
 const [history,setHistory]=useState<string[]>([]);
 const go=(id:string|null|undefined)=>{if(id&&spec.screens.some(s=>s.id===id)){setHistory(h=>[...h,screen]);setScreen(id);}};
 // TODO(M2 3.5): mock actions should update the in-memory cart/session store before moving on.
 const onAction=(a:Action)=>{if(a.type==='navigate')go(a.screen_id);else if(a.type==='mock')go(a.then_screen_id);else if(a.type==='back'&&history.length){setScreen(history[history.length-1]);setHistory(h=>h.slice(0,-1));}};
 return <section><p>نموذج تجريبي، الأزرار والبيانات محاكاة. Prototype: simulated data and actions.</p>{current?.components?.map(c=><RenderComponent key={c.id} component={c} onAction={onAction}/>)}</section>;
}
