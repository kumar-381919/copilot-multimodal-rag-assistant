import React, { useState } from 'react';
import { Link } from 'react-router-dom';

export default function SignUp() {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [form, setForm] = useState({
    firstName: '',
    lastName: '',
    displayId: '',
    password: '',
    confirm: ''
  });
  const [suggestion, setSuggestion] = useState('');
  const [createdDisplayId, setCreatedDisplayId] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const onChange = (e) => setForm({...form, [e.target.name]: e.target.value});

  // Suggest a display id based on first name when user types it
  const slug = (s='') => s.toLowerCase().replace(/[^a-z0-9]+/g, '').slice(0,16);
  const randDigits = (n=3) => Math.floor(Math.random()*Math.pow(10,n)).toString().padStart(n,'0');
  React.useEffect(()=>{
    if(form.firstName && !form.displayId){
      setSuggestion(`${slug(form.firstName)}${randDigits(3)}`);
    }
  }, [form.firstName, form.displayId]);

  const onSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    // Basic client-side validation and password policy (similar to common policies)
    if(!form.displayId || !form.displayId.trim()) return setError('Display ID is required');
    if(!form.firstName || !form.firstName.trim()) return setError('First name is required');
    // Password policy checks
    const pw = form.password || '';
    const violations = [];
    if(pw.length < 8) violations.push('At least 8 characters');
    if(!/[a-z]/.test(pw)) violations.push('One lowercase letter');
    if(!/[A-Z]/.test(pw)) violations.push('One uppercase letter');
    if(!/[0-9]/.test(pw)) violations.push('One number');
    if(!/[!@#$%^&*()_+\-=[\]{};:\"\\|,.<>/?]/.test(pw)) violations.push('One special character');
    if(violations.length) return setError('Password policy: ' + violations.join(', '));
    if(form.password !== form.confirm) return setError('Passwords do not match');
    try{
      const payload = {display_id: form.displayId, first_name: form.firstName, last_name: form.lastName, password: form.password};
      const res = await fetch('/api/auth/signup', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
      let j = {};
      try{ j = await res.json(); }catch(_){ }
      if(!res.ok){
        // Friendly descriptions for common statuses
        if(res.status === 404){
          return setError('404 Not Found — backend endpoint not reachable. Is the backend running on http://localhost:5000?');
        }
        const msg = (j && j.error) ? j.error : (res.statusText || 'Signup failed');
        return setError(msg + ` (status ${res.status})`);
      }
      if(j && j.ok === false){
        return setError(j.error || 'Signup failed');
      }

      // On success: show a neat confirmation and ask user to sign in
      const created = form.displayId || suggestion;
      setCreatedDisplayId(created);
      setSuccess('Account created successfully. Please sign in to continue.');
      // Optionally clear sensitive fields (keep displayId for convenience)
      setForm({...form, password: '', confirm: ''});
    }catch(err){ setError('Network error') }
  }

  if(success){
    return (
      <div className="auth-page">
        <div className="auth-form">
          <h2>Account created</h2>
          <div style={{marginTop:8, marginBottom:12}}>{success}</div>
          <div style={{marginBottom:8}}>
            <strong>Display ID:</strong> <span style={{fontFamily:'monospace',marginLeft:8}}>{createdDisplayId}</span>
            <button className="copy-btn" style={{marginLeft:8}} onClick={()=>navigator.clipboard.writeText(createdDisplayId)}>Copy</button>
          </div>
          <div style={{display:'flex',gap:8}}>
            <Link to={`/signin?display_id=${encodeURIComponent(createdDisplayId)}`}><button className="primary">Sign In</button></Link>
            <Link to="/">Back to Home</Link>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="auth-page">
      <form className="auth-form" onSubmit={onSubmit}>
        <h2>Create account</h2>
        <label>
          First name
          <input name="firstName" placeholder="First name" value={form.firstName} onChange={onChange} required aria-label="first name" />
        </label>
        <label>
          Last name
          <input name="lastName" placeholder="Last name" value={form.lastName} onChange={onChange} aria-label="last name" />
        </label>
        <label>
          Display Name-ID
          <div style={{display:'flex',gap:8,alignItems:'center'}}>
            <input name="displayId" placeholder="Display Name-ID" value={form.displayId} onChange={onChange} required aria-label="display id" />
            {(!form.displayId && suggestion) && (
              <button type="button" className="secondary" onClick={()=>setForm({...form, displayId: suggestion})}>Use: {suggestion}</button>
            )}
          </div>
        </label>
        <label>
          Password
          <div style={{display:'flex',alignItems:'center',gap:8}}>
            <input name="password" id="password" type={showPassword ? 'text' : 'password'} placeholder="Password" value={form.password} onChange={onChange} required aria-label="password" />
            <button type="button" className="secondary" onClick={()=>setShowPassword(s=>!s)} aria-label="toggle password">{showPassword? 'Hide' : 'Show'}</button>
          </div>
        </label>
        <label>
          Confirm Password
          <div style={{display:'flex',alignItems:'center',gap:8}}>
            <input name="confirm" id="confirm" type={showConfirm ? 'text' : 'password'} placeholder="Confirm Password" value={form.confirm} onChange={onChange} required aria-label="confirm password" />
            <button type="button" className="secondary" onClick={()=>setShowConfirm(s=>!s)} aria-label="toggle confirm">{showConfirm? 'Hide' : 'Show'}</button>
          </div>
        </label>
        <div className="error">{error}</div>
        <div className="auth-actions">
          <button type="submit" className="primary">Sign Up</button>
          <Link to="/signin" className="link">Already have an account?</Link>
        </div>
      </form>
    </div>
  )
}
