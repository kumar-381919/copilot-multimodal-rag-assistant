import React, { useEffect, useState } from 'react';

export default function DynamicDots(){
  const patterns = ['.','..','...','.','..','...'];
  const [i, setI] = useState(0);
  useEffect(()=>{
    const t = setInterval(()=> setI(v => (v+1) % patterns.length), 400);
    return ()=> clearInterval(t);
  },[]);
  return <span aria-hidden style={{fontFamily:'monospace',paddingLeft:6}}>{patterns[i]}</span>
}
