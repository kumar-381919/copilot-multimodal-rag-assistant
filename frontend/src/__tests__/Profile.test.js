import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import Profile from '../pages/Profile';
import { BrowserRouter } from 'react-router-dom';

beforeEach(()=> fetch.resetMocks());

test('loads profile and saves updates', async ()=>{
  fetch.mockResponseOnce(JSON.stringify({ok:true, user: {display_id:'tester', first_name:'T', last_name:'User', streaming:true}}));
  render(<BrowserRouter><Profile /></BrowserRouter>);
  await waitFor(()=> expect(screen.getByDisplayValue('tester')).toBeInTheDocument());
  // mock PUT
  fetch.mockResponseOnce(JSON.stringify({ok:true}));
  const save = screen.getByRole('button', {name:/Save/i});
  fireEvent.click(save);
  await waitFor(()=> expect(fetch).toHaveBeenCalledTimes(2));
});
