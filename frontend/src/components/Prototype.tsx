'use client';
import {useState} from 'react';
import type {AppSpec} from '../lib/contracts';
import {RenderComponent} from './ComponentLibrary';
// M2 3.2: shared fixture; TODO theme tokens, component selection, real iframe messaging and RTL toggle.
export default function Prototype({spec}:{spec:AppSpec}){
 const [screen,setScreen]=useState(String(spec.navigation.initial_screen_id??spec.screens[0]?.id??''));
 const current=spec.screens.find(s=>s.id===screen)??spec.screens[0];
 return <section><p>نموذج تجريبي — Prototype: simulated data and actions.</p>{current?.components?.map(c=><RenderComponent key={c.id} component={c} onAction={a=>{if(a.type==='navigate'&&spec.screens.some(s=>s.id===a.screen_id))setScreen(String(a.screen_id));}}/>)}</section>;
}
