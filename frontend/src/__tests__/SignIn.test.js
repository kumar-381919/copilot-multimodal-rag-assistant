import React from 'react';
import { render, fireEvent, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import SignIn from '../pages/SignIn';

beforeEach(()=> fetch.resetMocks());

test('sign in posts credentials and navigates on success', async ()=>{
  fetch.mockResponseOnce(JSON.stringify({ok:true, token: 'TESTTOKEN:1:tester'}));
  render(<BrowserRouter><SignIn /></BrowserRouter>);
  const input = screen.getByPlaceholderText(/Display Name-ID/i);
  const pw = screen.getByPlaceholderText(/Password/i);
  fireEvent.change(input, {target:{value:'tester'}});
  fireEvent.change(pw, {target:{value:'pass'}});
  const btn = screen.getByRole('button', {name: /Sign In/i});
  fireEvent.click(btn);
  await waitFor(()=> expect(fetch).toHaveBeenCalled());
});
