import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createVercelConfig} from '../../deploy/vercel-config.mjs';

test('Vercel conserva los prefijos de Django antes del fallback de React',()=>{
  const config=createVercelConfig('https://backend.example.test/');
  assert.deepEqual(config.rewrites,[
    ...['api','accounts','admin','static'].map(prefix=>({source:`/${prefix}/:path*`,destination:`https://backend.example.test/${prefix}/:path*`})),
    {source:'/(.*)',destination:'/index.html'},
  ]);
  assert.equal(config.outputDirectory,'frontend/dist');
  assert.equal(JSON.stringify(config).includes('x-vercel-enable-rewrite-caching'),false);
});
test('la configuración no publica rutas hacia un backend ausente, HTTP o con credenciales',()=>{
  for(const value of [undefined,'','not-a-url','http://backend.example.test','https://user:secret@backend.example.test',
    'https://backend.example.test/path','https://backend.example.test/?token=secret','https://backend.example.test/#fragment',
    'https://localhost','https://127.0.0.1','https://[::1]'])assert.throws(()=>createVercelConfig(value));
});
