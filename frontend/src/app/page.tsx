'use client';
import {useState} from 'react';
import {createSession,sendMessage} from '../lib/api';
import type {Session} from '../lib/contracts';
export default function Home(){
 const [session,setSession]=useState<Session|null>(null); const [text,setText]=useState('');const [note,setNote]=useState('');
 return <main><h1>مدرك | Mudrik</h1><p>Starter fixture — not AI-generated. The phone shows a fixed coffee spec.</p><div className="panel"><button onClick={async()=>{try{setSession(await createSession());setNote('Fixture session created')}catch(e){setNote(String(e))}}}>Create fixture session</button><p>{session?.id}</p><input value={text} onChange={e=>setText(e.target.value)} placeholder="اكتب فكرتك"/><button disabled={!session||!text.trim()} onClick={async()=>{try{if(session)setNote((await sendMessage(session.id,text)).reply)}catch(e){setNote(String(e))}}}>Send</button><p role="status">{note}</p></div><iframe title="Coffee prototype fixture" src="/preview"/><p><a href="/proposal">Proposal placeholder</a> · <a href="/company">Company placeholder</a></p></main>
}
