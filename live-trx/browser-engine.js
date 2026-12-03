// Local browser inference; model weights are downloaded, audio/text stay local.
let modulePromise, asrPromise, translationPromise;
const runtime=()=>modulePromise??=import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.2');
async function model(kind,name,progress){
  const {pipeline,env}=await runtime();
  env.allowLocalModels=false;
  return pipeline(kind,name,{device:'wasm',dtype:'q8',progress_callback:progress});
}
export function loadSpeech(progress){
  return asrPromise??=model('automatic-speech-recognition','onnx-community/whisper-small',progress).catch(e=>{asrPromise=null;throw e});
}
export function loadTranslation(progress){
  return translationPromise??=model('translation','Xenova/nllb-200-distilled-600M',progress).catch(e=>{translationPromise=null;throw e});
}
export async function translate(text,lang,progress){
  const pipe=await loadTranslation(progress);
  const result=await pipe(text,{src_lang:lang==='ar'?'arb_Arab':'eng_Latn',tgt_lang:lang==='ar'?'eng_Latn':'arb_Arab',max_new_tokens:128});
  if(!result[0]?.translation_text)throw Error('Empty translation');
  return result[0].translation_text;
}
export async function recognize(audio,progress,language){
  const pipe=await loadSpeech(progress);
  const result=await pipe(audio,{task:'transcribe',return_timestamps:true,num_beams:1,language:language??null,forced_decoder_ids:null});
  return result.chunks?.length?result.chunks:[{text:result.text,timestamp:[0,audio.length/16000]}];
}
