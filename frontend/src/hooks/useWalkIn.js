import { useRef, useState } from 'react'
import { createPatient } from '../services/directoryApi'
import { createWalkIn } from '../services/appointmentApi'
import { makeIdempotencyKey, requestErrorMessage } from '../utils/appointmentHelpers'

const EMPTY_REGISTRATION = { name: '', email: '', password: '', contactNumber: '' }

export function useWalkIn({ patientsState, onWalkInCreated }) {
  const [walkInPatientId, setWalkInPatientId] = useState('')
  const [walkInSlotId, setWalkInSlotId] = useState('')
  const [walkInLoading, setWalkInLoading] = useState(false)
  const [walkInError, setWalkInError] = useState('')
  const [walkInSuccess, setWalkInSuccess] = useState('')
  const [walkInRegistration, setWalkInRegistration] = useState({ ...EMPTY_REGISTRATION })
  const [walkInRegistrationError, setWalkInRegistrationError] = useState('')
  const [walkInRegistrationDetails, setWalkInRegistrationDetails] = useState({})
  const [walkInRegistrationSuccess, setWalkInRegistrationSuccess] = useState('')
  const [walkInRegistrationLoading, setWalkInRegistrationLoading] = useState(false)
  const walkInRequestKey = useRef(null)

  function updateRegistration(event) {
    setWalkInRegistration((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }))
  }

  function clearPatientSelection() {
    walkInRequestKey.current = null
    setWalkInPatientId('')
  }

  function chooseWalkInPatient(value) {
    walkInRequestKey.current = null
    setWalkInPatientId(value)
    setWalkInError('')
    setWalkInSuccess('')
  }

  function chooseWalkInSlot(slotId) {
    walkInRequestKey.current = null
    setWalkInSlotId(slotId)
    setWalkInError('')
    setWalkInSuccess('')
  }

  async function handleWalkInRegistration(event) {
    event.preventDefault()
    setWalkInRegistrationError('')
    setWalkInRegistrationDetails({})
    setWalkInRegistrationSuccess('')
    setWalkInRegistrationLoading(true)
    try {
      const patient = await createPatient(walkInRegistration)
      setWalkInRegistration({ ...EMPTY_REGISTRATION })
      setWalkInPatientId(String(patient.patientId))
      patientsState.setPatients((current) => (
        current.some((item) => item.patientId === patient.patientId)
          ? current
          : [patient, ...current]
      ))
      patientsState.setSearch(patient.email)
      patientsState.applySearch(patient.email)
      setWalkInRegistrationSuccess(`${patient.name} is ready for walk-in check-in.`)
      setWalkInError('')
    } catch (error) {
      const apiError = error.response?.data?.error
      setWalkInRegistrationError(apiError?.message || 'Unable to create patient.')
      setWalkInRegistrationDetails(apiError?.details || {})
    } finally {
      setWalkInRegistrationLoading(false)
    }
  }

  async function handleWalkIn(event) {
    event.preventDefault()
    setWalkInError('')
    setWalkInSuccess('')
    if (!walkInPatientId || !walkInSlotId) {
      setWalkInError('Select a patient and a same-day available slot.')
      return
    }

    setWalkInLoading(true)
    try {
      if (!walkInRequestKey.current) walkInRequestKey.current = makeIdempotencyKey()
      const result = await createWalkIn(
        {
          patient_id: Number(walkInPatientId),
          slot_id: Number(walkInSlotId),
        },
        walkInRequestKey.current,
      )
      walkInRequestKey.current = null
      setWalkInSlotId('')
      setWalkInSuccess(
        result.replayed
          ? `Previous walk-in confirmed. Queue token: ${result.queue.tokenNumber}.`
          : `Walk-in created. Queue token: ${result.queue.tokenNumber}.`,
      )
      onWalkInCreated()
    } catch (error) {
      const message = requestErrorMessage(error)
      setWalkInError(message)
      if (error.response?.status === 409) {
        walkInRequestKey.current = null
        setWalkInSlotId('')
      }
    } finally {
      setWalkInLoading(false)
    }
  }

  return {
    walkInPatientId,
    walkInSlotId,
    walkInLoading,
    walkInError,
    walkInSuccess,
    walkInRegistration,
    walkInRegistrationError,
    walkInRegistrationDetails,
    walkInRegistrationSuccess,
    walkInRegistrationLoading,
    updateRegistration,
    clearPatientSelection,
    chooseWalkInPatient,
    chooseWalkInSlot,
    handleWalkInRegistration,
    handleWalkIn,
  }
}
