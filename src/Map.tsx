import { useEffect, useRef, useState } from 'react'
import { LngLat, Map } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import areas from './areas.json'
import {
  Crosshair,
  Minus,
  Plus,
  Flag,
  Church,
  Tent,
  House,
  MapPin,
  Anchor,
  Hospital,
  Shield,
  Star,
  Trees,
  Castle,
  Skull,
  HelpCircle,
  Binoculars,
  Landmark,
  TrainFront,
  Waves,
  Warehouse,
  EyeOff,
} from 'lucide-react'
import { center, distance, type Item, type Point, type Settings, type World } from './model'

export const icons = {
  pin: MapPin,
  flag: Flag,
  church: Church,
  camp: Tent,
  house: House,
  anchor: Anchor,
  med: Hospital,
  shield: Shield,
  star: Star,
  forest: Trees,
  fort: Castle,
  danger: Skull,
  unknown: HelpCircle,
  watch: Binoculars,
  city: Landmark,
  rail: TrainFront,
  river: Waves,
  store: Warehouse,
}
export function Sign({ name }: { name: string }) {
  const I = icons[name as keyof typeof icons] || MapPin
  return name.startsWith('/api/image/') ? <img width={22} height={22} src={name} /> : <I size={19} />
}
export function Btn({
  name,
  action,
  children,
  active = false,
  disabled = false,
}: {
  name: string
  action: () => void
  children: React.ReactNode
  active?: boolean
  disabled?: boolean
}) {
  return (
    <button
      title={name}
      aria-label={name}
      onClick={action}
      disabled={disabled}
      className={active ? 'active' : ''}
    >
      {children}
    </button>
  )
}
export function go(m: Map | undefined, p = center) {
  m?.easeTo({ center: p, zoom: p === center ? 15.25 : 16.55, bearing: 0 })
}
type Props = {
  area: keyof typeof areas
  world: World
  items: Item[]
  settings: Settings
  choose: (i: Item) => void
  tap: (p: Point) => void
  mode: string
  line: Point[]
  selected?: Item
  ready: (m: Map) => void
  children?: React.ReactNode
  trace?: (points: Point[]) => void
  ping?: Point
  move: (p: Point, i: Item) => void
}
export function Atlas(props: Props) {
  const site = areas[props.area]
  const base = useRef<HTMLDivElement>(null)
  const [map, setMap] = useState<Map>()
  const [frame, setFrame] = useState(0)
  const current = useRef(props)
  current.current = props
  useEffect(() => {
    const saved = JSON.parse(localStorage.camera || 'null')
    const m = new Map({
      container: base.current!,
      center: site.center as Point,
      zoom: 15.25,
      ...saved,
      maxBounds: site.bounds as [Point, Point],
      maxZoom: 18.72,
      minZoom: 14,
      maxPitch: 0,
      attributionControl: false,
      style: {
        version: 8,
        sources: {
          land: {
            type: 'raster',
            tiles: [location.origin + '/landscape/' + props.area + '/{z}/{x}/{y}.webp'],
            tileSize: 512,
            minzoom: 14,
            maxzoom: 18,
          },
          fine: {
            type: 'raster',
            tiles: [location.origin + '/landscape/' + props.area + '/{z}/{x}/{y}.webp'],
            tileSize: 512,
            minzoom: 19,
            maxzoom: 19,
            bounds: site.fine as [number, number, number, number],
          },
          height: {
            type: 'raster-dem',
            encoding: 'mapbox',
            tiles: [location.origin + '/landscape/' + props.area + '/{z}/{x}/{y}.png'],
            tileSize: 256,
            minzoom: 15,
            maxzoom: 15,
          },
        },
        layers: [
          { id: 'terrain', type: 'raster', source: 'land', paint: { 'raster-fade-duration': 160 } },
          {
            id: 'fine',
            type: 'raster',
            source: 'fine',
            minzoom: 18.5,
            paint: { 'raster-fade-duration': 180 },
          },
          {
            id: 'ridges',
            type: 'hillshade',
            source: 'height',
            paint: { 'hillshade-illumination-anchor': 'map', 'hillshade-exaggeration': 0.15 },
          },
        ],
      },
    })
    m.on('move', () => setFrame((i) => i + 1))
    m.on('moveend', () => {
      const inside = m.getCenter().distanceTo(LngLat.convert(site.detail as Point)) < 125
      const limit = inside ? 18.72 : 17.85
      if (m.getMaxZoom() !== limit) m.setMaxZoom(limit)
      localStorage.camera = JSON.stringify({
        center: m.getCenter(),
        zoom: m.getZoom(),
        bearing: m.getBearing(),
      })
    })
    m.on('click', (e) => current.current.tap(e.lngLat.toArray() as Point))
    setMap(m)
    current.current.ready(m)
    return () => {
      m.remove()
    }
  }, [])
  const { items, settings, mode, line, selected, choose, world } = props
  const res = 47700 / 2 ** (map?.getZoom() || 15)
  const pixel = (p: Point) => (map ? [map.project(p).x, map.project(p).y] : [-500, -500])
  const pos = (p: Point) => {
    const [left, top] = pixel(p)
    return { left, top }
  }
  const coords = map?.getCenter().toArray() || center
  const step = [10, 20, 50, 100, 200, 500].filter((d) => d / res < 110).pop() || 10
  const rotation = -(map?.getBearing() || 0)
  const [trace, setTrace] = useState<Point[]>([])
  const fog = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = fog.current
    if (!c || !map) return
    c.width = innerWidth
    c.height = innerHeight
    const ctx = c.getContext('2d')!
    const stale = world.fogMode === 'stale'
    const texture = document.createElement('canvas')
    texture.width = texture.height = 256
    const ink = texture.getContext('2d')!,
      data = ink.createImageData(256, 256)
    for (let i = 0; i < data.data.length; i += 4) {
      const x = (((i / 4) % 256) * Math.PI) / 128,
        y = (Math.floor(i / 1024) * Math.PI) / 128
      const m =
        Math.sin(x + Math.sin(2 * y)) * 18 +
        Math.cos(2 * y + Math.cos(x * 3)) * 14 +
        Math.cos(5 * x - 4 * y) * 7
      data.data.set([134 + m, 144 + m, 146 + m, stale ? 94 + m * 0.45 : 226 + m * 0.49], i)
    }
    ink.putImageData(data, 0, 0)
    const pattern = ctx.createPattern(texture, 'repeat')!
    const pt = map.project(site.center as Point)
    pattern.setTransform(new DOMMatrix().translate(pt.x, pt.y).rotate(rotation).scale(1.7))
    ctx.fillStyle = pattern
    if (world.shade) ctx.fillRect(0, 0, c.width, c.height)
    for (const s of world.strokes) {
      ctx.globalCompositeOperation = s.hide ? 'source-over' : 'destination-out'
      ctx.lineWidth = (s.radius * 2) / res
      ctx.lineJoin = ctx.lineCap = 'round'
      ctx.strokeStyle = s.hide ? pattern : 'black'
      ctx.fillStyle = ctx.strokeStyle
      ctx.beginPath()
      s.points.forEach((p, i) => {
        const [x, y] = pixel(p)
        ctx.lineTo(x, y)
        if (!i) ctx.lineTo(x + 0.1, y)
      })
      if (s.closed) ctx.fill()
      else ctx.stroke()
    }
  }, [world, frame, map])
  const visible = items.filter((i) => !settings.hidden.includes(i.layer))
  const point = (e: React.PointerEvent) => map!.unproject([e.clientX, e.clientY]).toArray() as Point
  const occupied: number[][] = []
  return (
    <>
      <div id="base" ref={base} className={mode ? 'drawing' : ''} />
      {props.children}
      <svg className="overlay">
        {visible.map((i) => {
          const [cx, cy] = pixel(i.points[0])
          const attr = {
            stroke: i.color,
            strokeWidth: 3,
            opacity: i.opacity,
            fill: i.kind === 'line' ? 'none' : i.color,
            fillOpacity: 0.27,
            onClick: () => !mode && choose(i),
            style: { pointerEvents: mode ? 'none' : 'visiblePainted', cursor: 'pointer' } as const,
          }
          return i.kind === 'circle' ? (
            <circle key={i.id} cx={cx} cy={cy} r={i.radius / res} {...attr} />
          ) : i.kind === 'image' ? (
            <image
              key={i.id}
              {...attr}
              x={cx - i.radius / res}
              y={cy - i.radius / res}
              width={(i.radius * 2) / res}
              height={(i.radius * 2) / res}
              transform={'rotate(' + ((i.angle || 0) + rotation) + ' ' + cx + ' ' + cy + ')'}
              href={i.variants?.[i.condition || ''] || i.images?.[0]}
            />
          ) : i.kind !== 'point' ? (
            <polyline
              key={i.id}
              points={[...i.points, ...(i.kind === 'polygon' ? [i.points[0]] : [])].map(pixel).join(' ')}
              {...attr}
            />
          ) : null
        })}
        <polyline
          points={[...line, ...trace].map(pixel).join(' ')}
          fill="none"
          stroke="#ffe2a6"
          strokeDasharray="7 4"
          strokeWidth="3"
        />
        {line.map((p, i) => (
          <circle
            key={i}
            cx={pixel(p)[0]}
            cy={pixel(p)[1]}
            r="5"
            stroke="#702717"
            strokeWidth="2"
            fill="#fff3cf"
          />
        ))}
      </svg>
      {world.fog && (
        <>
          <svg width="0" height="0">
            <filter id="feather" x="-20%" y="-20%" width="140%" height="140%">
              <feTurbulence
                type="fractalNoise"
                baseFrequency=".017"
                numOctaves="3"
                seed="1944"
                result="cloud"
              />
              <feDisplacementMap
                in="SourceGraphic"
                in2="cloud"
                scale="76"
                xChannelSelector="R"
                yChannelSelector="G"
              />
            </filter>
          </svg>
          <canvas
            ref={fog}
            className={
              'overlay fog ' +
              (world.fogMode === 'stale' ? 'stale' : '') +
              (settings.animate ? ' drift' : '')
            }
            style={{ filter: settings.quality !== 'Низкое' ? 'url(#feather) blur(9px)' : 'blur(13px)' }}
          />
        </>
      )}
      <div className={'overlay names ' + (mode ? 'pass' : '')} style={{ fontSize: settings.text + '%' }}>
        {visible.map((i) => {
          const [x, y] = pixel(i.points[0])
          if (x < -15 || y < -80 || x > innerWidth + 15 || y > innerHeight + 80) return null
          if (i.kind === 'image' && selected?.id !== i.id) return null
          const zoom = map?.getZoom() || 15
          if (i.category === 'Военный объект' && i.kind === 'point' && zoom > 17.15) return null
          const geographic =
            ['Хутор', 'Деревня', 'Город', 'Лес', 'Река', 'Водоём'].includes(i.category) && !i.owner
          if (
            geographic &&
            (settings.hidden.includes('Подписи') ||
              zoom > 17.55 ||
              (i.category === 'Лес' && zoom < 15.15) ||
              occupied.some(([u, v]) => Math.abs(u - x) < 159 && Math.abs(v - y) < 56))
          )
            return null
          const show =
            x > 15 &&
            y > 10 &&
            y < innerHeight - 90 &&
            !settings.hidden.includes('Подписи') &&
            !occupied.some(([u, v]) => Math.abs(u - x) < 145 && Math.abs(v - y) < 68)
          occupied.push([x, y])
          return (
            <button
              key={i.id}
              className={
                'symbol ' +
                (geographic ? 'geo ' + i.category : i.owner ? 'personal' : i.side || '') +
                ' ' +
                (selected?.id === i.id ? ' selected' : '')
              }
              style={{
                left: x,
                top: y,
                transform: geographic
                  ? 'translate(-50%,-50%) rotate(' +
                    (rotation + (i.category === 'Река' ? -78 : 0)) +
                    'deg)'
                  : undefined,
              }}
              onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
              onPointerUp={(e) => {
                if (Math.hypot(e.clientX - x, e.clientY - y) > 48) props.move(point(e), i)
                else choose(i)
              }}
              onClick={(e) => {
                if (!e.detail) choose(i)
              }}
              title={i.name}
            >
              {geographic ? (
                i.name
              ) : (
                <>
                  <span style={{ background: i.color, opacity: i.opacity }}>
                    {i.visibility === 'hidden' ? <EyeOff size={17} /> : <Sign name={i.icon} />}
                  </span>
                  {show && <small>{i.name}</small>}
                </>
              )}
            </button>
          )
        })}
      </div>
      {props.ping && <b className="ping" style={pos(props.ping)} />}
      {props.trace && (
        <div
          className="overlay brush"
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture(e.pointerId)
            setTrace([point(e)])
          }}
          onPointerMove={(e) => {
            if (e.currentTarget.hasPointerCapture(e.pointerId))
              setTrace((t) => [...t, point(e)].slice(0, 1000))
          }}
          onPointerUp={() => {
            if (trace.length) props.trace!(trace)
            setTrace([])
          }}
        />
      )}
      <div className="nav">
        <button
          title="На север"
          aria-label="На север"
          className="compass"
          onClick={() => map?.resetNorth()}
        >
          <span style={{ transform: 'rotate(' + rotation + 'deg)' }}>
            <b>С</b>
            <i />
            <i />
          </span>
        </button>
        <div className="glass vertical">
          <Btn name="Приблизить" action={() => map?.zoomIn()}>
            <Plus />
          </Btn>
          <Btn name="Отдалить" action={() => map?.zoomOut()}>
            <Minus />
          </Btn>
        </div>
        <div className="glass">
          <Btn
            name="К Сероцку"
            action={() => map?.easeTo({ center: site.center as Point, zoom: 15.25, bearing: 0 })}
          >
            <Crosshair />
          </Btn>
        </div>
      </div>
      <div className="scale">
        <div style={{ width: step / res }}>{distance(step)}</div>
        <span>
          {coords[1].toFixed(4)}° N &nbsp; {coords[0].toFixed(4)}° E
        </span>
      </div>
    </>
  )
}
