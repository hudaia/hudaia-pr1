import {recognize,loadSpeech} from './browser-engine.js?v=11';
let queue=Promise.resolve();
self.onmessage=e=>{const m=e.data;if(m.type==='warm'){loadSpeech().then(()=>self.postMessage({type:'ready',generation:m.generation})).catch(error=>self.postMessage({type:'load-error',error:String(error),generation:m.generation}));return}queue=queue.then(async()=>{try{const chunks=await recognize(m.audio,undefined,m.language);self.postMessage({chunks,time:m.time,id:m.id,generation:m.generation})}catch(error){self.postMessage({error:String(error),id:m.id,generation:m.generation})}})};
