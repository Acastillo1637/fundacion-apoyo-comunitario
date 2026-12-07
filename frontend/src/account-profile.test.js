import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { JSDOM } from 'jsdom';
import { createServer } from 'vite';
import { installDialogSupport } from './test-support/dialogs.js';

let vite, dom, root, host, StaffProfile, clearPrivateData;
const originalFetch = globalThis.fetch;
const user = {id:'own-account',first_name:'Paula',last_name:'Ríos',email:'coordinacion@example.org',roles:[],available_portals:['operations'],management_revision:0};
before(async () => {
  dom = new JSDOM('<div id="root"></div>', {url:'http://localhost/mi-cuenta'});
  Object.assign(globalThis,{window:dom.window,document:dom.window.document,HTMLElement:dom.window.HTMLElement,FormData:dom.window.FormData,IS_REACT_ACT_ENVIRONMENT:true});
  installDialogSupport(dom.window);
  host = document.querySelector('#root');
  vite = await createServer({server:{middlewareMode:true,hmr:{port:24719}},appType:'custom'});
  StaffProfile = (await vite.ssrLoadModule('/src/accounts/Workspace.jsx')).StaffProfile;
  clearPrivateData = (await vite.ssrLoadModule('/src/api.js')).clearPrivateData;
});
after(async () => {if(root)await act(()=>root.unmount());globalThis.fetch=originalFetch;await vite?.close();dom?.window.close();});

test('Mi cuenta guarda el contacto, lo recupera al volver y mantiene el correo protegido', async () => {
  let stored={...user,contact:{phone:'+56977020104',commune:'Renca',address:'Oficina comunitaria'}};
  let sent, security=false, updated;
  globalThis.fetch=async (url,options) => {
    let data;
    if(url==='/api/communes/')data={communes:['Renca','Santiago']};
    else if(url==='/api/account-profile/') {
      if(options.method==='PATCH') {
        sent=JSON.parse(options.body);
        stored={...stored,first_name:sent.first_name,last_name:sent.last_name,management_revision:1,contact:{phone:'+56'+sent.phone,commune:sent.commune,address:sent.address}};
      }
      data=stored;
    } else throw new Error('Unexpected request '+url);
    return new Response(JSON.stringify(data),{status:200,headers:{'Content-Type':'application/json'}});
  };
  async function mount() {
    clearPrivateData();root=createRoot(host);
    await act(async()=>root.render(React.createElement(StaffProfile,{user,setUser:value=>updated=value,onSecurity:()=>security=true})));
  }
  await mount();
  assert.match(host.textContent,/Secretaría y operaciones/);
  assert.equal(host.querySelector('input[type="email"]').readOnly,true);
  assert.equal(host.querySelector('[name="phone"]').value,'977020104');
  assert.equal(host.querySelector('[name="phone"]').required,true);
  host.querySelector('[name="address"]').value='Nueva oficina';
  await act(async()=>host.querySelector('form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
  assert.equal(sent.address,'Nueva oficina');assert.equal(sent.revision,0);
  assert.equal('email' in sent,false);assert.equal('roles' in sent,false);
  assert.equal(updated.contact.address,'Nueva oficina');
  await act(()=>root.unmount());root=null;
  await mount();
  assert.equal(host.querySelector('[name="address"]').value,'Nueva oficina');
  assert.match(host.querySelector('.staff-account-summary').textContent,/\+56 9 7702 0104/);
  await act(()=>[...host.querySelectorAll('button')].find(item=>item.textContent==='Seguridad de cuenta').click());
  assert.equal(security,true);
});
