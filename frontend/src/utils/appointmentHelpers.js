export function requestErrorMessage(error) {
  return error.response?.data?.error?.message || error.message || 'Appointment request failed.'
}

export function makeIdempotencyKey() {
  if (typeof crypto === 'undefined' || typeof crypto.randomUUID !== 'function') {
    throw new Error('Secure booking retries are not supported by this browser.')
  }
  return crypto.randomUUID()
}
