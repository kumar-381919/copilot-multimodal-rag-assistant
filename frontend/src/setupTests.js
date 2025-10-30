// setup jest fetch mock and test environment polyfills
import 'regenerator-runtime/runtime';
import 'web-streams-polyfill/ponyfill';
import '@testing-library/jest-dom';
import fetchMock from 'jest-fetch-mock';
fetchMock.enableMocks();

// ensure ReadableStream is available in the Jest/jsdom environment
try{
	// some bundlers export ReadableStream as a named export
	const { ReadableStream } = require('web-streams-polyfill/ponyfill');
	if (typeof global.ReadableStream === 'undefined') global.ReadableStream = ReadableStream;
}catch(e){
	// ignore if not available
}
// polyfill TextEncoder/TextDecoder for Node test environment
try{
	const { TextEncoder, TextDecoder } = require('util');
	if (typeof global.TextEncoder === 'undefined') global.TextEncoder = TextEncoder;
	if (typeof global.TextDecoder === 'undefined') global.TextDecoder = TextDecoder;
}catch(e){ /* ignore */ }
