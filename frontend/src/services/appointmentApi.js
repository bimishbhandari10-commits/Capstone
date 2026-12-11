import api from './api'

export async function createAppointment(payload, idempotencyKey) {
  const { data } = await api.post('/appointments', payload, {
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return data.data
}

export async function cancelAppointment(appointmentId, expectedVersion, reason) {
  const payload = { expected_version: expectedVersion }
  if (reason) payload.reason = reason
  const { data } = await api.post(`/appointments/${appointmentId}/cancel`, payload)
  return data.data.appointment
}

export async function rescheduleAppointment(appointmentId, newSlotId, expectedVersion) {
  const { data } = await api.post(`/appointments/${appointmentId}/reschedule`, {
    new_slot_id: newSlotId,
    expected_version: expectedVersion,
  })
  return data.data.appointment
}

export async function checkInAppointment(appointmentId, expectedVersion) {
  const { data } = await api.post(`/appointments/${appointmentId}/check-in`, {
    expected_version: expectedVersion,
  })
  return data.data
}

export async function markAppointmentNoShow(appointmentId, expectedVersion) {
  const { data } = await api.post(`/appointments/${appointmentId}/no-show`, {
    expected_version: expectedVersion,
  })
  return data.data.appointment
}

export async function createWalkIn(payload, idempotencyKey) {
  const { data } = await api.post('/walk-ins', payload, {
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return data.data
}

export async function getAppointments({ startDate, endDate, status, patientId, page = 1, limit = 20, signal } = {}) {
  const params = { page, limit }
  if (startDate) params.start_date = startDate
  if (endDate) params.end_date = endDate
  if (status) params.status = status
  if (patientId) params.patient_id = patientId
  const { data } = await api.get('/appointments', { params, signal })
  return data.data
}

export async function getAppointment(appointmentId) {
  const { data } = await api.get(`/appointments/${appointmentId}`)
  return data.data.appointment
}
