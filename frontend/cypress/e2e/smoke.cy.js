describe('Smoke E2E', ()=>{
  it('signup -> profile -> upload -> chat (smoke)', ()=>{
    // Stub signup and signin endpoints so E2E can run without a backend
    cy.intercept('POST', '/api/auth/signup', { statusCode: 200, body: { ok:true, token: 'E2E_TOKEN' } }).as('signup');
    cy.intercept('POST', '/api/auth/signin', { statusCode: 200, body: { ok:true, token: 'E2E_TOKEN' } }).as('signin');
    // stub profile PUT
    cy.intercept('PUT', '/api/auth/me', { statusCode:200, body: { ok:true } }).as('saveProfile');
    // stub ingest upload
    cy.intercept('POST', '/api/ingest/upload', { statusCode:200, body: { ok:true } }).as('upload');
    // stub chat query to return SSE-like text (ChatWindow supports text fallback)
    cy.intercept('POST', '/api/chat/rag/query', (req) => {
      req.reply({
        statusCode: 200,
        headers: { 'content-type': 'text/plain' },
        body: 'data: Hello from assistant\n\n'
      })
    }).as('chat');

    cy.visit('/signup');
    cy.get('input[name="displayId"]').type('e2euser');
    cy.get('input[name="firstName"]').type('E2E');
    cy.get('input[name="lastName"]').type('User');
    cy.get('input[name="password"]').type('password');
    cy.get('input[name="confirm"]').type('password');
    cy.get('button[type="submit"]').click();
    cy.wait('@signup');
    cy.url().should('include', '/chat');

  cy.visit('/profile');
  cy.get('input[name="first_name"]').clear().type('E2E2');
  cy.get('button').contains('Save').click();
  cy.wait('@saveProfile');

    // Upload a file using fixture
  cy.visit('/chat');
  cy.get('input[type=file]').attachFile('sample.txt');
  cy.get('button').contains('Upload').click();
  cy.wait('@upload');

    // Send a chat and expect assistant response in UI
    cy.get('textarea').type('Hello from E2E');
    cy.get('button').contains('Send').click();
    cy.wait('@chat');
    cy.contains('assistant', {timeout: 10000});
  })
})
