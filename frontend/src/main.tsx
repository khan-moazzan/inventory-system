import { useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowRight, Box, Check, ChevronRight, Layers, Lightbulb, LogOut, Plus, Trash2 } from 'lucide-react'
import { ownerApi, type Shelf, type Item } from './api'
import { Strip } from './Strip'
import './style.css'

function Brand() {
  return <div className="brand"><Layers size={24} strokeWidth={2.4} />LED Shelf</div>
}

function App() {
  const [shelf, setShelf] = useState<Shelf>()
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const request = ownerApi(password)

  async function signIn(event: FormEvent) {
    event.preventDefault()
    try {
      setShelf(await request('shelf'))
      setError('')
    } catch (error) {
      setError((error as Error).message)
    }
  }

  if (!shelf) return <main className="login">
    <form onSubmit={signIn}>
      <Brand />
      <h1>Owner sign in</h1>
      <p>Manage item locations and test the LED strip.</p>
      <label>Password
        <input type="password" required autoComplete="current-password" value={password}
          onChange={event => setPassword(event.target.value)} />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="primary">Sign in <ArrowRight size={17} /></button>
    </form>
  </main>

  return <>
    <header><div className="container row">
      <Brand />
      <button onClick={() => { setShelf(undefined); setPassword('') }}><LogOut size={16} /> Sign out</button>
    </div></header>
    <Editor shelf={shelf} request={request} update={setShelf} />
  </>
}

type Props = { shelf: Shelf, request: ReturnType<typeof ownerApi>, update: (shelf: Shelf) => void }

function nextSpace({ items, pixelCount, pixelsPerInch }: Shelf) {
  const last = items.at(-1)
  const end = last ? last.startInches + last.lengthInches : 0
  const total = Math.floor(pixelCount / pixelsPerInch * 1000) / 1000
  const start = last?.stop === pixelCount ? 0 : Number(end.toFixed(3))
  return { start, length: Math.min(12, Number((total - start).toFixed(3))) }
}

