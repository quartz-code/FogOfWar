import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import type { Map } from 'maplibre-gl'
import {
  Search,
  Menu,
  MapPin,
  Layers,
  Settings2,
  Ruler,
  MousePointer2,
  SlidersHorizontal,
  CloudSun,
  CloudRain,
  Sun,
  Moon,
  CloudFog,
  Snowflake,
  X,
  Undo2,
  Redo2,
  Check,
  ChevronRight,
  Sunrise,
  Sunset,
  Cloud,
  Clock3,
  Eye,
  ArrowLeft,
  PanelLeft,
  LocateFixed,
  Users,
  History,
  Images,
  Database,
  Pencil,
  MapPinned,
} from 'lucide-react'
import areas from './areas.json'
import { levels, sides } from './model'
type Area = keyof typeof areas
import { Atlas, Btn, go, Sign } from './Map'
import {
  api,
  defaults,
  distance,
  fresh,
  labels,
  length,
  type State,
  type World,
  type Point,
  type Item,
  type Weather,
  type Settings,
} from './model'
import { Sky, change, kinds, iso, sun } from './Sky'
import { Editor, csv } from './Editor'
import '@fontsource/ibm-plex-sans/cyrillic.css'
import '@fontsource/ibm-plex-sans/latin.css'
import '@fontsource/pt-serif/cyrillic.css'
import './style.css'
const toolNames: Record<string, string> = {
  measure: 'Расстояние',
  mark: 'Где поставить отметку?',
  ping: 'Показать место группе',
  point: 'Укажите место',
  line: 'Линия',
  polygon: 'Область',
  circle: 'Центр окружности',
  image: 'Положение изображения',
  brush: 'Ведите кистью по карте',
  fog: 'Контур тумана',
  zone: 'Центр погодной зоны',
  move: 'Новое положение',
}
const sections = [
  'Карта и слои',
  'Редактор объектов',
  'Территории',
  'Туман войны',
  'Игровое время',
  'Погода',
  'Пользователи',
  'Изображения',
  'История',
  'Кампания',
  'Резервная копия',
]
const glyphs = [
  Layers,
  Pencil,
  MapPinned,
  CloudFog,
  Clock3,
  CloudSun,
  Users,
  Images,
  History,
  Settings2,
  Database,
]
const time = (d: Date) => iso(d).slice(11, 16)
function download(data: unknown, name: string) {
  const link = document.createElement('a')
  link.download = name
  link.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)]))
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
const id = () => crypto.randomUUID()

