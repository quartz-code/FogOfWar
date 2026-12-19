import region from '../region.json'
export type Point=[number,number]
export type Item={id:string,name:string,alt?:string,category:string,icon:string,kind:string,points:Point[],radius:number,color:string,opacity:number,layer:string,visibility:string,status?:string,summary?:string,description?:string,images?:string[],fields?:Record<string,string>,notes?:string,rank?:number,owner?:string}
export type Weather={kind:string,temp:number,cloud:number,rain:number,humidity:number,wind:number,direction:number,sight:number,mist:number}
export type World={title:string,objects:Item[],layers:string[],fog:boolean,shade:boolean,strokes:{points:Point[],radius:number,closed:boolean,hide:boolean}[],allowMarks:boolean,weather:Weather,zones:{point:Point,radius:number,weather:Weather}[],presets:Record<string,Weather>,clock:{date:string,rate:number,anchor:number,offset:number},notify:boolean}
export type State={me:string,master:boolean,world:World,marks:Item[],rev:number,now:number,sun:{rise:string,set:string,angle:number,azimuth:number,phase:string},assets?:string[]}
export const span=region.km*1000
export const xy=([x,y]:number[]):Point=>[x*span/680,(680-y)*span/680]
const factor=[111320*Math.cos(region.origin[1]*Math.PI/180),111195]
export const geo=(p:Point)=>p.map((v,i)=>region.origin[i]+(v-span/2)/factor[i]) as Point
export const local=(p:Point)=>p.map((v,i)=>(v-region.origin[i])*factor[i]+span/2) as Point
export const center=xy([334,324])
export const fresh=(p:Point):Item=>({id:crypto.randomUUID(),name:'',category:'Ориентир',points:[p],kind:'point',icon:'pin',color:'#473d34',opacity:1,layer:'Объекты',visibility:'public',radius:500})
export const labels=['Поселения','Реки','Отметки']
export const defaults={fx:80,animate:true,quality:'Авто',text:100,hidden:[] as string[]}
export type Settings=typeof defaults
export const length=(ps:Point[])=>ps.reduce((s,p,i)=>i?s+Math.hypot(p[0]-ps[i-1][0],p[1]-ps[i-1][1]):0,0)
export const distance=(n:number)=>n>=1000?(n/1000).toLocaleString('ru',{maximumFractionDigits:2})+' км':Math.round(n)+' м'
export async function api(path:string,body?:unknown){
 const response=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 if(!response.ok){const e=await response.json().catch(()=>({})); throw Error(typeof e.detail==='string'?e.detail:'Проверьте данные и соединение')}
 return response.json()
}