function Editor({ shelf, request, update }: Props) {
  const { items, pixelCount, pixelsPerInch, simulated, previewSeconds } = shelf
  const [editing, setEditing] = useState<number>()
  const [name, setName] = useState('')
  const [offset, setOffset] = useState(() => String(nextSpace(shelf).start))
  const [length, setLength] = useState(() => String(nextSpace(shelf).length))
  const [busy, setBusy] = useState(false)
  const [previewing, setPreviewing] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [status, setStatus] = useState('Checking…')

  const startInches = Number(offset)
  const lengthInches = Number(length)
  const endInches = Number((startInches + lengthInches).toFixed(3))
  const start = Math.round(startInches * pixelsPerInch)
  const stop = Math.round(endInches * pixelsPerInch)
  const overlap = items.find(item => {
    if (item.id === editing) return false
    const end = Number((item.startInches + item.lengthInches).toFixed(3))
    return (start < item.stop && stop > item.start) || (startInches < end && endInches > item.startInches)
  })
  function validate() {
    if (!offset || startInches < 0 || !(lengthInches > 0)) return 'Enter a start of zero or more and a positive length.'
    if ([startInches, lengthInches].some(n => n !== Number(n.toFixed(3)))) return 'Use up to three decimal places.'
    if (endInches * pixelsPerInch > pixelCount) return 'This item extends past the strip.'
    if (start === stop) return 'Increase the length to cover at least one LED.'
    if (overlap) return 'This location overlaps ' + overlap.name + '.'
    return ''
  }
  const problem = validate()

  function clearFeedback() {
    setMessage('')
    setError('')
  }

  function select(item?: Item, current = shelf) {
    clearFeedback()
    const space = nextSpace(current)
    setEditing(item?.id)
    setName(item?.name ?? '')
    setOffset(String(item?.startInches ?? space.start))
    setLength(String(item?.lengthInches ?? space.length))
  }

  async function check() {
    setStatus('Checking…')
    setError('')
    try {
      await request('controller')
      setStatus(simulated ? 'Simulation' : 'WLED connected')
    } catch (error) {
      setStatus('Check WLED')
      setError((error as Error).message)
    }
  }

  useEffect(() => { check() }, [])

  async function submit(action: 'save' | 'delete' | 'preview') {
    if (action === 'delete' && !confirm('Remove this saved location?')) return
    clearFeedback()
    setBusy(true)
    try {
      if (action === 'preview') {
        setPreviewing(true)
        await request('preview' + (editing ? '?itemId=' + editing : ''), 'POST', { startInches, lengthInches })
        setMessage(simulated ? 'Simulation complete. No physical LEDs changed.' : 'WLED preview finished.')
        return
      }

      const path = editing ? 'items/' + editing : 'items'
      if (action === 'delete') {
        await request(path, 'DELETE')
        const current = await request('shelf')
        update(current)
        select(undefined, current)
        setMessage('Location removed.')
      } else {
        const saved: Item = await request(path, editing ? 'PUT' : 'POST', { name, startInches, lengthInches })
        select(saved)
        update(await request('shelf'))
        setMessage(saved.name + ' saved.')
      }
    } catch (error) {
      setError((error as Error).message)
      if (action === 'preview' && !simulated) setStatus('Check WLED')
    } finally {
      setBusy(false)
      setPreviewing(false)
    }
  }

  return <main className="container">
    <h1>Shelf layout</h1>
    <p>Measure from the left end of the strip, or click the strip to set a start position.</p>
    <Strip shelf={shelf} start={start} stop={stop} editing={editing} conflict={!!problem}
      busy={previewing} status={status} check={check} select={select}
      move={inches => { clearFeedback(); setOffset(String(inches)) }} />

    <div className="columns">
      <form onSubmit={event => { event.preventDefault(); submit('save') }} onChange={clearFeedback}>
        <div className="row">
          <h2>{editing ? 'Edit location' : 'New location'}</h2>
          {editing && <button type="button" disabled={busy} onClick={() => select()}><Plus size={16} />New item</button>}
        </div>
        <fieldset disabled={busy}>
          <label>Item name
            <input placeholder="e.g. Bagels" required maxLength={80} value={name}
              onChange={event => setName(event.target.value)} />
          </label>
          <div className="measurements">
            <label>Start from left
              <span><input type="number" min="0" step="0.001" required value={offset}
                onChange={event => setOffset(event.target.value)} />in</span>
            </label>
            <label>Length
              <span><input type="number" min="0.001" step="0.001" required value={length}
                onChange={event => setLength(event.target.value)} />in</span>
            </label>
          </div>
          <div className="result" aria-live="polite">
            {problem ? <span className="error">{problem}</span> : <>
              <strong>{stop - start} {stop - start === 1 ? 'LED' : 'LEDs'}</strong>
              <span>Pixels {start}–{stop - 1}</span><span>Ends at {endInches}″</span>
            </>}
          </div>
          <div className="actions">
            <button type="button" className="secondary" disabled={!!problem} onClick={() => submit('preview')}>
              <Lightbulb size={17} />{previewing ? 'Previewing…' : (simulated ? 'Simulate' : 'Preview') + ' · ' + previewSeconds + 's'}
            </button>
            <button className="primary" disabled={!!problem || !name.trim()}>
              <Check size={17} />{editing ? 'Save changes' : 'Save location'}
            </button>
          </div>
          {editing && <button type="button" className="remove" onClick={() => submit('delete')}>
            <Trash2 size={15} />Delete location
          </button>}
        </fieldset>
        {error && <p className="error" role="alert">{error}</p>}
        {message && <p className="success" role="status">{message}</p>}
      </form>

      <section className="saved">
        <div className="row"><h2>Saved locations</h2><span className="count">{items.length}</span></div>
        {!items.length && <div className="empty">
          <Box size={34} strokeWidth={1.5} />
          <strong>No locations yet</strong>
          <p>Save an item to see it on the shelf.</p>
        </div>}
        {items.map(item => <button key={item.id} className="item" disabled={busy}
          aria-pressed={item.id === editing} onClick={() => select(item)}>
          <span><strong>{item.name}</strong>{item.startInches}″ from left · {item.lengthInches}″ long</span>
          <span>{item.stop - item.start} LEDs</span><ChevronRight size={17} />
        </button>)}
      </section>
    </div>
  </main>
}

createRoot(document.getElementById('root')!).render(<App />)
