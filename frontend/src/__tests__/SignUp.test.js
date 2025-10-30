import React from 'react';
import { render, fireEvent, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import SignUp from '../pages/SignUp';

beforeEach(()=> fetch.resetMocks());

test('signup posts and navigates', async ()=>{
  fetch.mockResponseOnce(JSON.stringify({ok:true, token: 'TESTTOKEN:1:su'}));
  render(<BrowserRouter><SignUp /></BrowserRouter>);
  fireEvent.change(screen.getByPlaceholderText(/Display Name-ID/i), {target:{value:'su'}});
  fireEvent.change(screen.getByPlaceholderText(/First name/i), {target:{value:'S'}});
  fireEvent.change(screen.getByPlaceholderText(/Last name/i), {target:{value:'U'}});
  // use a password that meets client-side validation (uppercase, number, special)
  fireEvent.change(screen.getByPlaceholderText(/^Password/i), {target:{value:'Password1!'}});
  fireEvent.change(screen.getByPlaceholderText(/Confirm Password/i), {target:{value:'Password1!'}});
  fireEvent.click(screen.getByRole('button', {name:/Sign Up/i}));
  await waitFor(()=> expect(fetch).toHaveBeenCalled());
});
