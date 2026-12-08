import {useState} from 'react'
export function VideoThumbnail({url,title,platform}:{url?:string|null;title:string;platform:string}){
 const[failed,setFailed]=useState(false)
 const allowed=Boolean(url&&/^https:\/\/i\.ytimg\.com\/vi\/[A-Za-z0-9_-]{11}\/[A-Za-z0-9_-]+\.jpg$/.test(url))
 return <div className="video-cover">{allowed&&!failed?<img src={url!} alt={`Capa: ${title}`} loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={()=>setFailed(true)}/>:<div className="video-cover-empty"><span aria-hidden="true">▷</span><small>Capa indisponível</small></div>}<span className="video-platform">{platform}</span></div>
}
