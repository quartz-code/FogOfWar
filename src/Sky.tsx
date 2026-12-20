import { useEffect, useRef } from 'react'
import areas from './areas.json'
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
  area,
  map,
  w,
  settings,
  light,
}: {
  area: keyof typeof areas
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
    const layer = document.createElement('canvas'),
      ctx = layer.getContext('2d')!
    const relief = document.createElement('canvas'),
      wet = document.createElement('canvas')
    const masks = new Image()
    masks.onload = () => {
      for (const field of [relief, wet]) {
        field.width = field.height = masks.width
        const m = field.getContext('2d')!
        m.drawImage(masks, 0, 0)
        const image = m.getImageData(0, 0, field.width, field.height),
          d = image.data
        for (let i = 0; i < d.length; i += 4) {
          const valley = d[i],
            road = d[i + 1],
            water = d[i + 2]
          d[i + 3] = field === wet ? road * 0.86 + water * 0.38 : valley * 0.72 + water * 0.25
          d[i] = field === wet ? 39 : 223
          d[i + 1] = field === wet ? 32 : 230
          d[i + 2] = field === wet ? 26 : 226
        }
        m.putImageData(image, 0, 0)
      }
      draw(0)
    }
    masks.src = '/landscape/' + area + '/mask.png'
    function paint(
      p: CanvasRenderingContext2D,
      local: Weather,
      t: number,
      width: number,
      height: number,
    ) {
      p.clearRect(0, 0, width, height)
      const factor =
        settings.animate && local.transition
          ? Math.min(1, Math.max(0, (t - start) / (1000 * local.transition)))
          : 1
      const current = { ...local }
      for (const k of ['rain', 'wind', 'direction', 'cloud', 'mist'] as const)
        current[k] = from[k] + (local[k] - from[k]) * factor
      if (local === weather) previous.current = current
      const { rain, wind, direction, mist, cloud, kind } = current
      const a = (direction * Math.PI) / 180
      const vel = (wind * t) / 900
      const origin = map!.project(areas[area].center as [number, number])
      const scale = width / innerWidth
      if (masks.complete && masks.naturalWidth) {
        p.save()
        p.translate(origin.x * scale, origin.y * scale)
        p.rotate((-map!.getBearing() * Math.PI) / 180)
        const size = (1100 * scale * 2 ** map!.getZoom()) / 47700
        if (rain) {
          p.globalAlpha = fx * rain * 0.006
          p.drawImage(wet, -size / 2, -size / 2, size, size)
        }
        if (mist) {
          p.globalAlpha = fx * mist * 0.005
          p.drawImage(relief, -size / 2, -size / 2, size, size)
        }
        p.restore()
      }
      p.globalAlpha = fx * Math.min(0.31, rain * 0.002 + cloud * 0.0004)
      p.fillStyle = '#182328'
      p.fillRect(0, 0, width, height)
      p.globalAlpha = fx * Math.min(0.27, 100 / (Math.max(1, local.sight) + 350))
      p.fillStyle = '#dddeda'
      p.fillRect(0, 0, width, height)
      for (let j = 0; j < 3; j++) {
        p.globalAlpha = Math.min(0.92, fx * (j ? mist * 0.0065 : cloud * 0.003))
        p.filter = j ? 'none' : 'brightness(20%)'
        const size = width * (1.9 - j * 0.42)
        const dx = origin.x * scale + Math.cos(a) * vel * (j + 1),
          dy = origin.y * scale + Math.sin(a) * vel * (j + 1)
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
          p.globalAlpha = fx * speed * (snow ? 0.76 : 0.2)
          p.lineWidth = snow ? speed * 3 : 1
          p.beginPath()
          p.moveTo(x, y)
          p.lineTo(x + dx * 18, y + (snow ? 2 : speed * 8))
          p.stroke()
        }
        if (kind === 'Гроза' && t % 9200 < 140) {
          p.globalAlpha = 0.16
          p.fillStyle = 'white'
          p.fillRect(0, 0, width, height)
        }
      }
    }
    function draw(t: number) {
      if (t && settings.animate && fx) token = requestAnimationFrame(draw)
      if (t && t - last < (low ? 66 : 34)) return
      last = t
      const width = Math.round(innerWidth * (low ? 0.48 : 0.76)),
        height = Math.round(innerHeight * (low ? 0.48 : 0.76))
      if (c.width !== width || c.height !== height) {
        c.width = layer.width = width
        c.height = layer.height = height
      }
      if (!fx) {
        p.clearRect(0, 0, width, height)
        return
      }
      paint(p, weather, t, width, height)
      for (const z of w.zones) {
        const at = map!.project(z.point),
          scale = width / innerWidth
        const x = at.x * scale,
          y = at.y * scale,
          r = ((z.radius * 2 ** map!.getZoom()) / 47700) * scale
        if (x + r < 0 || y + r < 0 || x - r > width || y - r > height) continue
        paint(ctx, z.weather, t, width, height)
        const g = p.createRadialGradient(x, y, 0.58 * r, x, y, r)
        g.addColorStop(0, 'black')
        g.addColorStop(1, 'transparent')
        for (const target of [p, ctx]) {
          target.save()
          target.globalAlpha = 1
          target.globalCompositeOperation = target === p ? 'destination-out' : 'destination-in'
          target.fillStyle = g
          target.fillRect(0, 0, width, height)
          target.restore()
        }
        p.save()
        p.globalAlpha = 1
        p.drawImage(layer, 0, 0)
        p.restore()
      }
    }
    const redraw = () => draw(0)
    draw(0)
    if (settings.animate && fx) token = requestAnimationFrame(draw)
    else map.on('move', redraw)
    return () => {
      masks.onload = null
      map.off('move', redraw)
      cancelAnimationFrame(token)
    }
  }, [map, area, weather, w.zones, settings])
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
      for (const layer of ['terrain', 'fine']) {
        map.setPaintProperty(
          layer,
          'raster-saturation',
          -0.45 * night - ((0.16 * weather.rain) / 100) * fx,
        )
        map.setPaintProperty(
          layer,
          'raster-contrast',
          -0.14 * night + (0.06 - weather.rain * 0.0015) * fx,
        )
        map.setPaintProperty(
          layer,
          'raster-brightness-max',
          1 - night * 0.62 - dusk * 0.16 - weather.rain * 0.0016 * fx,
        )
      }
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
