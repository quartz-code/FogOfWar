import { icons, Sign } from './Map'
import type { Item, State } from './model'
import { sides, levels } from './model'
export const csv = (s: string) =>
  s
    .split(',')
    .map((a) => a.trim())
    .filter(Boolean)
export function Editor({
  item: i,
  set,
  save,
  move,
  del,
  copy,
  state,
}: {
  item: Item
  set: (i: Item) => void
  save: () => void
  move: (n: number) => void
  del: () => void
  copy: () => void
  state: State
}) {
  const put = (d: Partial<Item>) => set({ ...i, ...d })
  return (
    <>
      <label>
        Название
        <input value={i.name} onChange={(e) => put({ name: e.target.value })} />
      </label>
      <div className="pair">
        <label>
          Видимость
          <select value={i.visibility} onChange={(e) => put({ visibility: e.target.value })}>
            {Object.entries(
              i.owner
                ? { private: 'Личная', public: 'Группа', master: 'Мастеру' }
                : { public: 'Все', hidden: 'Скрыто', approx: 'Примерно' },
            ).map(([v, n]) => (
              <option key={v} value={v}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <label>
          Цвет
          <input type="color" value={i.color} onChange={(e) => put({ color: e.target.value })} />
        </label>
      </div>
      <div className="wrap">
        {Object.keys(icons).map((icon) => (
          <button key={icon} className={icon === i.icon ? 'active' : ''} onClick={() => put({ icon })}>
            <Sign name={icon} />
          </button>
        ))}
      </div>
      <label>
        Описание
        <textarea value={i.description || ''} onChange={(e) => put({ description: e.target.value })} />
      </label>
      {!i.owner && (
        <>
          <details>
            <summary>Стороны и сведения</summary>
            <label>
              Принадлежность
              <select
                value={i.side || 'Civilian'}
                onChange={(e) =>
                  put({
                    side: e.target.value,
                    knowledge: ['Soviet', 'German'].includes(e.target.value)
                      ? Object.fromEntries(
                          Object.keys(sides).map((k) => [
                            k,
                            k === e.target.value ? 'confirmed' : 'unknown',
                          ]),
                        )
                      : i.knowledge,
                  })
                }
              >
                {Object.entries(sides).map(([v, n]) => (
                  <option key={v} value={v}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
            {Object.entries(sides).map(([side, n]) => (
              <label key={side}>
                {side === 'Unknown' ? 'Без стороны' : n}
                <select
                  value={i.knowledge?.[side] || i.intel || 'confirmed'}
                  onChange={(e) => put({ knowledge: { ...i.knowledge, [side]: e.target.value } })}
                >
                  {Object.entries(levels).map(([v, n]) => (
                    <option key={v} value={v}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            <label>
              Источник
              <input value={i.source || ''} onChange={(e) => put({ source: e.target.value })} />
            </label>
            <label>
              Состояние на
              <input
                type="datetime-local"
                value={i.intelAt || ''}
                onChange={(e) => put({ intelAt: e.target.value })}
              />
            </label>
          </details>
          {i.kind === 'image' && (
            <details>
              <summary>Варианты состояния</summary>
              <select value={i.condition || ''} onChange={(e) => put({ condition: e.target.value })}>
                <option value="">Исходное</option>
                {Object.keys(i.variants || {}).map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
              {state.assets.map((a) => (
                <button
                  key={a}
                  onClick={() => {
                    const name = prompt('Имя состояния')
                    if (name) put({ variants: { ...i.variants, [name]: a }, condition: name })
                  }}
                >
                  <img width={58} src={a} />
                  Назначить вариант
                </button>
              ))}
            </details>
          )}
          <label>
            Категория
            <input
              list="categories"
              value={i.category}
              onChange={(e) => put({ category: e.target.value })}
            />
          </label>
          <datalist id="categories">
            {'Город,Деревня,Хутор,Лес,Водоём,Мост,Дорога,Здание,Военный объект,Укрепление,Штаб,Медпункт,Достопримечательность,Неизвестный объект,Сюжет'
              .split(',')
              .map((t) => (
                <option key={t}>{t}</option>
              ))}
          </datalist>
          <label>
            Слой
            <select value={i.layer} onChange={(e) => put({ layer: e.target.value })}>
              {state.world.layers.map((l) => (
                <option key={l}>{l}</option>
              ))}
            </select>
          </label>
          {(['alt', 'summary', 'status', 'notes'] as const).map((k, j) => (
            <label key={k}>
              {['Второе название', 'Кратко', 'Статус', 'Заметки мастера'][j]}
              <input value={i[k] || ''} onChange={(e) => put({ [k]: e.target.value })} />
            </label>
          ))}
          <label>
            Поля, по одному ключ=значение
            <textarea
              defaultValue={Object.entries(i.fields || {})
                .map((a) => a.join('='))
                .join('\n')}
              onChange={(e) =>
                put({
                  fields: Object.fromEntries(
                    e.target.value
                      .split('\n')
                      .filter((a) => a.includes('='))
                      .map((a) => a.split('=')),
                  ),
                })
              }
            />
          </label>
          <label>
            Только для ID через запятую
            <input
              defaultValue={i.audience?.join()}
              onChange={(e) => put({ audience: csv(e.target.value) })}
            />
          </label>
          <label>
            Непрозрачность
            <input
              type="range"
              min=".1"
              max="1"
              step=".05"
              value={i.opacity}
              onChange={(e) => put({ opacity: +e.target.value })}
            />
          </label>
          {['circle', 'image'].includes(i.kind) && (
            <label>
              Радиус, м
              <input type="number" value={i.radius} onChange={(e) => put({ radius: +e.target.value })} />
            </label>
          )}
          {i.kind === 'image' && (
            <label>
              Поворот
              <input
                type="range"
                min="0"
                max="360"
                value={i.angle || 0}
                onChange={(e) => put({ angle: +e.target.value })}
              />
            </label>
          )}
          {state.assets.map((a) => (
            <div key={a} className="row">
              <img width={42} src={a} />
              <button onClick={() => put({ icon: a })}>Значок</button>
              <button
                onClick={() =>
                  put({
                    images: i.images?.includes(a)
                      ? i.images.filter((x) => x !== a)
                      : [...(i.images || []), a],
                  })
                }
              >
                {i.images?.includes(a) ? 'Убрать' : 'Добавить'}
              </button>
            </div>
          ))}
        </>
      )}
      <div className="wrap">
        {i.points.map((_, n) => (
          <button key={n} onClick={() => move(n)}>
            {i.points.length > 1 ? 'Вершина ' + (n + 1) : 'Переместить'}
          </button>
        ))}
        <button onClick={copy}>Копия</button>
        <button onClick={del}>Удалить</button>
      </div>
      <button
        className="gold"
        disabled={!i.name.trim() || (i.kind === 'image' && !i.images?.length)}
        onClick={save}
      >
        Сохранить
      </button>
    </>
  )
}
