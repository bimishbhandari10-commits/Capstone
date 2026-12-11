import { useCallback, useRef, useState } from 'react'
import { createAppointment } from '../services/appointmentApi'
import { makeIdempotencyKey, requestErrorMessage } from '../utils/appointmentHelpers'

export function useBooking({ receptionist, onBooked }) {
  const [selectedSlotId, setSelectedSlotId] = useState('')
  const [selectedPatientId, setSelectedPatientId] = useState('')
  const [slotRefreshKey, setSlotRefreshKey] = useState(0)
  const [submitting, setSubmitting] = useState(false)
  const [bookingError, setBookingError] = useState('')
  const [success, setSuccess] = useState('')
  const requestKey = useRef(null)

  const chooseSlot = useCallback((slotId) => {
    requestKey.current = null
    setSelectedSlotId(slotId)
    setBookingError('')
    setSuccess('')
  }, [])

  const choosePatient = useCallback((value) => {
    requestKey.current = null
    setSelectedPatientId(value)
    setBookingError('')
    setSuccess('')
  }, [])

  const clearPatientSelection = useCallback(() => {
    requestKey.current = null
    setSelectedPatientId('')
  }, [])

  const refreshSlots = useCallback(() => {
    setSlotRefreshKey((current) => current + 1)
    setSelectedSlotId('')
  }, [])

  async function handleBooking(event) {
    event.preventDefault()
    setBookingError('')
    setSuccess('')
    if (!selectedSlotId || (receptionist && !selectedPatientId)) {
      setBookingError(receptionist
        ? 'Select a patient and an available slot.'
        : 'Select an available slot.')
      return
    }

    setSubmitting(true)
    try {
      if (!requestKey.current) requestKey.current = makeIdempotencyKey()
      const payload = { slot_id: Number(selectedSlotId) }
      if (receptionist) payload.patient_id = Number(selectedPatientId)
      const result = await createAppointment(payload, requestKey.current)
      requestKey.current = null
      setSelectedSlotId('')
      setSlotRefreshKey((current) => current + 1)
      setSuccess(result.replayed
        ? 'Your previous booking request was confirmed.'
        : 'Appointment booked successfully.')
      onBooked()
    } catch (error) {
      const apiError = error.response?.data?.error
      setBookingError(requestErrorMessage(error))
      if (error.response?.status === 409 && apiError?.code === 'SLOT_UNAVAILABLE') {
        requestKey.current = null
        setSelectedSlotId('')
        setSlotRefreshKey((current) => current + 1)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return {
    selectedSlotId,
    selectedPatientId,
    slotRefreshKey,
    submitting,
    bookingError,
    success,
    chooseSlot,
    choosePatient,
    clearPatientSelection,
    refreshSlots,
    handleBooking,
  }
}
