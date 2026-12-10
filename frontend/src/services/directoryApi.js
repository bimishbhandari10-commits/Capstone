import api from './api'

export async function getPatients({ search = '', page = 1, limit = 20 }) {
  const { data } = await api.get('/patients', {
    params: { search, page, limit },
  })
  return data.data
}

export async function createPatient(payload) {
  const { data } = await api.post('/patients', payload)
  return data.data.patient
}

export async function getDoctors({ includeInactive = false } = {}) {
  const { data } = await api.get('/doctors', {
    params: includeInactive ? { includeInactive: true } : {},
  })
  return data.data.items
}
