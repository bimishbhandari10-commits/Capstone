import api from './api'

export async function getQueue({ doctorId, date, state, signal } = {}) {
  const params = {}
  if (doctorId) params.doctor_id = doctorId
  if (date) params.date = date
  if (state) params.state = state
  const { data } = await api.get('/queue', { params, signal })
  return data.data
}

export async function getAppointmentQueue(appointmentId, { signal } = {}) {
  const { data } = await api.get(`/appointments/${appointmentId}/queue`, { signal })
  return data.data.queue
}

export async function callNext({ date } = {}) {
  const payload = date ? { date } : {}
  const { data } = await api.post('/queue/call-next', payload)
  return data.data.entry
}

export async function transitionQueueEntry(queueId, { targetState, expectedVersion, reason } = {}) {
  const payload = { target_state: targetState, expected_version: expectedVersion }
  if (reason) payload.reason = reason
  const { data } = await api.post(`/queue/${queueId}/transition`, payload)
  return data.data.entry
}