function App() {
  const [area, switchArea] = useState<Area>(
    (localStorage.area in areas ? localStorage.area : 'C') as Area,
  )
  function jump(k: Area, p?: Point) {
    localStorage.area = k
    if (k !== area) {
      localStorage.camera = JSON.stringify({
        center: p || areas[k].center,
        zoom: p ? 16.8 : 15.28,
        bearing: 0,
      })
      switchArea(k)
    } else if (p) go(map, p)
    else map?.easeTo({ center: areas[k].center as Point, zoom: 15.28, bearing: 0 })
  }
  const [s, set] = useState<State>(),
    [map, ready] = useState<Map>(),
    [panel, open] = useState(''),
    [mode, tool] = useState(''),
    [settings, prefs] = useState<Settings>(JSON.parse(localStorage.settings || 'null') || defaults),
    [msg, say] = useState(''),
    [offline, off] = useState(false),
    [login, ask] = useState(false),
    [q, query] = useState(''),
    [line, draw] = useState<Point[]>([]),
    [ping, point] = useState<Point>(),
    [item, pick] = useState<Item>(),
    [vertex, vert] = useState(0),
    [edit, editing] = useState(false),
    [see, preview] = useState(''),
    [now, tick] = useState(0),
    [past, back] = useState<World[]>([]),
    [future, next] = useState<World[]>([]),
    [radius, size] = useState(45),
    [hide, cover] = useState(true),
    [aud, who] = useState(''),
    [busy, lock] = useState(false)
  const anchor = useRef([0, 0]),
    current = useRef(() => {}),
    rev = useRef(0)
  const error = (e: Error) => say(e.message)
  const load = async (admin = edit, user = see) => {
    const a: State = await api('state?edit=' + admin + '&preview=' + encodeURIComponent(user))
    if (!a.master || user)
      pick((old) => old && [...a.world.objects, ...a.marks].find((i) => i.id === old.id))
    set(a)
    editing(admin)
    preview(user)
    rev.current = a.rev
    ask(false)
    anchor.current = [a.now, performance.now()]
    tick(a.now)
  }
  current.current = () => {
    if (!edit || see) load().catch(() => ask(true))
    else
      api('state?edit=true')
        .then((a) => set((old) => old && { ...old, marks: a.marks }))
        .catch(() => ask(true))
  }
  const auth = async (b: object) => {
    try {
      await api('login', b)
      if (location.search.includes('admin') || location.hash.includes('start_param%3Dadmin')) {
        await load(true)
        open('Мастер')
      } else await load()
    } catch (e) {
      ask(true)
      error(e as Error)
    }
  }
  useEffect(() => {
    ;(async () => {
      if (location.hash.includes('tgWebAppData')) {
        await import('@twa-dev/sdk')
        const tg = (window as any).Telegram.WebApp
        tg.ready()
        tg.expand()
        return auth({ init: tg.initData })
      }
      if (import.meta.env.DEV && !location.search.includes('login'))
        return auth({ code: 'local-development' })
      try {
        if (await api('signed')) await load()
        else ask(true)
      } catch {
        ask(true)
      }
    })()
    const t = setInterval(
      () => tick(anchor.current[0] + (performance.now() - anchor.current[1]) / 1000),
      1000,
    )
    return () => clearInterval(t)
  }, [])
  useEffect(() => {
    if (!s || login) return
    let stop = false,
      ws: WebSocket,
      t: number
    function connect() {
      ws = new WebSocket(location.origin.replace(/^http/, 'ws') + '/api/ws')
      ws.onopen = () => {
        off(false)
        current.current()
      }
      ws.onmessage = (e) => {
        const data = JSON.parse(e.data)
        if (data.ping) {
          point(data.ping)
          clearTimeout(t)
          t = window.setTimeout(() => point(undefined), 4100)
        } else current.current()
      }
      ws.onclose = (e) => {
        if (e.code === 1008) {
          ask(true)
          return
        }
        if (!stop) {
          off(true)
          setTimeout(() => !stop && connect(), 2300)
        }
      }
    }
    connect()
    return () => {
      stop = true
      ws.close()
    }
  }, [!!s, login])
  useEffect(() => {
    const t = setTimeout(() => say(''), 4200)
    return () => clearTimeout(t)
  }, [msg])
  useEffect(() => {
    localStorage.settings = JSON.stringify(settings)
  }, [settings])
  useEffect(() => {
    const esc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        open('')
        tool('')
        draw([])
      }
    }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [])
  if (!s || login)
    return (
      <main>
        <form
          className="glass login"
          onSubmit={(e) => {
            e.preventDefault()
            auth({ code: new FormData(e.currentTarget).get('code') })
          }}
        >
          <img width={50} src="/crest.svg" />
          <h1>Туман Войны</h1>
          {login ? (
            <>
              <input name="code" required placeholder="Ключ доступа" type="password" />
              <button className="gold">Открыть карту</button>
              {msg}
            </>
          ) : (
            'Подключение…'
          )}
        </form>
      </main>
    )
  const w = s.world,
    c = w.clock,
    sky = sun(c, now),
    weather = w.weather
  const admin = s.master && !see
  const items = [...w.objects]
    .sort((a, b) => w.layers.indexOf(a.layer) - w.layers.indexOf(b.layer))
    .concat(s.marks)
  const editWorld = async (action: string, b: object = {}) => {
    lock(true)
    try {
      rev.current = await api('edit', { action, rev: rev.current, ...b })
      await load(true, '')
      return true
    } catch (e) {
      error(e as Error)
      return false
    } finally {
      lock(false)
    }
  }
  async function update(changes: Partial<World>, history = true) {
    if (busy) return
    const world = { ...w, ...changes }
    if (await editWorld('save', { world })) {
      if (history) {
        back([...past.slice(-29), w])
        next([])
      }
    }
  }
  const putClock = (date = sky.date, rate = c.rate, offset = c.offset) =>
    update({ clock: { date: iso(date), rate, offset, anchor: now } })
  const putWeather = (weather: Weather) => update({ weather })
  const enter = async (p: string) => {
    if (admin && !edit) await load(true, '')
    open(p)
  }
  const cancel = () => {
    tool('')
    draw([])
  }
  const start = (m: string) => {
    cancel()
    open('')
    tool(m)
  }
  const choose = (i: Item) => {
    pick(i)
    open('Об объекте')
  }
  const form = (i: Item) => {
    pick(i)
    open('Свойства')
  }
  const mark = (i: Item, del = false) => {
    const { owner, ...data } = i
    api('mark', del ? { id: i.id, delete: true } : data)
      .then(() => {
        open('')
        current.current()
      })
      .catch(error)
  }
  const store = (i: Item, del = false) => {
    if (i.owner) return mark(i, del)
    const objects = w.objects.filter((o) => o.id !== i.id)
    if (!del) objects.push(i)
    update({ objects })
    open('Редактор объектов')
  }
  const stroke = (points: Point[], closed = false) => {
    update({ fog: true, strokes: [...w.strokes, { points, closed, radius, hide, audience: csv(aud) }] })
  }
  function tap(p: Point) {
    if (!mode) {
      if (!edit) open('')
      return
    }
    if (['measure', 'line', 'polygon', 'fog'].includes(mode)) {
      draw([...line, p])
      return
    }
    if (mode === 'ping') api('ping', p).catch(error)
    else if (mode === 'zone') {
      update({ zones: [...w.zones, { point: p, radius, weather }] })
      open('Погода')
    } else if (mode === 'move' && item)
      form({ ...item, points: item.points.map((a, i) => (i === vertex ? p : a)) })
    else if (mode === 'mark')
      form({ ...fresh(p), owner: s!.me, visibility: 'private', layer: 'Отметки' })
    else form({ ...fresh(p), kind: mode })
    cancel()
  }
  const move = (p: Point, i: Item) => {
    if (!((edit && admin) || i.owner === s.me)) return choose(i)
    const [x, y] = i.points[0]
    store({ ...i, points: i.points.map(([a, b]) => [a + p[0] - x, b + p[1] - y]) })
  }
  const toggle = (l: string) =>
    prefs({
      ...settings,
      hidden: settings.hidden.includes(l)
        ? settings.hidden.filter((v) => v !== l)
        : [...settings.hidden, l],
    })
  const list = (a: Item[]) =>
    a.map((i) => (
      <button
        className="entry"
        key={i.id}
        onClick={() => {
          const [x, y] = i.points[0]
          const key = (Object.keys(areas) as Area[]).find((k) => {
            const [a, b] = areas[k].bounds
            return x >= a[0] && y >= a[1] && x <= b[0] && y <= b[1]
          })
          if (key) jump(key, i.points[0])
          else say('За пределами подготовленных листов')
          choose(i)
        }}
      >
        <Sign name={i.icon} />
        <span>{i.name}</span>
        <ChevronRight />
      </button>
    ))
  const clock = panel === 'Игровое время',
    climate = panel === 'Погода'
  const WeatherIcon = weather.kind.includes('туман')
    ? CloudFog
    : weather.kind.includes('снег') || weather.kind === 'Снег'
      ? Snowflake
      : weather.rain
        ? CloudRain
        : sky.angle < 0
          ? Moon
          : weather.cloud > 70
            ? Cloud
            : weather.cloud
              ? CloudSun
              : Sun
  const weatherNames = {
    temp: 'Температура, °C',
    cloud: 'Облачность, %',
    humidity: 'Влажность, %',
    rain: 'Осадки, %',
    mist: 'Туман, %',
    wind: 'Ветер, м/с',
    direction: 'Направление, °',
    sight: 'Видимость, м',
    transition: 'Переход, с',
  }
  const brushSize = (
    <label>
      Радиус · {radius} м
      <input type="range" min="5" max="450" value={radius} onChange={(e) => size(+e.target.value)} />
    </label>
  )
  const upload = async (file: File) => {
    const f = new FormData()
    f.append('file', file)
    const r = await fetch('/api/upload', { method: 'POST', body: f })
    if (!r.ok) return say('Не удалось загрузить изображение')
    await load()
  }
  return (
    <main className={panel ? 'opened' : ''}>
      <Atlas
        key={area}
        area={area}
        {...{ world: w, items, settings, choose, tap, mode, line, ready, ping, move }}
        selected={panel === 'Свойства' || panel === 'Об объекте' ? item : undefined}
        trace={mode === 'brush' ? (p) => stroke(p) : undefined}
      >
        <Sky area={area} map={map} w={w} settings={settings} light={sky} />
      </Atlas>
      {!mode && (
        <div className="location glass">
          <select
            aria-label="Участок"
            value={area}
            onChange={(e) => {
              open('')
              jump(e.target.value as Area)
            }}
          >
            {Object.entries(areas).map(([k, a]) => (
              <option key={k} value={k}>
                {k} · {a.title}
              </option>
            ))}
          </select>
          <Btn
            name="К дворам"
            action={() =>
              map
                ?.setMaxZoom(18.72)
                .easeTo({ center: areas[area].detail as Point, zoom: 18.65, duration: 950 })
            }
          >
            <LocateFixed />
          </Btn>
        </div>
      )}
      <header>
        <div className="glass brand">
          <Btn name="Меню" action={() => open('Меню')}>
            <Menu />
          </Btn>
          <img src="/crest.svg" />
          <strong>{w.title}</strong>
          <Btn
            name="Поиск"
            action={() => {
              query('')
              open('Поиск')
            }}
          >
            <Search />
          </Btn>
        </div>
        <div className="glass status">
          <Btn name="Игровое время" action={() => enter('Игровое время')}>
            <Clock3 />
            <b>{time(sky.date)}</b>
            <span>
              {iso(sky.date).slice(0, 10).split('-').reverse().join('.')}
              <small>
                {sky.date.toLocaleDateString('ru', { weekday: 'long', timeZone: 'UTC' })} · {sky.phase}
              </small>
            </span>
          </Btn>
          <Btn name="Погода" action={() => enter('Погода')}>
            <WeatherIcon />
            <b>
              {weather.temp > 0 ? '+' : ''}
              {weather.temp}°
            </b>
          </Btn>
        </div>
        <div className="glass top">
          <Btn name="Слои" action={() => open('Слои')}>
            <Layers />
          </Btn>
          <Btn name="Настройки" action={() => open('Настройки')}>
            <Settings2 />
          </Btn>
        </div>
      </header>
      {offline && <div className="notice">Восстановление связи…</div>}
      {msg && <div className="notice">{msg}</div>}
      {!mode && !see && (
        <div className="glass tools">
          {(w.allowMarks || admin) && (
            <Btn name="Метка" action={() => start('mark')}>
              <MapPin />
              <span>Метка</span>
            </Btn>
          )}
          <Btn name="Линейка" action={() => start('measure')}>
            <Ruler />
            <span>Линейка</span>
          </Btn>
          <Btn name="Указатель" action={() => start('ping')}>
            <MousePointer2 />
            <span>Указатель</span>
          </Btn>
        </div>
      )}
      {mode && (
        <div className="glass tools">
          {toolNames[mode]}{' '}
          {line.length > 0 && (
            <>
              <b>{distance(length(line))}</b>
              <Btn name="Назад" action={() => draw(line.slice(0, -1))}>
                <Undo2 />
              </Btn>
            </>
          )}
          {mode !== 'measure' && line.length >= (mode === 'line' ? 2 : 3) && (
            <Btn
              name="Готово"
              action={() => {
                if (mode === 'fog') stroke(line, true)
                else form({ ...fresh(line[0]), points: line, kind: mode })
                cancel()
              }}
            >
              <Check />
            </Btn>
          )}
          <Btn name="Завершить" action={cancel}>
            <X />
          </Btn>
        </div>
      )}
      {s.master && !mode && (
        <div className="glass master">
          {see ? (
            <button onClick={() => load(true, '')}>
              {see === '@clean' ? 'География' : sides[see.slice(1)] || see} · Назад
            </button>
          ) : (
            <button aria-label="Мастер" onClick={() => enter('Мастер')}>
              <SlidersHorizontal />
              <span>Мастер</span>
              {s.pending && <b>•</b>}
            </button>
          )}
        </div>
      )}
      {edit && !see && (
        <div className="glass publish">
          <Btn
            name="Отменить"
            disabled={!past.length || busy}
            action={() => {
              next([...future, w])
              back(past.slice(0, -1))
              update(past.at(-1)!, false)
            }}
          >
            <Undo2 />
          </Btn>
          <Btn
            name="Повторить"
            disabled={!future.length || busy}
            action={() => {
              back([...past, w])
              next(future.slice(0, -1))
              update(future.at(-1)!, false)
            }}
          >
            <Redo2 />
          </Btn>
          <Btn
            name="Предпросмотр"
            action={() => {
              open('')
              load(true, Object.keys(s.users).find((k) => s.users[k] === 'player') || 'player')
            }}
          >
            <Eye />
          </Btn>
          <button
            className="gold"
            disabled={busy || !s.pending}
            onClick={async () => {
              if (
                await editWorld('publish', {
                  world: w,
                  announce: w.notify && confirm('Объявить публикацию в настроенном чате?'),
                })
              )
                say('Опубликовано')
            }}
          >
            {busy ? 'Сохранение…' : s.pending ? 'Опубликовать' : 'В эфире'}
          </button>
        </div>
      )}
      {panel && (
        <aside className="glass">
          <div className="row heading">
            {edit && !see && panel !== 'Мастер' && (
              <Btn name="Назад" action={() => open('Мастер')}>
                <ArrowLeft />
              </Btn>
            )}
            <h2>{panel}</h2>
            <Btn name="Закрыть" action={() => open('')}>
              <X />
            </Btn>
          </div>
          <section>
            {panel === 'Меню' && (
              <>
                <h3>{w.title}</h3>
                <p>
                  Польша · Мазовия
                  <br />
                  Три экспериментальные территории. Расстановка сторон условна. Художественная
                  реконструкция участка 1,024 × 1,024 км.
                </p>
                {['Поиск', 'Слои', 'Игровое время', 'Погода', 'Настройки'].map((t) => (
                  <button className="entry" key={t} onClick={() => enter(t)}>
                    {t}
                    <ChevronRight />
                  </button>
                ))}
                <p>Quartz Studio · FogOfWar v0.1.1 · Living Landscape</p>
                <small>Mapzen · EU-DEM Copernicus · USGS · Poly Haven</small>
              </>
            )}
            {panel === 'Поиск' && (
              <>
                <input
                  autoFocus
                  placeholder="Название или категория"
                  value={q}
                  onChange={(e) => query(e.target.value)}
                />
                {list(
                  items.filter((i) =>
                    [i.name, i.alt, i.category].join(' ').toLowerCase().includes(q.toLowerCase()),
                  ),
                )}
              </>
            )}
            {panel === 'Настройки' && (
              <>
                <label>
                  Эффекты • {settings.fx}%
                  <input
                    type="range"
                    value={settings.fx}
                    onChange={(e) => prefs({ ...settings, fx: +e.target.value })}
                  />
                </label>
                <label>
                  Размер подписей
                  <input
                    type="range"
                    min="70"
                    max="150"
                    value={settings.text}
                    onChange={(e) => prefs({ ...settings, text: +e.target.value })}
                  />
                </label>
                <label>
                  Качество
                  <select
                    value={settings.quality}
                    onChange={(e) => prefs({ ...settings, quality: e.target.value })}
                  >
                    <option>Авто</option>
                    <option>Низкое</option>
                    <option>Высокое</option>
                  </select>
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={settings.animate}
                    onChange={() => prefs({ ...settings, animate: !settings.animate })}
                  />{' '}
                  Анимация погоды
                </label>
              </>
            )}
            {['Слои', sections[0]].includes(panel) && (
              <>
                {[...labels, ...w.layers].map((l, i) => (
                  <div className="row" key={l}>
                    <label>
                      <input
                        type="checkbox"
                        checked={!settings.hidden.includes(l)}
                        onChange={() => toggle(l)}
                      />{' '}
                      {l}
                    </label>
                    {panel === sections[0] && i > 2 && (
                      <button
                        onClick={() => {
                          const a = [...w.layers]
                          a.splice(i - 3, 0, ...a.splice(i - 2, 1))
                          update({ layers: a })
                        }}
                      >
                        Выше
                      </button>
                    )}
                  </div>
                ))}
                {panel === sections[0] && (
                  <button
                    onClick={() => {
                      const n = prompt('Имя слоя')
                      if (n && !w.layers.includes(n)) update({ layers: [...w.layers, n] })
                    }}
                  >
                    Новый слой
                  </button>
                )}
              </>
            )}
            {panel === 'Об объекте' && item && (
              <>
                <small>
                  {item.category} · {item.status || 'Нарев'}
                </small>
                <h3>{item.name}</h3>
                {item.alt}
                <p>
                  {sides[item.side || 'Civilian']} · {levels[item.intel || 'confirmed']}{' '}
                  {item.intelAt &&
                    item.intelAt.slice(0, 10).split('-').reverse().join('.') +
                      ' ' +
                      item.intelAt.slice(11, 16)}
                </p>
                <small>{item.source}</small>
                {item.images?.map((a) => (
                  <img key={a} width="100%" src={a} />
                ))}
                <p>
                  {item.summary} {item.description}
                </p>
                {Object.entries(item.fields || {}).map(([a, b]) => (
                  <div key={a}>
                    {a} · {b}
                  </div>
                ))}
                <small>
                  {item.points[0][1].toFixed(5)}° N &nbsp; {item.points[0][0].toFixed(5)}° E
                </small>
                {admin && item.notes && <p>Мастеру · {item.notes}</p>}
                {(admin || item.owner === s.me) && (
                  <button
                    onClick={async () => {
                      if (!item.owner && !edit) {
                        const a = await api('state?edit=true')
                        await load(true)
                        const i = a.world.objects.find((o: Item) => o.id === item.id)
                        if (!i) return say('Уже удалено в черновике')
                        return form(i)
                      }
                      form(item)
                    }}
                  >
                    Редактировать
                  </button>
                )}
              </>
            )}
            {panel === 'Свойства' && item && (
              <Editor
                item={item}
                state={s}
                set={pick}
                move={(n) => {
                  vert(n)
                  start('move')
                }}
                save={() => store(item)}
                copy={() =>
                  pick({
                    ...item,
                    id: id(),
                    name: item.name + ' · копия',
                    points: item.points.map(([x, y]) => [x + 0.00025, y]),
                  })
                }
                del={() => store(item, true)}
              />
            )}
            {clock && (
              <>
                <h3>
                  {time(sky.date)} · {sky.phase}
                </h3>
                <div className="row">
                  <Sunrise />
                  {time(sky.rise)} <Sunset />
                  {time(sky.set)}
                </div>
                {admin && (
                  <>
                    <label>
                      Дата и время
                      <input
                        key={c.date}
                        type="text"
                        placeholder="ДД.ММ.ГГГГ ЧЧ:ММ"
                        defaultValue={
                          iso(sky.date).slice(0, 10).split('-').reverse().join('.') +
                          ' ' +
                          time(sky.date)
                        }
                        onBlur={(e) => {
                          const field = e.target,
                            input = field.value.trim()
                          if (input === field.defaultValue) return
                          const d = new Date(
                            input.replace(/^(\d{2})\.(\d{2})\.(\d{4}) (\d{2}:\d{2})$/, '$3-$2-$1T$4Z'),
                          )
                          if (
                            !Number.isFinite(+d) ||
                            iso(d).slice(0, 10).split('-').reverse().join('.') + ' ' + time(d) !== input
                          ) {
                            field.value = field.defaultValue
                            say('Введите дату в формате 19.10.1944 10:30')
                            return
                          }
                          putClock(d)
                        }}
                      />
                    </label>
                    <div className="wrap">
                      {[-60, -5, 5, 15, 30, 60, 180, 360, 720, 1440].map((m) => (
                        <button key={m} onClick={() => putClock(new Date(+sky.date + m * 60000))}>
                          {m > 0 ? '+' : ''}
                          {Math.abs(m) < 60 ? m + ' мин' : m / 60 + ' ч'}
                        </button>
                      ))}
                    </div>
                    <div className="pair">
                      <button onClick={() => putClock(sky.rise)}>Рассвет</button>
                      <button onClick={() => putClock(sky.set)}>Закат</button>
                    </div>
                    <label>
                      Скорость
                      <select value={c.rate} onChange={(e) => putClock(sky.date, +e.target.value)}>
                        {[0, 1, 2, 5, 10, 30, 60, 120].map((v) => (
                          <option key={v} value={v}>
                            {v ? v + '×' : 'Пауза'}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Смещение UTC
                      <input
                        type="number"
                        defaultValue={c.offset}
                        onBlur={(e) => putClock(sky.date, c.rate, +e.target.value)}
                      />
                    </label>
                  </>
                )}
              </>
            )}
            {climate && (
              <>
                <h3>{weather.kind}</h3>
                {admin && (
                  <select
                    aria-label="Условия"
                    value={weather.kind}
                    onChange={(e) => putWeather(change(weather, e.target.value))}
                  >
                    {kinds.map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                )}
                <div className="pair">
                  {Object.entries(weatherNames).map(([k, name]) => (
                    <label key={k}>
                      {name}
                      <input
                        key={weather[k as keyof Weather]}
                        disabled={!admin}
                        type="number"
                        defaultValue={weather[k as keyof Weather]}
                        onBlur={(e) => putWeather({ ...weather, [k]: +e.target.value })}
                      />
                    </label>
                  ))}
                </div>
                {admin && (
                  <>
                    <button
                      onClick={() => {
                        const n = prompt('Название пресета')
                        if (n) update({ presets: { ...w.presets, [n]: weather } })
                      }}
                    >
                      Сохранить пресет
                    </button>
                    {Object.keys(w.presets).map((n) => (
                      <button key={n} onClick={() => putWeather(w.presets[n])}>
                        {n}
                      </button>
                    ))}
                    {brushSize}
                    <button onClick={() => start('zone')}>Зона с текущей погодой</button>
                    {w.zones.map((z, i) => (
                      <button key={i} onClick={() => update({ zones: w.zones.filter((v) => v !== z) })}>
                        {z.weather.kind} · удалить зону
                      </button>
                    ))}
                  </>
                )}
              </>
            )}
            {admin && edit && (
              <>
                {panel === 'Мастер' && (
                  <>
                    <div className="wrap">
                      {['Soviet', 'German', 'clean'].map((k) => (
                        <button
                          key={k}
                          onClick={() => {
                            open('')
                            load(true, '@' + k)
                          }}
                        >
                          {sides[k] || 'География'}
                        </button>
                      ))}
                    </div>
                    {!w.objects.some((i) => i.id === 'villageA') && (
                      <button onClick={() => editWorld('demo')}>
                        Добавить демонстрационные объекты
                      </button>
                    )}
                  </>
                )}
                {panel === 'Мастер' && (
                  <>
                    <small>{s.pending ? 'Черновик сохранён' : 'Кампания опубликована'}</small>
                    {sections.map((t, i) => {
                      const I = glyphs[i]
                      return (
                        <button className="entry" key={t} onClick={() => open(t)}>
                          <I />
                          <span>{t}</span>
                          <ChevronRight />
                        </button>
                      )
                    })}
                    <button
                      onClick={() => {
                        open('')
                        load(false)
                        back([])
                        next([])
                      }}
                    >
                      Выйти из редактора
                    </button>
                    {s.pending && (
                      <button onClick={() => editWorld('discard')}>Отложить в историю</button>
                    )}
                  </>
                )}
                {[sections[1], sections[2]].includes(panel) && (
                  <>
                    <div className="wrap">
                      {['point', 'line', 'polygon', 'circle', 'image'].map((m, i) => (
                        <button key={m} onClick={() => start(m)}>
                          {['Маркер', 'Линия', 'Полигон', 'Окружность', 'Растр'][i]}
                        </button>
                      ))}
                    </div>
                    {list(w.objects)}
                    <button
                      onClick={() =>
                        download(
                          {
                            type: 'FeatureCollection',
                            features: w.objects.map((i) => ({
                              type: 'Feature',
                              properties: { ...i, points: undefined },
                              geometry: {
                                type:
                                  i.kind === 'polygon'
                                    ? 'Polygon'
                                    : i.kind === 'line'
                                      ? 'LineString'
                                      : 'Point',
                                coordinates:
                                  i.kind === 'polygon'
                                    ? [[...i.points, i.points[0]]]
                                    : i.kind === 'line'
                                      ? i.points
                                      : i.points[0],
                              },
                            })),
                          },
                          'world.geojson',
                        )
                      }
                    >
                      Экспорт GeoJSON
                    </button>
                    <label>
                      Импорт GeoJSON
                      <input
                        type="file"
                        onChange={async (e) => {
                          try {
                            const a = JSON.parse(await e.target.files![0].text()).features.map(
                              (f: any) => {
                                const g = f.geometry,
                                  p = g.coordinates
                                if (!['Point', 'LineString', 'Polygon'].includes(g.type)) throw Error()
                                return {
                                  ...fresh(p),
                                  name: f.properties?.name || 'Объект',
                                  kind: g.type === 'LineString' ? 'line' : g.type.toLowerCase(),
                                  ...f.properties,
                                  id: id(),
                                  points:
                                    g.type === 'Point'
                                      ? [p]
                                      : g.type === 'Polygon'
                                        ? p[0].slice(0, -1)
                                        : p,
                                }
                              },
                            )
                            update({ objects: w.objects.concat(a) })
                          } catch {
                            say('Не удалось прочитать GeoJSON')
                          }
                        }}
                      />
                    </label>
                  </>
                )}
                {panel === sections[3] && (
                  <>
                    <label>
                      Режим
                      <select
                        value={!w.fog ? 'known' : w.fogMode || 'unexplored'}
                        onChange={(e) =>
                          update({
                            fog: e.target.value !== 'known',
                            fogMode: e.target.value === 'stale' ? 'stale' : 'unexplored',
                          })
                        }
                      >
                        <option value="known">Известная география</option>
                        <option value="unexplored">Неизведанная территория</option>
                        <option value="stale">Устаревшие сведения</option>
                      </select>
                    </label>
                    <label>
                      <input type="checkbox" checked={w.fog} onChange={() => update({ fog: !w.fog })} />{' '}
                      Туман войны
                    </label>
                    <button onClick={() => update({ shade: !w.shade, strokes: [], fog: true })}>
                      {w.shade ? 'Открыть всё' : 'Закрыть всё'}
                    </button>
                    <label>
                      Игроки по ID
                      <input placeholder="Все" value={aud} onChange={(e) => who(e.target.value)} />
                    </label>
                    {brushSize}
                    <select value={hide ? 'hide' : 'show'} onChange={() => cover(!hide)}>
                      <option value="hide">Скрывать</option>
                      <option value="show">Открывать</option>
                    </select>
                    <div className="pair">
                      <button onClick={() => start('brush')}>Кисть</button>
                      <button onClick={() => start('fog')}>Полигон</button>
                    </div>
                    <p>Маска обозначает изученность. Закрывайте секретные объекты отдельно.</p>
                  </>
                )}
                {panel === sections[6] && (
                  <>
                    {Object.entries(s.users).map(([id, r]) => (
                      <div className="row" key={id}>
                        {id} · {r === 'master' ? 'Мастер' : sides[s.sides[id] || 'Unknown']}
                        {id !== s.me && (
                          <button onClick={() => editWorld('access', { id, role: 'remove' })}>
                            Отключить
                          </button>
                        )}
                      </div>
                    ))}
                    <form
                      onSubmit={(e) => {
                        e.preventDefault()
                        editWorld('access', Object.fromEntries(new FormData(e.currentTarget)))
                      }}
                    >
                      <input required name="id" placeholder="Telegram ID или логин" />
                      <select name="side">
                        {Object.entries(sides)
                          .reverse()
                          .map(([k, n]) => (
                            <option value={k} key={k}>
                              {n}
                            </option>
                          ))}
                      </select>
                      <select name="role">
                        <option value="player">Игрок</option>
                        <option value="master">Мастер</option>
                      </select>
                      <input name="code" minLength={16} placeholder="Ключ для браузера, от 16 знаков" />
                      <button>Применить доступ</button>
                    </form>
                    {Object.entries(s.users)
                      .filter(([, r]) => r === 'player')
                      .map(([u]) => (
                        <button
                          key={u}
                          onClick={() => {
                            open('')
                            load(true, u)
                          }}
                        >
                          Глазами {u}
                        </button>
                      ))}
                  </>
                )}
                {panel === sections[7] && (
                  <>
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
                    />
                    {s.assets.map((a) => (
                      <img key={a} width="100%" src={a} />
                    ))}
                  </>
                )}
                {panel === sections[8] &&
                  s.history.map(([id, u, date, action]) => (
                    <button key={id} onClick={() => editWorld('restore', { id })}>
                      {new Date(date).toLocaleString('ru')} · {u} ·{' '}
                      {
                        (
                          {
                            save: 'Черновик',
                            publish: 'Публикация',
                            restore: 'Восстановление',
                            access: 'Доступ',
                            discard: 'Сброс',
                          } as Record<string, string>
                        )[action]
                      }{' '}
                      ↶
                    </button>
                  ))}
                {panel === sections[9] && (
                  <>
                    <label>
                      Кампания
                      <input defaultValue={w.title} onBlur={(e) => update({ title: e.target.value })} />
                    </label>
                    <label>
                      <input
                        type="checkbox"
                        checked={w.allowMarks}
                        onChange={() => update({ allowMarks: !w.allowMarks })}
                      />{' '}
                      Разрешить отметки
                    </label>
                    <label>
                      <input
                        type="checkbox"
                        checked={w.notify}
                        onChange={() => update({ notify: !w.notify })}
                      />{' '}
                      Предлагать объявление в Telegram
                    </label>
                  </>
                )}
                {panel === sections[10] && (
                  <>
                    <button onClick={() => download(w, 'fog.json')}>Скачать состояние мира</button>
                    <label>
                      Восстановить в черновик
                      <input
                        type="file"
                        onChange={async (e) => {
                          try {
                            update(JSON.parse(await e.target.files![0].text()))
                          } catch {
                            say('Ошибка чтения')
                          }
                        }}
                      />
                    </label>
                    <p>Файлы, отметки и доступ входят в серверную копию БД.</p>
                  </>
                )}
              </>
            )}
          </section>
        </aside>
      )}
    </main>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
