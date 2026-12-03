import {translate} from './browser-engine.js';
let queue=Promise.resolve();
self.onmessage=e=>{const {id,text,lang}=e.data;queue=queue.then(async()=>{try{self.postMessage({id,text:await translate(text,lang)})}catch{self.postMessage({id,error:true})}})};
