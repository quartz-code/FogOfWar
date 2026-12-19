import { useEffect, useRef } from 'react'
import SunCalc from 'suncalc'
import { center, metres, type Settings, type Weather, type World } from './model'
import type { Map } from 'maplibre-gl'
export const kinds = [
  'Ясно',
  'Переменная облачность',
  'Пасмурно',
  'Морось',
  'Дождь',
  'Ливень',
  'Гроза',
  'Лёгкий туман',
  'Густой туман',
  'Снег',
  'Мокрый снег',
]
export function change(w: Weather, kind: string) {
  const i = kinds.indexOf(kind)
  return {
    ...w,
    kind,
    cloud: [0, 38, 92, 95, 98, 100, 100, 65, 90, 90, 99][i],
    rain: [0, 0, 0, 18, 53, 95, 81, 0, 0, 55, 72][i],
    mist: [0, 4, 8, 18, 19, 25, 24, 46, 99, 16, 24][i],
    temp: i > 8 ? 0 : Math.max(w.temp, 6),
    sight: i === 8 ? 80 : i === 7 ? 700 : 9000,
  }
}
export const iso = (d: Date) => d.toISOString().slice(0, 19)
export function sun(c: World['clock'], now: number) {
  const offset = c.offset * 3600000
  const date = new Date(Date.parse(c.date + 'Z') + Math.max(0, now - c.anchor) * 1000 * c.rate)
  const utc = new Date(+date - offset)
  const at = (d: Date) => SunCalc.getTimes(new Date(+d - offset), center[1], center[0])
  const times = at(new Date(iso(date).slice(0, 10) + 'T12:00Z'))
  const position = SunCalc.getPosition(utc, center[1], center[0])
  const angle = (position.altitude * 180) / Math.PI
  const am = utc < times.solarNoon
  const phase =
    angle < -8
      ? 'Ночь'
      : angle < -1
        ? am
          ? 'Перед рассветом'
          : 'Сумерки'
        : angle < 5
          ? am
            ? 'Рассвет'
            : 'Закат'
          : angle < 17
            ? am
              ? 'Утро'
              : 'Вечер'
            : 'День'
  const next = (k: 'sunrise' | 'sunset') =>
    new Date(+(times[k] > utc ? times[k] : at(new Date(+date + 86400000))[k]) + offset)
  return {
    date,
    phase,
    angle,
    azimuth: 180 + (position.azimuth * 180) / Math.PI,
    rise: next('sunrise'),
    set: next('sunset'),
  }
}
const noise = () => {
  const c = document.createElement('canvas')
  c.width = c.height = 512
  const ctx = c.getContext('2d')!
  for (let n = 5; n <= 160; n *= 2) {
    const a = document.createElement('canvas')
    a.width = a.height = n
    const p = a.getContext('2d')!
    for (let x = 0; x < n; x++)
      for (let y = 0; y < n; y++) {
        p.fillStyle = 'rgba(230,235,229,' + Math.random() ** 2 + ')'
        p.fillRect(x, y, 1, 1)
      }
    ctx.globalAlpha = 0.85 * (5 / n) ** 0.4
    ctx.drawImage(a, 0, 0, 512, 512)
  }
  return c
}
export function Sky({
  map,
  w,
  settings,
  light,
}: {
  map?: Map
  w: World
  settings: Settings
  light: ReturnType<typeof sun>
}) {
  const ref = useRef<HTMLCanvasElement>(null)
  const previous = useRef(w.weather)
  const fx = settings.fx / 100
  const night = Math.min(1, Math.max(0, (8 - light.angle) / 16)) * fx
  const dusk = Math.max(0, 1 - Math.abs(light.angle - 2) / 10) * fx
  const weather = w.weather
  useEffect(() => {
    if (!map) return
    const c = ref.current!,
      p = c.getContext('2d')!,
      n = noise()
    let token = 0,
      last = 0
    const start = performance.now()
    const from = previous.current
    const low =
      settings.quality === 'Низкое' ||
      (settings.quality === 'Авто' && navigator.hardwareConcurrency <= 4)
    function draw(t: number) {
      if (settings.animate && fx) token = requestAnimationFrame(draw)
      if (t && t - last < (low ? 64 : 33)) return
      last = t
      const width = Math.round(innerWidth * (low ? 0.55 : 0.82)),
        height = Math.round(innerHeight * (low ? 0.55 : 0.82))
      if (c.width !== width || c.height !== height) {
        c.width = width
        c.height = height
      }
      p.clearRect(0, 0, width, height)
      if (!fx) return
      const local =
        w.zones.findLast(
          (z) => metres(map!.getCenter().toArray() as [number, number], z.point) < z.radius,
        )?.weather || weather
      const factor =
        settings.animate && local.transition
          ? Math.min(1, Math.max(0, (t - start) / (1000 * local.transition)))
          : 1
      const current = { ...local }
      for (const k of ['rain', 'wind', 'direction', 'cloud', 'mist'] as const)
        current[k] = from[k] + (local[k] - from[k]) * factor
      previous.current = current
      const { rain, wind, direction, mist, cloud, kind } = current
      const a = (direction * Math.PI) / 180
      const vel = (wind * t) / 900
      for (let j = 0; j < 3; j++) {
        p.globalAlpha = Math.min(0.92, fx * (j ? mist * 0.008 : cloud * 0.003))
        p.filter = j ? 'none' : 'brightness(20%)'
        const size = width * (1.9 - j * 0.42)
        const dx = Math.cos(a) * vel * (j + 1),
          dy = Math.sin(a) * vel * (j + 1)
        for (let x = (dx % size) - size; x < width; x += size)
          for (let y = (dy % size) - size; y < height; y += size) p.drawImage(n, x, y, size, size)
      }
      p.filter = 'none'
      if (rain) {
        p.strokeStyle = '#e2ecf5'
        for (let i = 1; i < (width * height * rain) / 105000; i++) {
          const snow = kind === 'Снег' || (kind === 'Мокрый снег' && i % 2 === 0)
          const speed = 0.4 + ((i * 53) % 71) / 80
          const dx = wind * 0.02 * Math.cos(a)
          const x = (width + i * 753.55 + ((dx * t * speed) % width)) % width,
            y = (i * 144.1 + t * speed * (snow ? 0.058 : 0.68)) % height
          p.globalAlpha = fx * speed * (snow ? 0.76 : 0.33)
          p.lineWidth = snow ? speed * 3 : 1
          p.beginPath()
          p.moveTo(x, y)
          p.lineTo(x + dx * 18, y + (snow ? 2 : speed * 14))
          p.stroke()
        }
        if (kind === 'Гроза' && t % 9200 < 140) {
          p.globalAlpha = 0.16
          p.fillStyle = 'white'
          p.fillRect(0, 0, width, height)
        }
      }
    }
    draw(0)
    return () => cancelAnimationFrame(token)
  }, [map, weather, w.zones, settings])
  useEffect(() => {
    if (!map) return
    const apply = () => {
      map.setPaintProperty('ridges', 'hillshade-illumination-direction', light.azimuth)
      map.setPaintProperty('ridges', 'hillshade-exaggeration', (0.25 - night * 0.17) * fx)
      map.setLayoutProperty(
        'ridges',
        'visibility',
        fx && settings.quality !== 'Низкое' ? 'visible' : 'none',
      )
      map.setPaintProperty(
        'terrain',
        'raster-saturation',
        -0.45 * night - ((0.16 * weather.rain) / 100) * fx,
      )
      map.setPaintProperty('terrain', 'raster-contrast', -0.14 * night + 0.06 * fx)
      map.setPaintProperty(
        'terrain',
        'raster-brightness-max',
        1 - night * 0.62 - dusk * 0.16 - weather.rain * 0.0016 * fx,
      )
    }
    if (map.isStyleLoaded()) apply()
    else map.once('load', apply)
  }, [map, night, dusk, weather, fx, light.azimuth, settings.quality])
  return (
    <>
      <div
        className="overlay tint"
        style={{
          transitionDuration: weather.transition + 's',
          background:
            'linear-gradient(' +
            light.azimuth +
            'deg,rgba(18,47,105,' +
            night * 0.53 +
            '),rgba(70,101,145,' +
            night * 0.37 +
            ')),linear-gradient(' +
            light.azimuth +
            'deg,rgba(134,49,26,' +
            dusk * 0.46 +
            '),rgba(255,157,49,' +
            dusk * 0.4 +
            '))',
        }}
      />
      <canvas className="overlay" ref={ref} />
    </>
  )
}
