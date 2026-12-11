import { useEffect, useState } from 'react'
import DoctorDirectory from '../doctors/DoctorDirectory'
import {
  clinicDateNow,
  clinicDateTimeParts,
  clinicLocalDateTimeToIso,
  formatClinicDateTime,
  getClinicScheduleConfig,
  getSlots,
  createSlot,
  deleteSlot,
  updateSlot,
} from '../../services/scheduleApi'

function errorMessage(error) {
  return error.response?.data?.error?.message || error.message || 'Schedule request failed.'
}

function addMinutes(value, minutes) {
  const [hours, currentMinutes] = value.split(':').map(Number)
  const total = hours * 60 + currentMinutes + minutes
  return `${String(Math.floor(total / 60) % 24).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

export default function ScheduleManager({ administrator = false }) {
  const [config, setConfig] = useState(null)
  const [configError, setConfigError] = useState('')
  const [doctorId, setDoctorId] = useState('')
  const [date, setDate] = useState('')
  const [slotsResult, setSlotsResult] = useState({ key: '', items: [], error: '' })
  const [refreshKey, setRefreshKey] = useState(0)
  const [startTime, setStartTime] = useState('09:00')
  const [endTime, setEndTime] = useState('09:30')
  const [editingSlot, setEditingSlot] = useState(null)
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true
    getClinicScheduleConfig()
      .then((scheduleConfig) => {
        if (!active) return
        setConfig(scheduleConfig)
        setDate(clinicDateNow(scheduleConfig.timezone))
        setStartTime(scheduleConfig.openTime)
        setEndTime(addMinutes(scheduleConfig.openTime, scheduleConfig.slotDurationMinutes))
      })
      .catch((error) => {
        if (active) setConfigError(errorMessage(error))
      })
    return () => {
      active = false
    }
  }, [])

  const queryKey = config && date && (!administrator || doctorId)
    ? `${administrator ? doctorId : 'doctor'}:${date}:${refreshKey}`
    : ''
  const hasCurrentSlots = slotsResult.key === queryKey
  const slots = hasCurrentSlots ? slotsResult.items : []
  const slotsError = hasCurrentSlots ? slotsResult.error : ''
  const loading = Boolean(queryKey && !hasCurrentSlots)

  useEffect(() => {
    if (!queryKey) return undefined
    let active = true
    getSlots({
      doctorId: administrator ? Number(doctorId) : undefined,
      startDate: date,
      endDate: date,
    })
      .then((items) => {
        if (active) setSlotsResult({ key: queryKey, items, error: '' })
      })
      .catch((error) => {
        if (active) setSlotsResult({ key: queryKey, items: [], error: errorMessage(error) })
      })
    return () => {
      active = false
    }
  }, [administrator, config, date, doctorId, queryKey])

  function resetForm() {
    setEditingSlot(null)
    setStartTime(config.openTime)
    setEndTime(addMinutes(config.openTime, config.slotDurationMinutes))
    setFormError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setSubmitting(true)
    setFormError('')
    setSuccess('')
    try {
      const payload = {
        start_at: clinicLocalDateTimeToIso(`${date}T${startTime}`, config.timezone),
        end_at: clinicLocalDateTimeToIso(`${date}T${endTime}`, config.timezone),
      }
      if (administrator && !editingSlot) payload.doctor_id = Number(doctorId)
      if (editingSlot) {
        await updateSlot(editingSlot.slotId, payload)
        setSuccess('Schedule slot updated.')
      } else {
        await createSlot(payload)
        setSuccess('Schedule slot published.')
      }
      resetForm()
      setRefreshKey((current) => current + 1)
    } catch (error) {
      setFormError(errorMessage(error))
      if (error.response?.status === 409) setRefreshKey((current) => current + 1)
    } finally {
      setSubmitting(false)
    }
  }

  function handleEdit(slot) {
    const start = clinicDateTimeParts(slot.startAt, config.timezone)
    const end = clinicDateTimeParts(slot.endAt, config.timezone)
    setDate(start.date)
    setStartTime(start.time)
    setEndTime(end.time)
    setEditingSlot(slot)
    setFormError('')
    setSuccess('')
  }

  async function handleDelete(slot) {
    if (!window.confirm('Delete this unreserved schedule slot?')) return
    setSuccess('')
    try {
      await deleteSlot(slot.slotId)
      setSuccess('Schedule slot deleted.')
      if (editingSlot?.slotId === slot.slotId) resetForm()
      setRefreshKey((current) => current + 1)
    } catch (error) {
      setFormError(errorMessage(error))
      if (error.response?.status === 409) setRefreshKey((current) => current + 1)
    }
  }

  function handleDoctorChange(value) {
    setDoctorId(value)
    setEditingSlot(null)
    setFormError('')
    setSuccess('')
  }

  return (
    <section className="schedule-page">
      <h2>{administrator ? 'Manage doctor schedules' : 'My schedule'}</h2>
      {configError && <p className="form-error" role="alert">{configError}</p>}
      {config && (
        <p className="schedule-policy">
          {config.operatingDayNames.join(', ')} | {config.openTime}-{config.closeTime} |
          {' '}{config.slotDurationMinutes}-minute slots | {config.timezone}
        </p>
      )}
      {administrator && (
        <DoctorDirectory value={doctorId} onChange={handleDoctorChange} />
      )}
      <div className="schedule-grid">
        <form className="schedule-form" onSubmit={handleSubmit}>
          <h3>{editingSlot ? 'Edit slot' : 'Publish a slot'}</h3>
          {formError && <p className="form-error" role="alert">{formError}</p>}
          {success && <p className="form-success" role="status">{success}</p>}
          <label htmlFor="schedule-date">Clinic date</label>
          <input
            id="schedule-date"
            type="date"
            min={config ? clinicDateNow(config.timezone) : undefined}
            value={date}
            onChange={(event) => setDate(event.target.value)}
            required
          />
          <label htmlFor="schedule-start">Start time</label>
          <input
            id="schedule-start"
            type="time"
            value={startTime}
            onChange={(event) => setStartTime(event.target.value)}
            required
          />
          <label htmlFor="schedule-end">End time</label>
          <input
            id="schedule-end"
            type="time"
            value={endTime}
            onChange={(event) => setEndTime(event.target.value)}
            required
          />
          <div className="schedule-form-actions">
            <button type="submit" disabled={submitting || !config || (administrator && !doctorId)}>
              {submitting ? 'Saving...' : editingSlot ? 'Save changes' : 'Publish slot'}
            </button>
            {editingSlot && (
              <button type="button" className="secondary-button" onClick={resetForm}>
                Cancel edit
              </button>
            )}
          </div>
        </form>

        <section className="schedule-list" aria-labelledby="schedule-slots-heading">
          <div className="schedule-list-heading">
            <h3 id="schedule-slots-heading">Schedule slots</h3>
            <label htmlFor="schedule-filter-date">Show date</label>
            <input
              id="schedule-filter-date"
              type="date"
              value={date}
              onChange={(event) => setDate(event.target.value)}
            />
          </div>
          {loading && <p role="status">Loading schedule...</p>}
          {slotsError && <p className="form-error" role="alert">{slotsError}</p>}
          {!loading && !slotsError && administrator && !doctorId && <p>Select a doctor to view schedules.</p>}
          {!loading && !slotsError && (!administrator || doctorId) && slots.length === 0 && (
            <p>No schedule slots for this date.</p>
          )}
          {!loading && slots.length > 0 && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Start</th><th>End</th><th>Status</th><th>Actions</th></tr>
                </thead>
                <tbody>
                  {slots.map((slot) => (
                    <tr key={slot.slotId}>
                      <td>{formatClinicDateTime(slot.startAt, config.timezone)}</td>
                      <td>{formatClinicDateTime(slot.endAt, config.timezone)}</td>
                      <td>{slot.available ? 'Available' : 'Reserved or past'}</td>
                      <td>
                        {slot.available ? (
                          <div className="schedule-row-actions">
                            <button type="button" className="secondary-button" onClick={() => handleEdit(slot)}>Edit</button>
                            <button type="button" className="danger-button" onClick={() => handleDelete(slot)}>Delete</button>
                          </div>
                        ) : 'Unavailable'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </section>
  )
}
