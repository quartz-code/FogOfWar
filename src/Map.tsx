import {useEffect,useRef,useState} from 'react'
import Map from 'ol/Map'
import View from 'ol/View'
import TileLayer from 'ol/layer/Tile'
import XYZ from 'ol/source/XYZ'
import TileGrid from 'ol/tilegrid/TileGrid'
import Projection from 'ol/proj/Projection'
import {Crosshair,Minus,Plus,Flag,Church,Tent,House,MapPin,Anchor,Hospital,Shield,Star,Trees,Castle,Skull,HelpCircle,Binoculars,Landmark,TrainFront,Waves,Warehouse,EyeOff} from 'lucide-react'
import {span,xy,geo,center,distance,type Item,type Point,type Settings,type World} from './model'
import 'ol/ol.css'
export const icons={pin:MapPin,flag:Flag,church:Church,camp:Tent,house:House,anchor:Anchor,med:Hospital,shield:Shield,star:Star,forest:Trees,fort:Castle,danger:Skull,unknown:HelpCircle,watch:Binoculars,city:Landmark,rail:TrainFront,river:Waves,store:Warehouse}
export function Sign({name}:{name:string}){
 const I=icons[name as keyof typeof icons]||MapPin
 return name.startsWith('/api/image/')?<img width={22} height={22} src={name}/>:<I size={19}/>
}
export function Btn({name,action,children,active=false,disabled=false}:{name:string,action:()=>void,children:React.ReactNode,active?:boolean,disabled?:boolean}){
return <button title={name} aria-label={name} onClick={action} disabled={disabled} className={active?'active':''}>{children}</button>}
const extent=[0,0,span,span]
const projection=new Projection({code:'FOG',units:'m',extent})
const resolutions=[0,1,2,3,4].map(z=>span/(512*2**z))
const startZoom=()=>innerWidth<700?2.08:Math.max(2.15,Math.log2(innerWidth/610))
export function go(map:Map|undefined,p=center,zoom=startZoom(),side=false){
 if(!map)return
 const v=map.getView()
 const offset=side&&innerWidth>700? -175*resolutions[0]/2**zoom:0
 v.animate({center:[p[0]+offset,p[1]],zoom,rotation:0,duration:450})
}
export type Props={world:World,items:Item[],settings:Settings,choose:(i:Item)=>void,tap:(p:Point)=>void,mode:string,line:Point[],selected?:Item,ready:(m:Map)=>void,children?:React.ReactNode,trace?:(points:Point[])=>void}
export function Atlas(props:Props){
const base=useRef<HTMLDivElement>(null)
const [map,setMap]=useState<Map>()
const [frame,setFrame]=useState(0)
const current=useRef(props)
current.current=props
useEffect(()=>{
 const saved=JSON.parse(localStorage.camera||'null')
 const view=new View({projection,center:saved?.center||center,zoom:saved?.zoom??startZoom(),rotation:saved?.rotation||0,extent,maxResolution:resolutions[0],maxZoom:4.15,showFullExtent:false,smoothExtentConstraint:false})
 const m=new Map({target:base.current!,controls:[],view,pixelRatio:Math.min(devicePixelRatio,1.8),layers:[new TileLayer({source:new XYZ({projection,tileGrid:new TileGrid({extent,resolutions,tileSize:512}),url:'/atlas/{z}/{x}/{y}.webp',wrapX:false,transition:240})})]})
 m.on('postrender',()=>setFrame(i=>i+1))
 m.on('moveend',()=>{localStorage.camera=JSON.stringify({center:view.getCenter(),zoom:view.getZoom(),rotation:view.getRotation()})})
 m.on('singleclick',e=>current.current.tap(e.coordinate as Point))
 m.renderSync()
 setMap(m);current.current.ready(m)
 return ()=>m.setTarget(undefined)
},[])
const {items,settings,mode,line,selected,choose}=props
const v=map?.getView()
const res=v?.getResolution()||20
const z=v?.getZoom()||0
const pixel=(p:Point)=>map?.getPixelFromCoordinate(p)||[-500,-500]
const pos=(p:Point)=>{const [left,top]=pixel(p);return {left,top}}
const coords=geo((v?.getCenter()||center) as Point)
const step=[50,100,200,500,1000,2000,5000].filter(d=>d/res<118).pop()||100
const show=(i:Item)=>!settings.hidden.includes(i.layer)&& (selected?.id===i.id|| (i.rank===undefined?z>1.45:z>=[3.06,2.24,1.23,0][i.rank]))
const delta=(a:number)=>v?.animate({zoom:z+a,duration:270})
const rotation=v?.getRotation()||0
const [trace,setTrace]=useState<Point[]>([])
return <>
<div id="base" ref={base} className={mode?'drawing':''}/>
{props.children}
<svg className="overlay shapes">
{items.filter(show).map(i=>{
 const [cx,cy]=pixel(i.points[0])
 const attr={stroke:i.color,strokeWidth:3,opacity:i.opacity,fill:i.kind==='line'?'none':i.color,fillOpacity:.27,onClick:()=>!mode&&choose(i),style:{pointerEvents:mode?'none':'visiblePainted',cursor:'pointer'} as const}
 return i.kind==='circle'?<circle key={i.id} cx={cx} cy={cy} r={i.radius/res} {...attr}/>:i.kind!=='point'?<polyline key={i.id} points={[...i.points,...(i.kind==='polygon'?[i.points[0]]:[])].map(pixel).join(' ')} {...attr}/>:null})}
<polyline points={[...line,...trace].map(pixel).join(' ')} fill="none" stroke="#812e20" strokeDasharray="7 4" strokeWidth="3"/>
{line.map((p,i)=><circle key={i} cx={pixel(p)[0]} cy={pixel(p)[1]} r="5" stroke="#702717" strokeWidth="2" fill="#fff3cf"/>)}
</svg>
{!settings.hidden.includes('Реки')&&z>1.3&&[[365,279,94,'Нарев'],[273,470,21,'Нарев'],[473,317,-5,'Буг']].map(([x,y,a,s])=><i key={x} className="river" style={{...pos(xy([+x,+y])),transform:'translate(-50%,-50%) rotate('+(+a+rotation*180/Math.PI)+'deg)',fontSize:(z+13)*settings.text/100}}>{s}</i>)}
<div className={'overlay names '+(mode?'pass':'')} style={{fontSize:settings.text+'%'}}>
{items.filter(show).map(i=>{
 const [x,y]=pixel(i.points[0]);if(x< -140||y< -80||x>innerWidth+140||y>innerHeight+80)return null
 const place=i.rank!==undefined
 return <button key={i.id} className={'symbol '+(place?'town r'+i.rank:'poi')+(selected?.id===i.id?' selected':'')} style={{left:x,top:y}} onClick={()=>choose(i)} title={i.name}>
 {place?<><b/>{i.name}</>:<><span style={{background:i.color,opacity:i.opacity}}>{i.visibility==='hidden'?<EyeOff size={17}/>:<Sign name={i.icon}/>}</span>{(z>2.88||i.owner)&&<small>{i.name}</small>}</>}
 </button>})}</div>
{props.trace&&<div className="overlay brush" onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);setTrace([map!.getEventCoordinate(e.nativeEvent) as Point])}} onPointerMove={e=>{if(e.currentTarget.hasPointerCapture(e.pointerId))setTrace(t=>[...t,map!.getEventCoordinate(e.nativeEvent) as Point].slice(0,1000))}} onPointerUp={()=>{if(trace.length)props.trace!(trace);setTrace([])}}/>}
<div className="nav">
<button title="На север" aria-label="На север" className="compass" onClick={()=>v?.animate({rotation:0})}><span style={{transform:'rotate('+rotation+'rad)'}}><b>С</b><i/><i/></span></button>
<div className="glass vertical"><Btn name="Приблизить" action={()=>delta(.55)}><Plus/></Btn><Btn name="Отдалить" action={()=>delta(-.55)}><Minus/></Btn></div>
<div className="glass"><Btn name="К Сероцку" action={()=>go(map)}><Crosshair/></Btn></div>
</div>
<div className="scale"><div style={{width:step/res}}>{distance(step)}</div><span>{coords[1].toFixed(4)}° N &nbsp; {coords[0].toFixed(4)}° E</span></div>
</>}
