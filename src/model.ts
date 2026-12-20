export type Point = [number, number]
export const sides: Record<string, string> = {
  Soviet: 'Советская',
  German: 'Немецкая',
  Civilian: 'Гражданские',
  Neutral: 'Нейтральная',
  Unknown: 'Неизвестно',
}
export const levels: Record<string, string> = {
  unknown: 'Неизвестно',
  suspected: 'Предположительно',
  confirmed: 'Подтверждено',
  outdated: 'Устарело',
}
export type Item = {
  side?: string
  knowledge?: Record<string, string>
  intel?: string
  intelAt?: string
  source?: string
  condition?: string
  variants?: Record<string, string>

  id: string
  name: string
  alt?: string
  category: string
  icon: string
  kind: string
  points: Point[]
  radius: number
  color: string
  opacity: number
  layer: string
  visibility: string
  status?: string
  summary?: string
  description?: string
  images?: string[]
  fields?: Record<string, string>
  notes?: string
  angle?: number
  audience?: string[]
  owner?: string
}
export type Weather = {
  transition: number
  kind: string
  temp: number
  cloud: number
  rain: number
  humidity: number
  wind: number
  direction: number
  sight: number
  mist: number
}
export type World = {
  title: string
  objects: Item[]
  layers: string[]
  fogMode?: string
  fog: boolean
  shade: boolean
  strokes: { points: Point[]; radius: number; closed: boolean; hide: boolean; audience?: string[] }[]
  allowMarks: boolean
  weather: Weather
  zones: { point: Point; radius: number; weather: Weather }[]
  presets: Record<string, Weather>
  clock: { date: string; rate: number; anchor: number; offset: number }
  notify: boolean
}
export type State = {
  sides: Record<string, string>
  side: string
  me: string
  master: boolean
  world: World
  marks: Item[]
  rev: number
  now: number
  sun: { rise: string; set: string; angle: number; azimuth: number; phase: string }
  assets: string[]
  users: Record<string, string>
  pending: boolean
  history: [string, string, number, string][]
}
export const center: Point = [21.068, 52.498]
export const metres = (a: Point, b: Point) => Math.hypot((a[0] - b[0]) * 67900, (a[1] - b[1]) * 111250)
export const fresh = (p: Point): Item => ({
  id: crypto.randomUUID(),
  name: '',
  category: 'Ориентир',
  points: [p],
  kind: 'point',
  icon: 'pin',
  color: '#473d34',
  opacity: 1,
  layer: 'Объекты',
  visibility: 'public',
  radius: 30,
})
export const labels = ['Подписи', 'Отметки']
export const defaults = { fx: 80, animate: true, quality: 'Авто', text: 100, hidden: [] as string[] }
export type Settings = typeof defaults
export const length = (ps: Point[]) => ps.reduce((s, p, i) => (i ? s + metres(p, ps[i - 1]) : 0), 0)
export const distance = (n: number) =>
  n >= 1000
    ? (n / 1000).toLocaleString('ru', { maximumFractionDigits: 2 }) + ' км'
    : Math.round(n) + ' м'
export async function api(path: string, body?: unknown) {
  const response = await fetch(
    '/api/' + path,
    body === undefined
      ? {}
      : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) },
  )
  if (!response.ok) {
    const e = await response.json().catch(() => ({}))
    throw Error(typeof e.detail === 'string' ? e.detail : 'Проверьте данные и соединение')
  }
  return response.json()
}
