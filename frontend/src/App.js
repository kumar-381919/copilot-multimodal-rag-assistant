import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import SignIn from './pages/SignIn';
import SignUp from './pages/SignUp';
import ChatPage from './pages/ChatPage';
import Profile from './pages/Profile';

export default function App(){
  return (
    <Router>
      <Routes>
        <Route path="/signin" element={<SignIn />} />
        <Route path="/signup" element={<SignUp />} />
        <Route path="/chat" element={<ChatPage />} />
  <Route path="/profile" element={<Profile />} />
        <Route path="/" element={<SignIn />} />
      </Routes>
    </Router>
  )
}
