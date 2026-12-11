import { useEffect, useState } from 'react'
import DoctorDirectory from '../doctors/DoctorDirectory'
import {
  clinicDateNow,
  formatClinicDateTime,
  getClinicScheduleConfig,
  getSlots,
} from '../../services/scheduleApi'

export default function AvailableSlotPicker({
  value,
  onChange,
  onSlotSelect,
  disabled = false,
  refreshKey = 0,
  idPrefix = 'available-slot-picker',
  sameDayOnly = false,
}) {
  const [config, setConfig] = useState(null)
  const [configError, setConfigError] = useState('')
  const [doctorId, setDoctorId] = useState('')
  const [date, setDate] = useState('')
  const [slotsResult, setSlotsResult] = useState({ key: '', items: [], error: '' })

  useEffect(() => {
    let active = true
    getClinicScheduleConfig()
      .then((scheduleConfig) => {
        if (!active) return
        setConfig(scheduleConfig)
        setDate(clinicDateNow(scheduleConfig.timezone))
      })
      .catch((requestError) => {
        if (active) {
          setConfigError(requestError.response?.data?.error?.message || 'Unable to load clinic schedule settings.')
        }
      })
    return () => {
      active = false
    }
  }, [sameDayOnly])

  const queryKey = config && doctorId && date ? `${doctorId}:${date}:${refreshKey}` : ''
  const hasCurrentSlots = slotsResult.key === queryKey
  const slots = hasCurrentSlots ? slotsResult.items : []
  const error = hasCurrentSlots ? slotsResult.error : ''
  const loading = Boolean(queryKey && !hasCurrentSlots)

  useEffect(() => {
    if (!queryKey) return undefined
    let active = true
    getSlots({ doctorId: Number(doctorId), startDate: date, endDate: date })
      .then((items) => {
        if (active) setSlotsResult({ key: queryKey, items, error: '' })
      })
      .catch((requestError) => {
        if (active) {
          setSlotsResult({
            key: queryKey,
            items: [],
            error: requestError.response?.data?.error?.message || 'Unable to load available slots.',
          })
        }
      })
    return () => {
      active = false
    }
  }, [date, doctorId, queryKey])

  function changeDoctor(nextDoctorId) {
    setDoctorId(nextDoctorId)
    onChange('')
    onSlotSelect?.(null)
  }

  function changeDate(nextDate) {
    setDate(nextDate)
    onChange('')
    onSlotSelect?.(null)
  }

  return (
    <fieldset className="available-slot-picker" disabled={disabled}>
      <legend>Choose an appointment slot</legend>
      {configError && <p className="form-error" role="alert">{configError}</p>}
      <DoctorDirectory
        id={`${idPrefix}-doctor`}
        value={doctorId}
        onChange={changeDoctor}
      />
      {!sameDayOnly && (
        <>
          <label htmlFor={`${idPrefix}-date`}>Appointment date</label>
          <input
            id={`${idPrefix}-date`}
            type="date"
            min={config ? clinicDateNow(config.timezone) : undefined}
            value={date}
            onChange={(event) => changeDate(event.target.value)}
          />
        </>
      )}
      {sameDayOnly && config && (
        <p><strong>Today:</strong> {date}</p>
      )}
      {loading && <p role="status">Loading available slots...</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {!loading && !error && doctorId && slots.length === 0 && <p>No available slots for this date.</p>}
      {!loading && !error && slots.length > 0 && (
        <div className="available-slot-options">
          {slots.filter((slot) => slot.available).map((slot) => (
            <label key={slot.slotId}>
              <input
                type="radio"
                name={`${idPrefix}-slot`}
                value={slot.slotId}
                checked={String(value) === String(slot.slotId)}
                onChange={() => {
                  onChange(slot.slotId)
                  onSlotSelect?.(slot)
                }}
              />
              {formatClinicDateTime(slot.startAt, config.timezone)}
            </label>
          ))}
        </div>
      )}
    </fieldset>
  )
}
