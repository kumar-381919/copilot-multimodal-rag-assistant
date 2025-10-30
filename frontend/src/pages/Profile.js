import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

export default function Profile(){
  const [user, setUser] = useState(null);
  const [form, setForm] = useState({display_id:'', first_name:'', last_name:''});
  const [streaming, setStreaming] = useState(true);
  const [apiKey, setApiKey] = useState('');
  const [msg, setMsg] = useState('');
  const navigate = useNavigate();

  useEffect(()=>{
    const token = localStorage.getItem('token');
    const headers = {};
    if(token) headers['Authorization'] = `Bearer ${token}`;
    fetch('/api/auth/me', {headers})
      .then(r=> r.json())
    .then(j=>{ if(j.ok && j.user){ setUser(j.user); setForm({display_id: j.user.display_id || '', first_name: j.user.first_name || '', last_name: j.user.last_name || ''}); setStreaming(j.user.streaming !== false); setApiKey(j.user.api_key || ''); } else navigate('/signin') })
  },[])

  const onChange = (e)=> setForm({...form, [e.target.name]: e.target.value});

  const save = async ()=>{
  const token = localStorage.getItem('token');
  const headers = {'Content-Type':'application/json'};
  if(token) headers['Authorization'] = `Bearer ${token}`;
  setMsg('Saving...');
  const payload = {...form, streaming, api_key: apiKey};
  const res = await fetch('/api/auth/me', {method:'PUT', headers, body: JSON.stringify(payload)});
    if(res.ok){ setMsg('Saved'); } else { setMsg('Save failed'); }
  }

  if(!user) return <div>Loading...</div>

  return (
    <div style={{padding:16}}>
      <h3>Profile</h3>
      <div>
        <label>Display ID</label>
        <input name="display_id" value={form.display_id} onChange={onChange} />
      </div>
      <div>
        <label>First name</label>
        <input name="first_name" value={form.first_name} onChange={onChange} />
      </div>
      <div>
        <label>Last name</label>
        <input name="last_name" value={form.last_name} onChange={onChange} />
      </div>
      <div>
        <label>Streaming responses</label>
        <input type="checkbox" checked={streaming} onChange={(e)=>setStreaming(e.target.checked)} />
      </div>
      <div>
        <label>API Key (optional)</label>
        <input name="apiKey" value={apiKey} onChange={(e)=>setApiKey(e.target.value)} />
      </div>
      <div style={{marginTop:8}}>
        <button onClick={save}>Save</button>
      </div>
      <div style={{marginTop:8}}>{msg}</div>
    </div>
  )
}
