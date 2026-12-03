const API_BASE_URL = 'https://api.retrospeedlab.com'
const LOCAL_PREFIX = '/live-api'

export const localPath = (path) => path.slice(LOCAL_PREFIX.length)

export const localBase = (code) => code.replace(API_BASE_URL, LOCAL_PREFIX)

// the API allows only the real origins, so the dev server fetches it for the browser
export const liveApi = () => ({
  name: 'live-api',
  apply: 'serve',
  config: () => ({
    server: { proxy: { [LOCAL_PREFIX]: { target: API_BASE_URL, changeOrigin: true, rewrite: localPath } } },
  }),
  transform: (code, id) => (id.endsWith('/shared/api.ts') ? localBase(code) : null),
})
