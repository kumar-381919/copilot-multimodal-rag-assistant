import React, { useState, useRef, useEffect } from 'react';
import { marked } from 'marked';
import DynamicDots from './DynamicDots';

// Configure marked for better ChatGPT-like rendering
marked.setOptions({
  gfm: true,
  breaks: true,
  headerIds: true,
});

export default function ChatWindow({token, session}){
  // messages: {id, role, content, complete}
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const msgRef = useRef(null);

  useEffect(()=>{ if(msgRef.current) msgRef.current.scrollTop = msgRef.current.scrollHeight }, [messages])

  // Load session context/messages when session changes (best-effort)
  useEffect(()=>{
    if(!session || !session._id) return;
    (async ()=>{
      try{
        // If this is a local anonymous session, read messages from localStorage
        if(String(session._id).startsWith('local:')){
          const key = `anon_messages:${session._id}`;
          const raw = localStorage.getItem(key);
          if(raw){
            const msgs = JSON.parse(raw);
            if(Array.isArray(msgs)){
              setMessages(msgs.map((m,idx)=>({id: `${Date.now()}-${idx}`, role: m.role, content: m.content, complete: true})))
            }
          }
          return;
        }
        const res = await fetch(`/api/auth/sessions/${session._id}/messages`);
        if(!res.ok) return;
        const j = await res.json();
        if(Array.isArray(j.messages)){
          setMessages(j.messages.map((m,idx)=>({id: `${Date.now()}-${idx}`, role: m.role, content: m.content, complete: true})))
        }
      }catch(e){ /* ignore */ }
    })();
  }, [session]);

  // word-queue map to incrementally render words for each assistant placeholder
  const wordQueues = useRef({});
  // keep latest assistant content per id so we can persist/retrieve reliably
  const assistantContentRef = useRef({});

  // helper to start consuming a queue for a specific assistant message id
  const startConsumingWords = (assistantId) => {
    if(!wordQueues.current[assistantId] || wordQueues.current[assistantId].consuming) return;
    wordQueues.current[assistantId].consuming = true;
    const q = wordQueues.current[assistantId];
    // pending buffer for batching updates (reduces re-renders/layout thrash)
    q.pending = q.pending || '';
    const FLUSH_MS = 80; // flush updates every ~80ms

    const flushPending = () => {
      if(!q || !q.pending) return;
      const toFlush = q.pending;
      q.pending = '';
      // update messages state once with the accumulated tokens
      setMessages(prev => prev.map(m => {
        if(m.id!==assistantId) return m;
        const newContent = (m.content || '') + toFlush;
        assistantContentRef.current[assistantId] = newContent;
        return {...m, content: newContent};
      }));
    };

    const tick = () => {
      if(!q) return;
      const next = q.words.shift();
      if(next !== undefined){
        // append token to pending buffer (preserve whitespace/newlines)
        q.pending = (q.pending || '') + next;
        // schedule a flush if not already scheduled
        if(q.flushTimer) clearTimeout(q.flushTimer);
        q.flushTimer = setTimeout(() => { q.flushTimer = null; flushPending(); }, FLUSH_MS);
        // schedule next token consumption quickly to keep typing feel
        q.timeout = setTimeout(tick, Math.max(8, 90 - (next.length*8)));
      } else {
        // no tokens left - flush any remaining pending content and stop
        if(q.flushTimer){ clearTimeout(q.flushTimer); q.flushTimer = null; }
        if(q.pending){ flushPending(); }
        q.consuming = false;
        if(q.timeout) { clearTimeout(q.timeout); q.timeout = null }
      }
    };
    tick();
  }

  const send = async ()=>{
    if(!input.trim()) return;
    const userMsg = {id:`u-${Date.now()}`, role:'user', content: input, complete: true};
    // push user message and a blank assistant message placeholder
    const assistantId = `a-${Date.now()}`;
    setMessages(prev=>[...prev, userMsg, {id: assistantId, role:'assistant', content:'', complete: false}]);
    setInput('');
    setStreaming(true);
    const headers = {'Content-Type':'application/json'};
    if(token) headers['Authorization'] = `Bearer ${token}`;
    // choose endpoint based on whether user is authenticated / using auth sessions
    const isAnon = !token || (session && String(session._id).startsWith('local:'));
    const body = isAnon ? {messages: []} : {query: input};
    if(!isAnon){
      if(session && session._id) body.session_id = session._id;
    }else{
      // build messages for anon flow: include recent local messages
      const key = `anon_messages:${session && session._id ? session._id : 'default'}`;
      let localMsgs = [];
      try{ localMsgs = JSON.parse(localStorage.getItem(key) || '[]') }catch(_){ localMsgs = [] }
      // include up to last 10 messages
      const recent = localMsgs.slice(-10).map(m=>({role: m.role, content: m.content}));
      body.messages = [...recent, {role: 'user', content: input}];
    }
    try{
      console.log('ChatWindow.send: starting request, isAnon=', !token || (session && String(session._id).startsWith('local:')));
      const url = isAnon ? '/api/chat/query' : '/api/chat/rag/query';
      const res = await fetch(url, {method:'POST', headers, body: JSON.stringify(body)});
      if(!res.ok){
        // mark assistant message as complete with error
        setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, content:'Error from server', complete:true} : m));
        return
      }

      // If response supports streaming via ReadableStream.getReader(), use it.
      if(res.body && typeof res.body.getReader === 'function'){
        console.log('ChatWindow: response supports streaming (getReader)');
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let done = false; let acc='';
        while(!done){
          const {value, done: d} = await reader.read();
          done = d;
          if(value){
            acc += decoder.decode(value);
            // Parse SSE-like data: data: chunk\n\n
            const parts = acc.split('\n\n');
            for(let i=0;i<parts.length-1;i++){
              const chunk = parts[i].replace(/^data:\s*/, '');
              console.log('ChatWindow: received raw chunk:', chunk);
              // if chunk is an __ERROR__ signal, convert placeholder into an error message and abort
              if(typeof chunk === 'string' && chunk.startsWith('__ERROR__:')){
                const [,type, ...rest] = chunk.split(':');
                const msg = rest.join(':') || 'Unknown error';
                setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, role:'error', content: `${type}: ${msg}`, complete:true} : m));
                return;
              }
              // split the chunk into tokens but preserve whitespace (including newlines)
              // this keeps markdown structure (lists, code fences, paragraphs) intact while still
              // allowing an incremental "typing" effect.
              const tokens = chunk.match(/(\s+|\S+)/g) || [];
              if(!wordQueues.current[assistantId]) wordQueues.current[assistantId] = {words: [], consuming:false, timeout:null};
              wordQueues.current[assistantId].words.push(...tokens);
              startConsumingWords(assistantId);
            }
            acc = parts[parts.length-1]
          }
        }
        // streaming finished -> mark complete
        setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, complete:true} : m));
        // persist messages for anon sessions
        if(isAnon){
          try{
            const key = `anon_messages:${session && session._id ? session._id : 'default'}`;
            const existing = JSON.parse(localStorage.getItem(key) || '[]');
            existing.push({role:'user', content: input});
            // use the assistantContentRef which was updated as tokens were appended
            const accContent = assistantContentRef.current[assistantId] || (messages.find(m=> m.id===assistantId)?.content || '');
            existing.push({role:'assistant', content: accContent});
            localStorage.setItem(key, JSON.stringify(existing));
          }catch(_){ }
        }
      }else{
        // Fallback for test environments or non-streaming servers: read full text
        const text = await res.text();
        const cleaned = typeof text === 'string' ? text : JSON.stringify(text);
        const parts = cleaned.split('\n\n');
        for(const p of parts){
          if(!p) continue;
          const chunk = p.replace(/^data:\s*/, '');
          // detect backend-sent error chunks and render them as error messages
          if(typeof chunk === 'string' && chunk.startsWith('__ERROR__:')){
            const [,type, ...rest] = chunk.split(':');
            const msg = rest.join(':') || 'Unknown error';
            // replace assistant placeholder with an error message object
            setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, role:'error', content: `${type}: ${msg}`, complete:true} : m));
            // stop processing further chunks
            return;
          }
          setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, content: m.content + chunk} : m));
        }
        setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, complete:true} : m));
        // persist messages for anon sessions when non-streaming
        if(isAnon){
          try{
            const key = `anon_messages:${session && session._id ? session._id : 'default'}`;
            const existing = JSON.parse(localStorage.getItem(key) || '[]');
            existing.push({role:'user', content: input});
            // prefer ref content if present
            const finalContent = assistantContentRef.current[assistantId] || messages.find(m=> m.id===assistantId)?.content || '';
            existing.push({role:'assistant', content: finalContent});
            localStorage.setItem(key, JSON.stringify(existing));
          }catch(_){ }
        }
      }
    }catch(err){
      console.error('chat send error', err);
      setMessages(prev=> prev.map(m=> m.id===assistantId ? {...m, content:'Network or parsing error', complete:true} : m));
    }finally{
      setStreaming(false);
    }
  }

  const copyMessage = (m)=>{
    if(!m || !m.content) return;
    navigator.clipboard.writeText(m.content).then(()=>{
      // show a brief copied feedback
      setCopiedId(m.id);
      setTimeout(()=> setCopiedId(null), 1500);
    }).catch(()=>{
      // ignore or optionally show error
    });
  }

  const [copiedId, setCopiedId] = useState(null);

  return (
    <div className="chat-area" style={{display:'flex',flexDirection:'column',height:'100%'}}>
      <div ref={msgRef} className="chat-window" style={{flex:1,overflow:'auto',padding:16}}>
        {messages.map((m)=> (
          <div key={m.id} className={`msg ${m.role}`}>
            <div className="bubble">
              <div dangerouslySetInnerHTML={{__html: marked(m.content || '')}} />
              <div className="bubble-meta">
                {(m.role==='assistant' || m.role==='error') && m.complete && (
                  <button className="copy-btn" onClick={()=>copyMessage(m)}>{copiedId===m.id? 'Copied' : 'Copy'}</button>
                )}
                {(m.role==='assistant' || m.role==='error') && !m.complete && (
                  <DynamicDots />
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
      <div className="chat-input" style={{padding:8,borderTop:'1px solid #ddd',background:'#fff'}}>
        <textarea className="chat-text" value={input} onChange={e=>setInput(e.target.value)} style={{width:'100%',height:80}} />
        <div style={{display:'flex',justifyContent:'space-between',marginTop:8}}>
          <div>
            <button onClick={send} disabled={streaming}>Send</button>
          </div>
          <div style={{alignSelf:'center',color:'#666'}}>{streaming ? 'Streaming...' : ''}</div>
        </div>
      </div>
    </div>
  )
}
