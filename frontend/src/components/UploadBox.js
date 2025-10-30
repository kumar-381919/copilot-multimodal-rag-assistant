import React, { useState } from 'react';

export default function UploadBox({token}){
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('');

  const onChange = (e)=> setFile(e.target.files[0]);

  const upload = async ()=>{
    if(!file) return setStatus('Select a file');
    setStatus('Uploading...');
    const fd = new FormData();
    fd.append('file', file);
    const res = await fetch('/api/ingest/upload', {method:'POST', body: fd, headers: token ? {Authorization: `Bearer ${token}`} : {}});
    if(res.ok) setStatus('Uploaded and ingested'); else setStatus('Upload failed');
  }

  return (
    <div>
      <div style={{fontSize:12,color:'#555',marginBottom:6}}>Upload & ingest</div>
      <input type="file" onChange={onChange} />
      <div style={{marginTop:8}}>
        <button onClick={upload}>Upload</button>
      </div>
      <div style={{marginTop:8,fontSize:12}}>{status}</div>
    </div>
  )
}
