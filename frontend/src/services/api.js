import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
})

let csrfToken = null

export function setCsrfToken(token) {
  csrfToken = token
}

api.interceptors.request.use((config) => {
  if (csrfToken && !['get', 'head', 'options'].includes(config.method?.toLowerCase())) {
    config.headers['X-CSRF-Token'] = csrfToken
  }
  return config
})

export default api
