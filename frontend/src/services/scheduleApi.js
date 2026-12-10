import api from './api'

export async function getClinicScheduleConfig() {
  const { data } = await api.get('/auth/config')
  return data.data
}

export async function getSlots({ doctorId, startDate, endDate }) {
  const params = { start_date: startDate, end_date: endDate }
  if (doctorId) params.doctor_id = doctorId
  const { data } = await api.get('/slots', { params })
  return data.data.items
}

export async function createSlot(payload) {
  const { data } = await api.post('/slots', payload)
  return data.data.slot
}

export async function updateSlot(slotId, payload) {
  const { data } = await api.patch(`/slots/${slotId}`, payload)
  return data.data.slot
}

export async function deleteSlot(slotId) {
  await api.delete(`/slots/${slotId}`)
}

function timezoneOffsetMinutes(timestamp, timeZone) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(new Date(timestamp))
  const values = Object.fromEntries(parts.map(({ type, value }) => [type, value]))
  const zonedAsUtc = Date.UTC(
    Number(values.year),
    Number(values.month) - 1,
    Number(values.day),
    Number(values.hour),
    Number(values.minute),
    Number(values.second),
  )
  return (zonedAsUtc - timestamp) / 60000
}

export function clinicLocalDateTimeToIso(localDateTime, timeZone) {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(localDateTime)
  if (!match) throw new Error('Enter a valid clinic-local date and time.')

  const [, year, month, day, hour, minute] = match
  const wallTime = Date.UTC(
    Number(year),
    Number(month) - 1,
    Number(day),
    Number(hour),
    Number(minute),
  )
  const offset = timezoneOffsetMinutes(wallTime, timeZone)
  const instant = wallTime - offset * 60000
  if (timezoneOffsetMinutes(instant, timeZone) !== offset) {
    throw new Error('This local time falls within a timezone transition. Choose another time.')
  }

  const sign = offset < 0 ? '-' : '+'
  const absoluteOffset = Math.abs(offset)
  const offsetHours = String(Math.floor(absoluteOffset / 60)).padStart(2, '0')
  const offsetMinutes = String(absoluteOffset % 60).padStart(2, '0')
  return `${localDateTime}:00${sign}${offsetHours}:${offsetMinutes}`
}

export function clinicDateNow(timeZone) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date())
  const values = Object.fromEntries(parts.map(({ type, value }) => [type, value]))
  return `${values.year}-${values.month}-${values.day}`
}

export function clinicDateTimeParts(timestamp, timeZone) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(new Date(timestamp))
  const values = Object.fromEntries(parts.map(({ type, value }) => [type, value]))
  return {
    date: `${values.year}-${values.month}-${values.day}`,
    time: `${values.hour}:${values.minute}`,
  }
}

export function formatClinicDateTime(timestamp, timeZone) {
  return new Intl.DateTimeFormat(undefined, {
    timeZone,
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(timestamp))
}
