import React from 'react';
import { render, fireEvent, screen, waitFor } from '@testing-library/react';
import ChatWindow from '../components/ChatWindow';

beforeEach(()=> fetch.resetMocks());

test('renders chat window and handles streaming response', async ()=>{
  // simulate a streaming response by returning concatenated chunks separated by \n\n
  const stream = 'data: Hello\n\ndata:  world\n\n';
  // jest/jsdom doesn't provide a native browser ReadableStream with getReader in all setups
  // so mock the response body to expose getReader() which returns an async read() method
  fetch.mockResponseOnce(() => Promise.resolve({ ok: true, body: {
    getReader(){
      let called = false;
      return {
        async read(){
          if(called) return { value: undefined, done: true };
          called = true;
          return { value: new TextEncoder().encode(stream), done: false };
        }
      }
    }
  }}));

  const { container } = render(<ChatWindow />);
  const textarea = screen.getByRole('textbox');
  fireEvent.change(textarea, {target:{value:'hi'}});
  const send = screen.getByRole('button', {name: /Send/i});
  fireEvent.click(send);

  // Expect an assistant message element to appear (we now render role as layout classes)
  await waitFor(()=> expect(container.querySelector('.msg.assistant')).toBeInTheDocument());
});
