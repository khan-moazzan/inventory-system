import { Cable, Cpu, RefreshCw } from 'lucide-react'
import type { Item, Shelf } from './api'

type Props = {
  shelf: Shelf
  start: number
  stop: number
  editing?: number
  conflict: boolean
  busy: boolean
  status: string
  check: () => void
  select: (item: Item) => void
  move: (inches: number) => void
}

export function Strip({ shelf, start, stop, editing, conflict, busy, status, check, select, move }: Props) {
  const { pixelCount, pixelsPerInch, items } = shelf
  const total = pixelCount / pixelsPerInch
  const percent = (value: number) => value * 100 / pixelCount + '%'
  const position = (start: number, stop: number) => ({
    left: percent(start), width: percent(stop - start),
  })

  return <section className="strip">
    <div className="row">
      <h2><Cable size={20} /> LED strip</h2>
      <button className="status" onClick={check} disabled={busy} title="Check controller connection">
        <Cpu size={16} />{status}<RefreshCw size={14} />
      </button>
    </div>
    <div className="ruler">
      {[0, 25, 50, 75, 100, 125, 150, 175].map(tick =>
        <span key={tick} style={{ left: percent(tick * pixelsPerInch) }}>{tick}″</span>
      )}
      <span>{total.toFixed(2)}″</span>
    </div>
    <div className="track">
      <button className="rail" disabled={busy} aria-label="Set start position on strip"
        onClick={event => {
          const bounds = event.currentTarget.getBoundingClientRect()
          const fraction = (event.clientX - bounds.left) / bounds.width
          move(event.detail ? Math.max(0, Math.floor(total * fraction * 4) / 4) : 0)
        }} />
      {items.filter(item => item.id !== editing).map(item =>
        <button key={item.id} disabled={busy} title={item.name} aria-label={'Edit ' + item.name}
          className="assigned" style={position(item.start, item.stop)} onClick={() => select(item)} />
      )}
      {start >= 0 && stop <= pixelCount && start < stop &&
        <div className={'selection' + (conflict ? ' conflict' : '') + (busy ? ' active' : '')}
          style={position(start, stop)} />}
    </div>
    <div className="row legend">
      <span><i />Selection</span><span><i />Saved</span>
      <span>{pixelCount} LEDs · {pixelsPerInch} per inch</span>
    </div>
  </section>
}
