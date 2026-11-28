import {createVercelConfig} from './deploy/vercel-config.mjs';

export const config = createVercelConfig(process.env.BACKEND_ORIGIN);
