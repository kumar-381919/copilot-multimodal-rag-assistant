import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';

export default function SignIn() {
  const [form, setForm] = useState({ displayId: '', password: '' });
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const onChange = (e) => setForm({...form, [e.target.name]: e.target.value});

  const onSubmit = async (e) => {
    e.preventDefault();
    setError('');
    // Client-side validation
    if(!form.displayId || !form.displayId.trim()) return setError('Display ID is required');
    if(!form.password || form.password.length < 4) return setError('Password must be at least 4 characters');
    try{
      const payload = { display_id: form.displayId, password: form.password };
      const res = await fetch('/api/auth/signin', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
      let j = {};
      try { j = await res.json(); } catch(_) { /* ignore JSON parse errors */ }
      if(!res.ok){
        if(res.status === 404){
          return setError('404 Not Found — backend endpoint not reachable. Is the backend running on http://localhost:5000?');
        }
        const msg = (j && j.error) ? j.error : (res.statusText || 'Signin failed');
        return setError(msg + ` (status ${res.status})`);
      }
      // prefer server-provided error field even on 200
      if(j && j.ok === false){
        return setError(j.error || 'Signin failed');
      }
      // server sets httpOnly cookie; store token as fallback if present
      if(j.token){ localStorage.setItem('token', j.token); window.dispatchEvent(new Event('storage')); }
      navigate('/chat');
    }catch(err){ setError('Network error') }
  }

  return (
    <div className="auth-page">
      <form className="auth-form" onSubmit={onSubmit}>
        <h2>Sign In</h2>
        <label>
          Display Name-ID
          <input name="displayId" placeholder="Display Name-ID" value={form.displayId} onChange={onChange} required aria-label="display id" />
        </label>
        <label>
          Password
          <input name="password" type="password" placeholder="Password" value={form.password} onChange={onChange} required aria-label="password" />
        </label>
        <div className="error">{error}</div>
        <div className="auth-actions">
          <button type="submit" className="primary">Sign In</button>
          <Link to="/signup" className="link">Create account</Link>
        </div>
      </form>
    </div>
  )
}
