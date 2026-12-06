let csrfToken = '';
const pendingReads = new Map();
const snapshots = new Map();
const pendingWrites = new Set();
let generation = 0;

// Only initial display data: api() still fetches on every visit/refresh.
// Keep private responses in memory, bounded and cleared on every mutation.
export function readSnapshot(path) {
  const entry = snapshots.get(path);
  if (!entry || Date.now() - entry.at > 60000) { snapshots.delete(path); return null; }
  return structuredClone(entry.data);
}

function invalidateReads() {
  generation++;
  snapshots.clear();
  pendingReads.clear();
}

export function clearPrivateData() { invalidateReads(); }

let warming = false;
export async function warmRead(path) {
  // One optional read at a time; do not start while a write is pending.
  // Callers supply only read-only section entry points, never action URLs.
  if (warming || pendingWrites.size || readSnapshot(path)) return;
  warming = true;
  try { await api(path); } catch { /* Navigation will show the normal error. */ }
  finally { warming = false; }
}

export function api(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const shareable = method === 'GET' && Object.keys(options).every(key => key === 'method');
  // Share only simultaneous reads. Completed responses are never cached, and
  // mutations (including login/logout) prevent reuse of earlier requests.
  if (method !== 'GET') invalidateReads();
  if (!shareable) {
    if (method === 'GET') return sendRequest(path, options);
    const signature = options.body instanceof FormData
      ? JSON.stringify([...options.body.entries()].map(([name,value]) => [name, typeof value === 'string' ? value : [value.name,value.size,value.type,value.lastModified]]))
      : options.body || '';
    const key = `${method}:${path}:${signature}`;
    if (pendingWrites.has(key)) return Promise.reject(new Error('Esta operación sigue en proceso. Espera su resultado antes de volver a enviarla.'));
    pendingWrites.add(key);
    return sendRequest(path, options).finally(() => { pendingWrites.delete(key); invalidateReads(); });
  }
  if (pendingReads.has(path)) return pendingReads.get(path);
  const startedGeneration = generation;
  const pending = sendRequest(path, options).then(data => {
    if (generation === startedGeneration && path !== 'session/' && !path.startsWith('security/')) {
      if (snapshots.size >= 100) snapshots.delete(snapshots.keys().next().value);
      snapshots.set(path, { data: structuredClone(data), at: Date.now() });
    }
    return data;
  }).finally(() => {
    if (pendingReads.get(path) === pending) pendingReads.delete(path);
  });
  pendingReads.set(path, pending);
  return pending;
}

const labels = {
  date: 'Fecha', end_date: 'Fecha de término', skills: 'Habilidades', professions: 'Profesiones', slots: 'Franjas',
  weekday: 'Día', start_time: 'Inicio', end_time: 'Término',
  unavailable_dates: 'Fechas', revision: 'Versión', non_field_errors: '',
};

function describeError(value, prefix = '') {
  if (typeof value === 'string') return `${prefix}${value}`;
  if (Array.isArray(value)) return value.map(item => describeError(item, prefix)).filter(Boolean).join(' ');
  if (value && typeof value === 'object') return Object.entries(value)
    .map(([field, errors]) => describeError(errors, `${prefix}${labels[field] ?? field}${labels[field] === '' ? '' : ': '}`))
    .filter(Boolean).join(' · ');
  return '';
}

async function sendRequest(path, options = {}) {
  let response;
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (options.signal?.aborted) controller.abort();
  else options.signal?.addEventListener('abort', abort, { once: true });
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; controller.abort(); }, 45000);
  const cleanup = () => { clearTimeout(timer); options.signal?.removeEventListener('abort', abort); };
  try {
    response = await fetch(`/api/${path}`, {
      credentials: 'same-origin',
      cache: 'no-store',
      ...options,
      signal: controller.signal,
      headers: { ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(options.method && options.method !== 'GET' ? { 'X-CSRFToken': csrfToken } : {}), ...options.headers },
    });
  } catch (cause) {
    cleanup();
    if (timedOut) throw new Error('El servidor tardó demasiado. Comprueba si la operación se completó antes de volver a enviarla.');
    if (options.signal?.aborted) throw cause;
    throw new Error('No hay conexión con el servidor. Comprueba tu conexión y el estado de la operación antes de volver a enviarla.');
  }
  let data;
  if ([401, 403].includes(response.status)) invalidateReads();
  try {
    data = await response.json();
  } catch (cause) {
    if (timedOut) throw new Error('El servidor tardó demasiado. Comprueba si la operación se completó antes de volver a enviarla.');
    if (options.signal?.aborted) throw cause;
    if (response.status === 403) {
      throw new Error('No se pudo validar la seguridad de la sesión. Recarga la página y vuelve a intentarlo.');
    }
    if (response.status >= 500) {
      throw new Error('El servidor no pudo completar la solicitud. Revisa la terminal de Django.');
    }
    throw new Error('El servidor devolvió una respuesta inesperada. Recarga la página y verifica que Django esté iniciado.');
  } finally {
    cleanup();
  }
  if (!data || typeof data !== 'object' || (response.ok && Array.isArray(data))) {
    throw new Error('El servidor devolvió una respuesta inesperada. Recarga la página.');
  }
  if (data.csrf_token) csrfToken = data.csrf_token;
  if (!response.ok) {
    const fallback = response.status === 429 ? 'Demasiadas solicitudes. Espera antes de continuar.'
      : response.status === 409 ? 'Los datos cambiaron en otra sesión. Recarga antes de continuar.'
      : response.status === 503 ? 'El servicio está ocupado. Revisa el estado antes de repetir la operación.' : 'No fue posible completar la solicitud.';
    const error = new Error(data.detail || describeError(data) || fallback);
    error.status = response.status;
    error.code = data.code;
    error.retryAfter = response.headers.get('Retry-After');
    error.continueUrl = data.continue_url;
    error.mfaRequired = data.mfa_required;
    throw error;
  }
  return data;
}
