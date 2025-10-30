import React, { useEffect, useState, Suspense, lazy } from 'react';
const ChatWindow = lazy(()=> import('./ChatWindow'));
import UploadBox from './UploadBox';

function SessionsPanel({token, onSelect}){
  const [sessions, setSessions] = useState([]);
  useEffect(()=>{
    if(!token) return;
    fetch('/api/auth/sessions', {headers: {Authorization: `Bearer ${token}`}})
      .then(r=>r.json())
      .then(j=> setSessions(j.sessions || []))
      .catch(()=>setSessions([]))
  }, [token]);

  return (
    <div>
      <div style={{marginBottom:8}}>Sessions</div>
      <div>
        {sessions.map(s=> (
          <div key={s._id} style={{padding:6,border:'1px solid #eee',marginBottom:6,cursor:'pointer'}} onClick={()=>onSelect(s)}>{s.name || s._id}</div>
        ))}
      </div>
    </div>
  )
}

export default function ChatLayout(){
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [selectedSession, setSelectedSession] = useState(null);
  const [llmInfo, setLlmInfo] = useState(null);

  useEffect(()=>{
    const handler = (e)=>{ if(e.key==='token-updated') setToken(localStorage.getItem('token')) }
    window.addEventListener('storage', handler);
    return ()=> window.removeEventListener('storage', handler);
  },[])

  // Auto-create or select a session when the user signs in (best-effort)
  useEffect(()=>{
    if(!token){
      // ensure an anonymous local session exists for unauthenticated users
      try{
        const anon = localStorage.getItem('anon_session');
        if(anon){
          setSelectedSession(JSON.parse(anon));
        }else{
          const s = {_id: `local:${Date.now()}`, name: 'Local conversation', created_at: new Date().toISOString()};
          localStorage.setItem('anon_session', JSON.stringify(s));
          setSelectedSession(s);
        }
      }catch(_){ }
      return;
    }
    (async ()=>{
      try{
        const res = await fetch('/api/auth/sessions', {headers: {Authorization: `Bearer ${token}`}});
        if(!res.ok) return;
        const j = await res.json();
        const list = j.sessions || [];
        if(list.length > 0){
          setSelectedSession(list[0]);
          return;
        }
        // create a new session
        const r2 = await fetch('/api/auth/sessions', {method: 'POST', headers: {Authorization: `Bearer ${token}`, 'Content-Type': 'application/json'}, body: JSON.stringify({name: 'Conversation'})});
        if(!r2.ok) return;
        const j2 = await r2.json();
        if(j2 && j2.session){
          setSelectedSession(j2.session);
        }
      }catch(_){ }
    })();
  }, [token])

  // Fetch backend info (LLM mode) to warn if no provider configured
  useEffect(()=>{
    (async ()=>{
      try{
        const res = await fetch('/api/auth/info');
        if(!res.ok) return;
        const j = await res.json();
        setLlmInfo(j);
      }catch(_){ }
    })();
  },[])

  return (
    <div style={{display:'flex',height:'100vh'}}>
      <div style={{width:320,borderRight:'1px solid #eee',padding:12}}>
        <div style={{marginBottom:12}}>
          <strong>Account</strong>
          <div style={{marginTop:8}}>
            {token ? (
                  <div>
                <a href="/profile">Profile</a>
                <div style={{marginTop:6}}>
                  <button onClick={async ()=>{ await fetch('/api/auth/signout', {method:'POST'}); localStorage.removeItem('token'); setToken(null); window.dispatchEvent(new Event('storage')); window.location.href = '/signin'; }}>Sign Out</button>
                </div>
              </div>
            ) : (
              <div style={{display:'flex',gap:8,alignItems:'center'}}>
                <a href="/signin">Sign In</a>
                <a href="/signup">Sign Up</a>
              </div>
            )}
          </div>
        </div>

        <SessionsPanel token={token} onSelect={(s)=>setSelectedSession(s)} />

        <div style={{marginTop:12}}>
          <UploadBox token={token} />
        </div>
      </div>

      <div style={{flex:1,display:'flex',flexDirection:'column'}}> 
        <header style={{padding:12,borderBottom:'1px solid #eee'}}>Chat</header>
        {llmInfo && llmInfo.llm_mode && (llmInfo.llm_mode==='NoProvider' || llmInfo.llm_mode==='stub' || llmInfo.llm_mode==='error') && (
          <div style={{padding:8,background:'#fff3cd',color:'#664d03',borderBottom:'1px solid #fbe7a9'}}>LLM not configured: {llmInfo.llm_mode}. To enable model responses, set OPENAI_API_KEY or AZURE_OPENAI_KEY in the backend and restart the server.</div>
        )}
        <div style={{flex:1}}>
          <Suspense fallback={<div style={{padding:24}}>Loading chat…</div>}>
            <ChatWindow session={selectedSession} token={token} />
          </Suspense>
        </div>
      </div>
    </div>
  )
}
