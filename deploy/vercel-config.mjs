// The backend origin is deployment configuration, never a browser credential.
export function createVercelConfig(rawOrigin) {
  let origin;
  try { origin = new URL(rawOrigin); } catch { throw new Error('Configura BACKEND_ORIGIN con el origen HTTPS público de Django.'); }
  if (origin.protocol !== 'https:' || origin.username || origin.password || origin.search || origin.hash ||
      origin.pathname !== '/' || ['localhost','127.0.0.1','[::1]'].includes(origin.hostname)) {
    throw new Error('BACKEND_ORIGIN debe ser un origen HTTPS sin credenciales, rutas ni parámetros.');
  }
  return {
    framework: 'vite',
    installCommand: 'npm --prefix frontend ci',
    buildCommand: 'npm --prefix frontend run build',
    outputDirectory: 'frontend/dist',
    rewrites: [
      ...['api','accounts','admin','static'].map(prefix => ({
        source: `/${prefix}/:path*`, destination: `${origin.origin}/${prefix}/:path*`,
      })),
      {source:'/(.*)', destination:'/index.html'},
    ],
    headers: [{source:'/(.*)',headers:[
      {key:'X-Content-Type-Options',value:'nosniff'},
      {key:'Referrer-Policy',value:'strict-origin-when-cross-origin'},
      {key:'X-Frame-Options',value:'DENY'},
    ]}],
  };
}
