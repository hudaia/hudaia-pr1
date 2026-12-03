import {recognize,loadSpeech} from './browser-engine.js';
let queue=Promise.resolve();
self.onmessage=e=>{const m=e.data;if(m.type==='warm'){self.postMessage({type:'loading',generation:m.generation});loadSpeech().then(()=>self.postMessage({type:'ready',generation:m.generation})).catch(error=>self.postMessage({error:String(error),generation:m.generation}));return}queue=queue.then(async()=>{try{const chunks=await recognize(m.audio);self.postMessage({chunks,time:m.time,generation:m.generation})}catch(error){self.postMessage({error:String(error),generation:m.generation})}})};
