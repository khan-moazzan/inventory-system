export type Item = {
  id: number
  name: string
  startInches: number
  lengthInches: number
  start: number
  stop: number
}

export type Shelf = {
  items: Item[]
  pixelCount: number
  pixelsPerInch: number
  previewSeconds: number
  simulated: boolean
}

export function ownerApi(password: string) {
  return async function request(path: string, method = 'GET', body?: object) {
    const response = await fetch('/api/' + path, {
      method,
      headers: {
        Authorization: 'Bearer ' + encodeURIComponent(password),
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
      cache: 'no-store',
    })
    if (response.status === 204) return
    const data = await response.json()
    if (!response.ok) {
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Check the name and measurements.')
    }
    return data
  }
}
